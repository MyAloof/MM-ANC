#!/usr/bin/env python
# -*- coding: utf-8 -*-

import rospy, sys
import moveit_commander
import math
import cv2
import numpy as np
from sensor_msgs.msg import Image, PointCloud2
from cv_bridge import CvBridge, CvBridgeError
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from moveit_commander import MoveGroupCommander, PlanningSceneInterface
from moveit_msgs.msg import Grasp, PlaceLocation, GripperTranslation, MoveItErrorCodes
import tf
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from tf.transformations import quaternion_from_euler, euler_from_quaternion
import matplotlib.pyplot as plt
from copy import deepcopy

# 内参标定数据
CAMERA_MATRIX = np.array([
    [635.931343, 0.000000, 326.670840],
    [0.000000, 632.724634, 236.707899],
    [0.000000, 0.000000, 1.000000]
])
qw = 0.604596662299
qx = -0.466165376875
qy = 0.334465391651
qz = 0.552526577757
x = 0.214446263434
y = -0.266759166638
z = 1.05887362395
"""
  x: 0.234441725945
  y: -0.249877891731
  z: 1.05054093547
rotation: 
  x: -0.473969832392
  y: 0.335759387177
  z: 0.551356575757
  w: 0.598852367678"""

'''
translation: 
  x: 0.78346712812
  y: -0.323218725212
  z: 0.80870337982
rotation: 
  x: -0.260381023847
  y: 0.179039890001
  z: 0.850195481971
  w: 0.421086787544
'''

# 手眼标定数据
HAND_EYE_TRANSFORM = np.array([
    [1 - 2 * qy ** 2 - 2 * qz ** 2, 2 * qx * qy - 2 * qz * qw, 2 * qx * qz + 2 * qy * qw, x],
    [2 * qx * qy + 2 * qz * qw, 1 - 2 * qx ** 2 - 2 * qz ** 2, 2 * qy * qz - 2 * qx * qw, y],
    [2 * qx * qz - 2 * qy * qw, 2 * qy * qz + 2 * qx * qw, 1 - 2 * qx ** 2 - 2 * qy ** 2, z],
    [0, 0, 0, 1]]
)
HAND_EYE_TRANSFORM = np.array([[0.08249503, -0.99482098, -0.05937842, 0.24648876],
                               [0.33316876, -0.02862364, 0.94243263, -0.26272473],
                               [-0.93925138, -0.09752904, 0.32908196, 1.05802811],
                               [0., 0., 0., 1.]]
                              )
# HAND_EYE_TRANSFORM = np.linalg.inv(HAND_EYE_TRANSFORM)
print HAND_EYE_TRANSFORM
from xarm_moveit_demo.srv._CallPickPlaceDemo import CallPickPlaceDemo, CallPickPlaceDemoResponse

GROUP_NAME_ARM = 'xarm'
GROUP_NAME_GRIPPER = 'gripper'
GRIPPER_FRAME = 'gripper_centor_link'
GRIPPER_OPEN = [0.5, 0.5]
GRIPPER_GRASP = [0.25, 0.25]
GRIPPER_CLOSED = [0.0, 0.0]
GRIPPER_JOINT_NAMES = ['gripper_1_joint', 'gripper_2_joint']
GRIPPER_EFFORT = [1.0, 1.0]
REFERENCE_FRAME = 'base_link'
# plt.ion()
camera_k = np.array(
    [[618.4448852539062, 0.0, 301.3974304199219],
     [0.0, 618.3847045898438, 229.4063262939453],
     [0.0, 0.0, 1.0]]
)


# camera_k = CAMERA_MATRIX


class ColorRecognizeAndPick:
    def __init__(self):
        # 初始化Python API 依赖的moveit_commanderC++系统
        moveit_commander.roscpp_initialize(sys.argv)

        rospy.init_node('color_recognize_and_pick')
        self.xarm = MoveGroupCommander(GROUP_NAME_ARM)
        self.gripper = MoveGroupCommander(GROUP_NAME_GRIPPER)
        self.scene = PlanningSceneInterface()

        # 创建一个话题发布端用来将抓取位姿发布到gripper_pose上，在RViz中可视化
        self.gripper_pose_pub = rospy.Publisher('gripper_pose', PoseStamped, queue_size=10)

        self.bridge = CvBridge()

        self.image_sub = rospy.Subscriber("/camera/color/image_raw", Image, self.result_image_callback)
        self.image_depth = rospy.Subscriber("/camera/aligned_depth_to_color/image_raw", Image,
                                            self.result_depth_callback)
        self.pick_place_srv = rospy.Service('/xarm_vision_pickup', CallPickPlaceDemo, self.call_pick_place)
        # self.xarm.set_named_target('Home')
        # self.xarm.go()

        # 从参数服务器获取HSV阈值，如果没有获取到则使用默认值
        self.H_min = rospy.get_param('~H_min', 156)  # 举例的默认值，根据需要设置
        self.S_min = rospy.get_param('~S_min', 180)
        self.V_min = rospy.get_param('~V_min', 43)
        self.H_max = rospy.get_param('~H_max', 255)  # 举例的默认值，根据需要设置
        self.S_max = rospy.get_param('~S_max', 46)
        self.V_max = rospy.get_param('~V_max', 255)
        self.count = 0
        self.img = None
        self.depth = None
        self.box = None
        print('init finish')

        rospy.spin()
        # Shut down MoveIt cleanly
        moveit_commander.roscpp_shutdown()

        # Exit the script
        moveit_commander.os._exit(0)

    def result_depth_callback(self, data):
        # print('result_depth_callback')
        result_cv_image = self.bridge.imgmsg_to_cv2(data, "16UC1")
        self.depth = result_cv_image.copy()

    def result_image_callback(self, data):
        # print('in result_image_callback')
        # 处理接收到的图像消息
        try:
            result_cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")
            self.img = result_cv_image.copy()
            # 这里可以添加代码来处理接收到的图像，例如显示图像或进一步处理
            if self.box:
                x1, y1, x2, y2 = self.box
                result_cv_image = cv2.rectangle(result_cv_image, (x1, y1), (x2, y2), (0, 0, 255), 2)

                # print result_cv_image.shape
            result_cv_image = cv2.line(result_cv_image, (0, 240), (640, 240), (0, 0, 255), 2)
            result_cv_image = cv2.line(result_cv_image, (320, 0), (320, 480), (0, 0, 255), 2)
            cv2.imshow("Result Image", result_cv_image)

            cv2.waitKey(1)  # 等待1ms以观察图像
        except CvBridgeError as e:
            rospy.logerr("CV Bridge Error: {0}".format(e))

    def call_pick_place(self, _):
        for i in range(3):
            if i==0:
                self.c1()
            elif i ==1:
                self.c2()
            elif i ==2:
                self.c3()
            self.count = i
            self.color_detection(self.img.copy())

    def c1(self):

        # 识别红色
        self.H_min = 156
        self.S_min = 36
        self.V_min = 113
        self.H_max = 180
        self.S_max = 208
        self.V_max = 255

    def c2(self):
        # 识别绿色
        self.H_min = 35
        self.S_min = 43
        self.V_min = 46
        self.H_max = 77
        self.S_max = 255
        self.V_max = 255

    def c3(self):
        # # 识别黄色
        self.H_min = 20
        self.S_min = 66
        self.V_min = 113
        self.H_max = 32
        self.S_max = 255
        self.V_max = 255

    def color_detection(self, cv_image):
        print('in color_detection----')
        # 使用高斯滤波对原始图像进行减躁处理
        cv_image_blurred = cv2.GaussianBlur(cv_image, (7, 7), 0)

        # 将图像转换为HSV(Hue, Saturation, Value)模型
        cv_image_HSV = cv2.cvtColor(cv_image_blurred, cv2.COLOR_BGR2HSV)

        # 设置HSV阈值
        colorLow = np.array([self.H_min, self.S_min, self.V_min])
        colorHigh = np.array([self.H_max, self.S_max, self.V_max])

        # 颜色检测，得到目标颜色的二值图像
        mask = cv2.inRange(cv_image_HSV, colorLow, colorHigh)

        # 对二值图像进行一些处理
        kernal = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernal)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernal)

        # 寻找最大的轮廓，假设它是想要抓取的物体
        _, contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            print('have contours')
            largest_contour = max(contours, key=cv2.contourArea)
            ((x, y), radius) = cv2.minEnclosingCircle(largest_contour)
            x1, y1, x2, y2 = map(int, [x - radius, y - radius, x + radius, y + radius])
            self.box = (x1, y1, x2, y2)
            # cv_image = cv2.rectangle(cv_image, (x1, y1), (x2, y2), (0, 0, 255), 2)
            # cv2.imshow('cv_image', cv_image)
            # cv2.waitKey(10)

        else:
            print('no contours')
        if radius > 5:  # 避免非常小的轮廓

            # 将像素坐标转换为机器人基座坐标系中的位姿
            target_pose = self.pixel_to_base_link((x, y))
            if target_pose is not None:
                # 执行抓取和放置操作
                t_x, t_y = target_pose
                self.pick_and_place(t_x, t_y)
                print('zuobiao', target_pose)
                pass

    def pixel_to_depth(self, pixel_position):
        # 假设你已经订阅了深度图像话题并接收到了深度图像数据
        depth = -1
        if self.box:
            x1, y1, x2, y2 = self.box
            c_x, c_y = int((x1 + x2) / 2), int((y1 + y2) / 2)
            depth = self.depth[c_y, c_x]
        return depth

    def pixel_to_base_link(self, pixel_position):
        depth = self.pixel_to_depth(pixel_position)
        if depth <= 0:
            return None
        # 将像素坐标转换为机器人基座坐标系中的位姿
        # 使用内参进行转换
        x, y = pixel_position
        z = depth
        print(x, y, z)
        # 计算物体在空间的坐标
        pos = np.array([x * z, y * z, z]).reshape((3, 1))
        pos = np.matmul(np.linalg.inv(camera_k), pos)
        print(pos)
        x, y, z = pos[:, 0] / 1000
        pos = np.array([x, y, z]).reshape((3, 1))
        # print pos
        # 在基坐标系下的位置
        # print HAND_EYE_TRANSFORM
        rotation = HAND_EYE_TRANSFORM[:3, :3]
        trans = HAND_EYE_TRANSFORM[:3, 3:4]
        # trans = np.array([[]])

        # base_link_point = np.dot(HAND_EYE_TRANSFORM, pos)
        # print 'pos-trans', pos-trans
        base_link_point = np.matmul(np.linalg.inv(rotation), pos - trans)
        # print(base_link_point)
        # pos1 = np.array([x, y, z, 1]).reshape((4, 1))
        # base_link_point = np.matmul(np.linalg.inv(HAND_EYE_TRANSFORM), pos1)
        # print base_link_point
        # print np.matmul(rotation, pos + trans)

        # target_pose = PoseStamped()
        # target_pose.header.frame_id = REFERENCE_FRAME
        # target_pose.pose.position = Point(*base_link_point[:3])
        # print(euler_from_quaternion(
        #     [base_link_point[3], HAND_EYE_TRANSFORM[0][3], HAND_EYE_TRANSFORM[1][3], HAND_EYE_TRANSFORM[2][3]]))
        # target_pose.pose.orientation = Quaternion(*euler_from_quaternion(
        #     [base_link_point[3], HAND_EYE_TRANSFORM[0][3], HAND_EYE_TRANSFORM[1][3], HAND_EYE_TRANSFORM[2][3]]))
        # # exit()
        return (x, y)

    def pick_and_place(self, t_x, t_y):
        gongzuotaigao = 0.10
        # 获取 end-effector link的名字
        end_effector_link = self.xarm.get_end_effector_link()

        # 允许重规划
        self.xarm.allow_replanning(True)

        # 设置目标的参考系
        self.xarm.set_pose_reference_frame(REFERENCE_FRAME)

        # 设置每次规划尝试的时间为5s
        self.xarm.set_planning_time(5)

        # 定义抓取操作的最大尝试次数
        max_pick_attempts = 5

        # 定义放置操作的最大尝试次数
        max_place_attempts = 5

        # 设定规划场景里的物体的名字标记，桌子table和目标物体target
        table_id = 'table'
        target_id = 'target'

        # 分离运行上一个代码后可能附着到机械臂上的目标物体
        self.scene.remove_attached_object(GRIPPER_FRAME, target_id)
        # 移除运行上一个代码后可能在规划场景里添加的桌子和目标物体
        self.scene.remove_world_object(table_id)
        self.scene.remove_world_object(target_id)
        # 给规划场景一定的更新时间
        rospy.sleep(1)

        # 机械臂先回到初始位置
        # self.xarm.set_named_target('Home')
        # self.xarm.go()
        rospy.sleep(1)

        # 设置桌子的长宽高 [l, w, h]
        table_size = [1.0, 1.2, 0.01]
        # 设置桌子的位姿
        table_pose = PoseStamped()
        table_pose.header.frame_id = REFERENCE_FRAME
        table_pose.pose.position.x = 0.0
        table_pose.pose.position.y = 0.0
        table_pose.pose.position.z = - table_size[2] / 2.0
        table_pose.pose.orientation.w = 1.0
        # 把桌子添加到规划场景中
        self.scene.add_box(table_id, table_pose, table_size)

        # 设置目标物体的长宽高 [l, w, h]
        target_size = [0.05, 0.05, 0.05]
        # 设置目标的位姿，让目标物体位于桌子上
        target_pose = PoseStamped()
        print 'tx, ty', t_x, t_y
        target_pose.header.frame_id = REFERENCE_FRAME
        target_pose.pose.position.x = 0.28 + t_x
        target_pose.pose.position.y = -t_y+0.03
        target_pose.pose.position.z = target_size[2] / 2.0 + gongzuotaigao
        target_pose.pose.orientation.w = 1.0
        # 把目标物体添加到规划场景中
        self.scene.add_box(target_id, target_pose, target_size)

        rospy.sleep(1)

        # 设置桌子table为抓取和放置操作的支撑面，使MoveIt!忽略物体放到桌子上时产生的碰撞警告
        self.xarm.set_support_surface_name(table_id)

        # 初始化抓取的目标位姿
        grasp_pose = target_pose
        grasp_pose.pose.position.z += 0.02
        theta = math.atan2(target_pose.pose.position.y, target_pose.pose.position.x)
        q = quaternion_from_euler(0, math.pi / 2, theta)
        grasp_pose.pose.orientation.x = q[0]
        grasp_pose.pose.orientation.y = q[1]
        grasp_pose.pose.orientation.z = q[2]
        grasp_pose.pose.orientation.w = q[3]

        # 设置靠近抓取点的方向的向量[x,y,z]
        pre_grasp_approach_direction = [0, 0, -1]
        # 生成grasp抓取列表
        grasps = self.make_grasps(grasp_pose, [table_id], pre_grasp_approach_direction)

        # 发布grasp_pose，用以在RViz中查看
        for grasp in grasps:
            self.gripper_pose_pub.publish(grasp.grasp_pose)
            rospy.sleep(0.2)

        # 设置result标记每次抓取尝试的结果
        result = None
        n_attempts = 0

        # 循环尝试抓取操作直到抓取成功或最大尝试次数用尽
        while result != MoveItErrorCodes.SUCCESS and n_attempts < max_pick_attempts:
            n_attempts += 1
            rospy.loginfo("Pick attempt: " + str(n_attempts))
            result = self.xarm.pick(target_id, grasps)
            rospy.sleep(0.2)

        # 设置一个放置目标位姿
        place_pose = PoseStamped()
        place_pose.header.frame_id = REFERENCE_FRAME
        __pos = [(0.2,-0.2,0.0),(0.24,-0.24,0.0),(0.2,-0.2,0.05)][self.count]

        place_pose.pose.position.x = __pos[0]
        place_pose.pose.position.y = __pos[1]
        place_pose.pose.position.z = target_size[2] / 2.0 + gongzuotaigao + __pos[2]
        # place_pose.pose.position.z += 0.02

        alpha = math.atan2(place_pose.pose.position.y, place_pose.pose.position.x)
        q = quaternion_from_euler(0, 0, alpha - theta)
        place_pose.pose.orientation.x = q[0]
        place_pose.pose.orientation.y = q[1]
        place_pose.pose.orientation.z = q[2]
        place_pose.pose.orientation.w = q[3]

        # 如果抓取成功，尝试物品放置操作。
        if result == MoveItErrorCodes.SUCCESS:
            # 重置标记操作结果的result和尝试次数
            result = None
            n_attempts = 0

            # 生成一系列放置位姿
            places = self.make_places(place_pose)

            # 循环放置直到放置成功或超过最大尝试次数
            while result != MoveItErrorCodes.SUCCESS and n_attempts < max_place_attempts:
                n_attempts += 1
                rospy.loginfo("Place attempt: " + str(n_attempts))
                for place in places:
                    result = self.xarm.place(target_id, place)
                    if result == MoveItErrorCodes.SUCCESS:
                        break
                rospy.sleep(0.2)

            if result != MoveItErrorCodes.SUCCESS:
                rospy.loginfo("Place operation failed after " + str(n_attempts) + " attempts.")
                return CallPickPlaceDemoResponse(False)
        else:
            rospy.loginfo("Pick operation failed after " + str(n_attempts) + " attempts.")
            return CallPickPlaceDemoResponse(False)

        # 回到初始位姿
        # self.xarm.set_named_target('Home')
        # self.xarm.go()
        # 闭合手爪
        self.gripper.set_joint_value_target(GRIPPER_CLOSED)
        self.gripper.go()

        rospy.sleep(1)
        # Remove leftover objects from a previous run
        self.scene.remove_world_object(table_id)
        self.scene.remove_world_object(target_id)
        self.scene.remove_attached_object(GRIPPER_FRAME, target_id)
        rospy.sleep(1)
        # 返回服务的响应success为True
        return CallPickPlaceDemoResponse(True)

    def make_grasps(self, initial_pose_stamped, allowed_touch_objects, pre_grasp_approach_direction):
        # 初始化抓取列表
        grasps = []
        # 把变量g初始化为Grasp消息类型的对象
        g = Grasp()

        # 设置 pre_grasp_posture和grasp_posture
        g.pre_grasp_posture = self.make_gripper_posture(GRIPPER_OPEN)
        g.grasp_posture = self.make_gripper_posture(GRIPPER_GRASP)

        # 设置靠近和撤离的方向以及距离
        g.pre_grasp_approach = self.make_gripper_translation(0.1, 0.12, pre_grasp_approach_direction)
        g.post_grasp_retreat = self.make_gripper_translation(0.08, 0.1, [0.0, 0.0, 1.0])

        # 设置grasp_pose
        g.grasp_pose = initial_pose_stamped

        # 设置这一个grasp的ID
        g.id = str(len(grasps))

        # 设置抓取过程中允许触碰的物体
        g.allowed_touch_objects = allowed_touch_objects

        # max_contact_force = 0 表示不设置抓握时要使用的最大接触力
        g.max_contact_force = 0

        # 把此grasp添加到grasps列表
        grasps.append(deepcopy(g))

        # 返回
        return grasps

    def make_places(self, init_pose):
        # Initialize the place location as a PlaceLocation message
        place = PlaceLocation()
        # Start with the input place pose
        place.place_pose = init_pose
        # 设置靠近放置点的方向、最小移动距离和期望距离，这里设置为沿着Z轴向下移动0.1米
        place.pre_place_approach.direction.header.frame_id = REFERENCE_FRAME;
        place.pre_place_approach.direction.vector.z = -1.0;
        place.pre_place_approach.min_distance = 0.08;
        place.pre_place_approach.desired_distance = 0.1;
        # 设置放置完成后机械臂的撤离方向、移动最小距离和期望距离，这里设置为沿着Z轴向上移动0.15米
        place.post_place_retreat.direction.header.frame_id = REFERENCE_FRAME;
        place.post_place_retreat.direction.vector.z = 1.0;
        place.post_place_retreat.min_distance = 0.12;
        place.post_place_retreat.desired_distance = 0.15;

        # A list of x shifts (meters) to try
        x_vals = [0, 0.005, 0.01, -0.005, -0.01]

        # A list of y shifts (meters) to try
        y_vals = [0, 0.005, 0.01, -0.005, -0.01]

        # A list to hold the places
        places = []

        # Generate a place pose for each angle and translation
        for y in y_vals:
            for x in x_vals:
                place.place_pose.pose.position.x = init_pose.pose.position.x + x
                place.place_pose.pose.position.y = init_pose.pose.position.y + y

                # Append this place pose to the list
                places.append(deepcopy(place))

        # Return the list
        return places

    # 通过传入的向量vector和最小距离、期望距离，生成GripperTranslation消息类型并返回
    def make_gripper_translation(self, min_dist, desired, vector):
        # Initialize the gripper translation object
        g = GripperTranslation()

        # Set the direction vector components to the input
        g.direction.vector.x = vector[0]
        g.direction.vector.y = vector[1]
        g.direction.vector.z = vector[2]

        # The vector is relative to the gripper frame
        g.direction.header.frame_id = REFERENCE_FRAME

        # Assign the min and desired distances from the input
        g.min_distance = min_dist
        g.desired_distance = desired
        return g

    # 通过手爪关节的位置生成JointTrajectory消息类型的轨迹返回值
    def make_gripper_posture(self, joint_positions):
        # Initialize the joint trajectory for the gripper joints
        t = JointTrajectory()

        # Set the joint names to the gripper joint names
        t.joint_names = GRIPPER_JOINT_NAMES

        # Initialize a joint trajectory point to represent the goal
        tp = JointTrajectoryPoint()

        # Assign the trajectory joint positions to the input positions
        tp.positions = joint_positions

        # Set the gripper effort
        tp.effort = GRIPPER_EFFORT

        tp.time_from_start = rospy.Duration(5)

        # Append the goal point to the trajectory points
        t.points.append(tp)

        # Return the joint trajectory
        return t


if __name__ == "__main__":
    try:
        ColorRecognizeAndPick()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
