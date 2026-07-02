#!/usr/bin/env python

import rospy
import math
import numpy as np
from geometry_msgs.msg import Twist
from nav_msgs.msg import Path, Odometry
from tf.transformations import euler_from_quaternion

class PurePursuitPathFollower:
    def __init__(self):
        rospy.init_node('pure_pursuit_follower', anonymous=True)
        
        # 状态变量
        self.path = []
        self.current_x = 0.0
        self.current_y = 0.0
        self.current_yaw = 0.0
        self.robot_pose_received = False
        
        # Pure Pursuit 参数
        self.Ld = 0.5  # 前瞻距离
        self.K = 1.0   # 角速度增益
        self.MAX_VEL = 0.4
        self.MAX_ANG_VEL = 0.3
        
        # --- 修复点：硬编码话题名，确保是合法字符串 ---
        # 订阅 move_base 发布的全局规划路径
        self.path_sub = rospy.Subscriber("/move_base/NavfnROS/plan", Path, self.path_callback)
        # 订阅 Gazebo 发布的里程计数据
        self.odom_sub = rospy.Subscriber("/odom", Odometry, self.odom_callback)
        # 发布速度指令
        self.cmd_pub = rospy.Publisher("/cmd_vel", Twist, queue_size=1)
        
        # 20Hz 控制循环
        rospy.Timer(rospy.Duration(0.05), self.control_loop)

    def odom_callback(self, msg):
        # 提取位置
        self.current_x = msg.pose.pose.position.x
        self.current_y = msg.pose.pose.position.y
        
        # 提取朝向 (四元数转欧拉角)
        quat = msg.pose.pose.orientation
        (_, _, self.current_yaw) = euler_from_quaternion([quat.x, quat.y, quat.z, quat.w])
        
        self.robot_pose_received = True

    def path_callback(self, msg):
        # 解析路径点
        self.path = []
        for pose_stamped in msg.poses:
            x = pose_stamped.pose.position.x
            y = pose_stamped.pose.position.y
            self.path.append((x, y))
        rospy.loginfo("Received path with %d points", len(self.path))

    def control_loop(self, event):
        # 如果没有收到路径或里程计数据，等待
        if len(self.path) < 2 or not self.robot_pose_received:
            rospy.logwarn("Waiting for path or odom data")
            return

        # 1. 获取当前状态
        x_r = self.current_x
        y_r = self.current_y
        yaw_r = self.current_yaw

        # 2. 寻找前瞻点 (Lookahead Point)
        target_point = self.find_lookahead_point(x_r, y_r)
        if target_point is None:
            return
        
        x_t, y_t = target_point

        # 3. 计算目标点相对于机器人的角度误差 (关键：坐标系变换)
        # 将地图坐标系下的目标点转换为机器人本体坐标系下的相对角度
        alpha = math.atan2(y_t - y_r, x_t - x_r) - yaw_r
        
        # 4. 计算曲率 (Pure Pursuit 核心公式)
        curvature = (2 * math.sin(alpha)) / (self.Ld + 1e-6)

        # 5. 计算速度
        # 线速度：根据角度误差调整，直行快，转弯慢
        linear_vel = self.MAX_VEL * math.cos(alpha)
        linear_vel = max(0.05, linear_vel) # 保底速度
        
        # 角速度
        angular_vel = self.K * linear_vel * curvature
        angular_vel = np.clip(angular_vel, -self.MAX_ANG_VEL, self.MAX_ANG_VEL)

        # 6. 发布控制指令
        self.publish_command(linear_vel, angular_vel)

    def find_lookahead_point(self, x_r, y_r):
        """寻找距离机器人 self.Ld 的路径点"""
        for i in range(len(self.path)):
            x_p, y_p = self.path[i]
            dist = math.sqrt((x_p - x_r)**2 + (y_p - y_r)**2)
            if dist >= self.Ld:
                return (x_p, y_p)
        # 如果没找到，返回最后一个点 (到达终点)
        return self.path[-1]

    def publish_command(self, linear_velocity, angular_velocity):
        msg = Twist()
        msg.linear.x = float(linear_velocity)
        msg.angular.z = float(angular_velocity)
        self.cmd_pub.publish(msg)

if __name__ == '__main__':
    try:
        node = PurePursuitPathFollower()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
