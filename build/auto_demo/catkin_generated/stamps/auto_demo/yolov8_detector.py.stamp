#!/usr/bin/env python3
# -- YOLOv8物体检测ROS节点模板 --
import rospy
import os
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2DArray
import cv2
from ultralytics import YOLO
from cv_bridge import CvBridge

BRIDGE = CvBridge()
# 允许用环境变量覆盖权重路径
MODEL_PATH = os.environ.get('YOLOV8_WEIGHTS', '/path/to/your/yolov8.pt')  # 请替换或通过环境变量设置

class Yolov8DetectorROS:
    def __init__(self):
        if not os.path.exists(MODEL_PATH) or MODEL_PATH.endswith('.pt') is False:
            rospy.logwarn('YOLOv8权重路径未设置或不存在，请设置环境变量 YOLOV8_WEIGHTS 或修改脚本中的 MODEL_PATH')
        self.model = YOLO(MODEL_PATH)
        self.pub = rospy.Publisher('/yolov8/detections', Detection2DArray, queue_size=10)
        rospy.Subscriber('/camera_link/image_raw', Image, self.cb)
    def cb(self, msg):
        img = BRIDGE.imgmsg_to_cv2(msg, 'bgr8')
        results = self.model(img)
        det_msg = Detection2DArray()
        # TODO: 将results解析为Detection2DArray（根据ultralytics版本进行字段解析）
        self.pub.publish(det_msg)
if __name__ == '__main__':
    rospy.init_node('yolov8_detector_node')
    Yolov8DetectorROS()
    rospy.spin()

