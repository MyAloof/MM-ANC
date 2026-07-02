#!/usr/bin/env python
# -*- coding: utf-8 -*-

import rospy
import cv2
import numpy as np
from sensor_msgs.msg import Image, PointCloud2
from cv_bridge import CvBridge, CvBridgeError
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from moveit_commander import MoveGroupCommander, PlanningSceneInterface
from moveit_msgs.msg import Grasp, PlaceLocation, GripperTranslation, MoveItErrorCodes
import tf
from tf.transformations import quaternion_from_euler, euler_from_quaternion
import matplotlib.pyplot as plt

# 内参标定数据
CAMERA_MATRIX = np.array([
    [635.931343, 0.000000, 326.670840],
    [0.000000, 632.724634, 236.707899],
    [0.000000, 0.000000, 1.000000]
])
qw = 0.421086787544
qx = -0.260381023847
qy = 0.179039890001
qz = 0.850195481971
x = 0.78346712812
y = -0.323218725212
z = 0.80870337982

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
from xarm_moveit_demo.srv._CallPickPlaceDemo import CallPickPlaceDemo

GROUP_NAME_ARM = 'xarm'
GROUP_NAME_GRIPPER = 'gripper'
REFERENCE_FRAME = 'base_link'
GRIPPER_FRAME = 'gripper_link'
GRIPPER_OPEN = [0.68, 0.68]
GRIPPER_CLOSED = [0.0, 0.0]
GRIPPER_JOINT_NAMES = ['gripper_1_joint', 'gripper_2_joint']
GRIPPER_EFFORT = [1.0, 1.0]
# plt.ion()
camera_k = np.array(
    [[618.4448852539062, 0.0, 301.3974304199219],
     [0.0, 618.3847045898438, 229.4063262939453],
     [0.0, 0.0, 1.0]]
)


class ColorRecognizeAndPick:
    def __init__(self):
        rospy.init_node('color_recognize_and_pick')
        self.xarm = MoveGroupCommander(GROUP_NAME_ARM)
        self.gripper = MoveGroupCommander(GROUP_NAME_GRIPPER)
        self.scene = PlanningSceneInterface()
        self.bridge = CvBridge()

        self.image_sub = rospy.Subscriber("/camera/color/image_raw", Image, self.result_image_callback)
        self.image_depth = rospy.Subscriber("/camera/aligned_depth_to_color/image_raw", Image,
                                            self.result_depth_callback)
        self.pick_place_srv = rospy.Service('/xarm_vision_pickup', CallPickPlaceDemo, self.call_pick_place)
        self.xarm.set_named_target('Home')
        self.xarm.go()

        # 从参数服务器获取HSV阈值，如果没有获取到则使用默认值
        self.H_min = rospy.get_param('~H_min', 156)  # 举例的默认值，根据需要设置
        self.S_min = rospy.get_param('~S_min', 180)
        self.V_min = rospy.get_param('~V_min', 43)
        self.H_max = rospy.get_param('~H_max', 255)  # 举例的默认值，根据需要设置
        self.S_max = rospy.get_param('~S_max', 46)
        self.V_max = rospy.get_param('~V_max', 255)

        self.H_min = 156
        self.S_min = 36
        self.V_min = 113
        self.H_max = 180
        self.S_max = 208
        self.V_max = 255

        self.img = None
        self.depth = None
        self.box = None
        print('init finish')

    def result_depth_callback(self, data):
        # print('result_depth_callback')
        result_cv_image = self.bridge.imgmsg_to_cv2(data, "16UC1")
        self.depth = result_cv_image.copy()

    def result_image_callback(self, data):
        # print('in result_image_callback')
        # 处理接收到的图像消息
        try:
            result_cv_image = self.bridge.imgmsg_to_cv2(data, "bgr8")

            # 这里可以添加代码来处理接收到的图像，例如显示图像或进一步处理
            if self.box:
                x1, y1, x2, y2 = self.box
                result_cv_image = cv2.rectangle(result_cv_image, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.imshow("Result Image", result_cv_image)
            self.img = result_cv_image.copy()
            cv2.waitKey(1)  # 等待1ms以观察图像
        except CvBridgeError as e:
            rospy.logerr("CV Bridge Error: {0}".format(e))

    def call_pick_place(self, _):
        self.color_detection(self.img.copy())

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
                self.pick_and_place(target_pose)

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
        pos = np.dot(np.linalg.inv(camera_k), pos)
        print(pos)
        x, y, z = pos[:, 0]
        pos = np.array([x, y, z, 1]).reshape((4, 1))

        # 在基坐标系下的位置
        base_link_point = np.dot(HAND_EYE_TRANSFORM, pos)
        print(base_link_point)

        # target_pose = PoseStamped()
        # target_pose.header.frame_id = REFERENCE_FRAME
        # target_pose.pose.position = Point(*base_link_point[:3])
        # print(euler_from_quaternion(
        #     [base_link_point[3], HAND_EYE_TRANSFORM[0][3], HAND_EYE_TRANSFORM[1][3], HAND_EYE_TRANSFORM[2][3]]))
        # target_pose.pose.orientation = Quaternion(*euler_from_quaternion(
        #     [base_link_point[3], HAND_EYE_TRANSFORM[0][3], HAND_EYE_TRANSFORM[1][3], HAND_EYE_TRANSFORM[2][3]]))
        # # exit()
        return base_link_point

    def tf_transform(self, from_frame, to_frame, point):
        # 使用TF进行坐标变换
        listener = tf.TransformListener()
        try:
            trans = listener.lookupTransform(from_frame, to_frame, rospy.Time(0))
            base_link_point = tf.transformations.compose_matrix(
                translate=point,
                rotations=trans[:3, :3]
            ).transform
            return base_link_point
        except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
            rospy.loginfo("TF Exception")
            return None

    def pick_and_place(self, target_pose):
        # 执行抓取和放置操作
        grasps = self.make_grasps(target_pose)
        places = self.make_places(target_pose)

        # 尝试抓取
        pick_result = self.xarm.pick(self.target_id, grasps)
        if pick_result != MoveItErrorCodes.SUCCESS:
            rospy.loginfo("Pick operation failed")
            return

        # 尝试放置
        place_result = self.xarm.place(self.target_id, places)
        if place_result != MoveItErrorCodes.SUCCESS:
            rospy.loginfo("Place operation failed")
            return

        # 回到初始位姿
        self.xarm.set_named_target('Home')
        self.xarm.go()

    def make_grasps(self, initial_pose_stamped):
        grasps = []
        g = Grasp()
        g.pre_grasp_posture = self.make_gripper_posture(GRIPPER_OPEN)
        g.grasp_posture = self.make_gripper_posture(GRIPPER_CLOSED)
        g.pre_grasp_approach = self.make_gripper_translation(0.06, 0.1, [0, 0.0, -1.0])
        g.post_grasp_retreat = self.make_gripper_translation(0.06, 0.1, [0.0, 0.0, 1.0])
        g.grasp_pose = initial_pose_stamped
        g.allowed_touch_objects = []
        g.max_contact_force = 0
        grasps.append(g)
        return grasps

    def make_gripper_posture(self, joint_positions):
        t = JointTrajectory()
        t.joint_names = GRIPPER_JOINT_NAMES
        tp = JointTrajectoryPoint()
        tp.positions = joint_positions
        tp.effort = GRIPPER_EFFORT
        tp.time_from_start = rospy.Duration(5)
        t.points.append(tp)
        return t

    def make_gripper_translation(self, min_dist, desired, vector):
        g = GripperTranslation()
        g.direction.vector.x = vector[0]
        g.direction.vector.y = vector[1]
        g.direction.vector.z = vector[2]
        g.direction.header.frame_id = GRIPPER_FRAME
        g.min_distance = min_dist
        g.desired_distance = desired
        return g

    def make_places(self, initial_pose_stamped):
        places = []
        p = PlaceLocation()
        p.place_pose = initial_pose_stamped
        p.pre_place_approach.direction.header.frame_id = REFERENCE_FRAME
        p.pre_place_approach.direction.vector.z = -1.0
        p.pre_place_approach.min_distance = 0.05
        p.pre_place_approach.desired_distance = 0.08
        p.post_place_retreat.direction.header.frame_id = REFERENCE_FRAME
        p.post_place_retreat.direction.vector.z = 1.0
        p.post_place_retreat.min_distance = 0.06
        p.post_place_retreat.desired_distance = 0.08
        places.append(p)
        return places


if __name__ == "__main__":
    try:
        ColorRecognizeAndPick()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
