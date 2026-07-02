#!/usr/bin/env python3

import rospy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
import tf  # 使用 ROS 1 的 tf 库
import tf.transformations # 必须导入 transformations 模块
import math

class DiffDriveOdometry:
    def __init__(self):
        rospy.init_node('diff_drive_odometry', anonymous=True)

        # --- 机器人物理参数 ---
        self.wheel_separation = 0.3  # 米 (左右轮间距)
        self.wheel_radius = 0.08     # 米 (轮子半径)

        # --- 状态变量 ---
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0

        self.left_wheel_last_pos = 0.0
        self.right_wheel_last_pos = 0.0
        self.last_time = rospy.Time.now()

        # --- 发布者 ---
        self.odom_pub = rospy.Publisher('/odom', Odometry, queue_size=10)
        self.tf_broadcaster = tf.TransformBroadcaster()  # 初始化 tf broadcaster

        # --- 订阅者 ---
        rospy.Subscriber('/joint_states', JointState, self.joint_state_callback)

        rospy.loginfo("Diff-drive odometry node started.")

    def joint_state_callback(self, msg):
        try:
            current_time = msg.header.stamp
            dt = (current_time - self.last_time).to_sec()

            if dt < 0.0001:
                return

            # --- 1. 获取左右轮位置 ---
            left_pos = 0.0
            right_pos = 0.0
            left_found = False
            right_found = False

            for i, name in enumerate(msg.name):
                if name == "wheel_fl_joint" or name == "wheel_rl_joint":
                    left_pos += msg.position[i]
                    left_found = True
                elif name == "wheel_fr_joint" or name == "wheel_rr_joint":
                    right_pos += msg.position[i]
                    right_found = True

            if not left_found or not right_found:
                rospy.logwarn_throttle(5, "Missing expected joint states. Check Gazebo plugin configuration.")
                return

            # 计算平均值 (针对双轮)
            left_pos /= 2.0
            right_pos /= 2.0

            # --- 2. 计算速度 (修正版: 基于弧度/秒计算线速度和角速度) ---
            # 计算左右轮的角速度 (弧度/秒)
            left_wheel_vel = (left_pos - self.left_wheel_last_pos) / dt
            right_wheel_vel = (right_pos - self.right_wheel_last_pos) / dt

            # 根据差速模型计算机器人线速度和角速度
            v_linear = self.wheel_radius * (right_wheel_vel + left_wheel_vel) / 2.0
            v_angular = self.wheel_radius * (right_wheel_vel - left_wheel_vel) / self.wheel_separation

            # --- 3. 积分计算位姿 ---
            # 使用速度和时间间隔计算位移和转角变化
            delta_s = v_linear * dt
            delta_theta = v_angular * dt

            # 更新里程计位姿 (使用简单的欧拉积分)
            self.x += delta_s * math.cos(self.theta + delta_theta / 2.0)
            self.y += delta_s * math.sin(self.theta + delta_theta / 2.0)
            self.theta += delta_theta

            # --- 4. 发布 TF ---
            # 将欧拉角转换为四元数
            q = tf.transformations.quaternion_from_euler(0, 0, self.theta)
            
            self.tf_broadcaster.sendTransform(
                (self.x, self.y, 0.0),     # 位移 (x, y, z)
                q,                         # 旋转四元数
                current_time,              # 时间戳
                "chassis_link",            # 子坐标系 (必须与 URDF 中的 robotBaseFrame 一致)
                "odom"                     # 父坐标系
            )

            # --- 5. 发布 /odom 消息 ---
            odom = Odometry()
            odom.header.stamp = current_time
            odom.header.frame_id = "odom"
            odom.child_frame_id = "chassis_link" # 必须与上面的子坐标系一致

            # 设置位置
            odom.pose.pose.position.x = self.x
            odom.pose.pose.position.y = self.y
            odom.pose.pose.position.z = 0.0
            odom.pose.pose.orientation.x = q[0]
            odom.pose.pose.orientation.y = q[1]
            odom.pose.pose.orientation.z = q[2]
            odom.pose.pose.orientation.w = q[3]

            # 设置速度
            odom.twist.twist.linear.x = v_linear
            odom.twist.twist.linear.y = 0.0
            odom.twist.twist.angular.z = v_angular

            self.odom_pub.publish(odom)

            # --- 6. 更新历史值 ---
            self.left_wheel_last_pos = left_pos
            self.right_wheel_last_pos = right_pos
            self.last_time = current_time

        except Exception as e:
            rospy.logerr("Error in odometry calculation: %s", str(e))

if __name__ == '__main__':
    try:
        node = DiffDriveOdometry()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
