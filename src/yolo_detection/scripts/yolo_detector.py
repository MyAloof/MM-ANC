#!/home/martin/miniconda3/envs/pytorch/bin/python
# -*- coding: utf-8 -*-

import rospy
import math
import tf2_ros
import tf.transformations as tft
from sensor_msgs.msg import Image, CameraInfo
from yolo_detection.srv import GetObjectPose, GetObjectPoseResponse
from ultralytics import YOLO
import cv2
import numpy as np

# 针对Gazebo仿真环境的“指鹿为马”映射表
YOLO_NAME_MAP = {
    "bottle": "bottle",
    "cup":     "cup",
    "apple":   "apple",
    # --- 仿真苹果专属补丁 ---
    "sports ball": "apple",  
    "umbrella": "apple",     
    "orange":  "apple",      
    "bowl":    "apple",      
    "frisbee": "apple",      
    "mouse":   "apple",      
    "clock":   "apple",      
    # -----------------------
    "banana":  "banana",
    "car":     "car",
    "person":  "person",
    "chair":   "chair",
    "book":    "book",
}

class YOLODetector:
    def __init__(self):
        rospy.init_node('yolo_detector_node', anonymous=True)

        self.base_frame = rospy.get_param("~base_frame", "base_link")
        self.camera_frame = rospy.get_param("~camera_frame", "camera_link_optical")
        
        self.conf_threshold = rospy.get_param("~conf_threshold", 0.10)
        
        rospy.loginfo("[yolo_detector] 正在加载 YOLOv8 模型 (Python 3.10 + RTX 5060 CUDA 环境)...")
        self.model = YOLO("/mnt/d/linux_program/catkin_ws/src/yolo_detection/yolov8n.pt")
        self.model.to(0) 
        rospy.loginfo("[yolo_detector] 模型加载完成！当前处于【省电休眠】模式。")

        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer)

        self.latest_color = None
        self.latest_depth = None
        self.camera_info = None

        rospy.Subscriber(rospy.get_param("~image_topic", "/end_camera/image_raw"), Image, self.color_cb)
        rospy.Subscriber(rospy.get_param("~depth_topic", "/end_camera/depth/image_raw"), Image, self.depth_cb)
        rospy.Subscriber(rospy.get_param("~depth_info_topic", "/end_camera/depth/camera_info"), CameraInfo, self.info_cb)

        rospy.Service('/yolo/get_object_pose', GetObjectPose, self.handle_get_pose)

    def color_cb(self, msg):
        try:
            img = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
            self.latest_color = img
        except Exception as e: 
            pass

    def depth_cb(self, msg):
        try:
            depth_img = np.frombuffer(msg.data, dtype=np.float32).reshape(msg.height, msg.width)
            self.latest_depth = depth_img
        except Exception as e: 
            pass

    def info_cb(self, msg):
        self.camera_info = msg

    def handle_get_pose(self, req):
        target_name = req.object_name.lower()
        timeout = req.timeout if req.timeout > 0 else 5.0
        
        rospy.loginfo(f"======== 视觉模块被唤醒 ========")
        rospy.loginfo(f"[yolo_detector] 开始寻找目标: {target_name} (RTX 5060 火力全开)")
        
        start_time = rospy.Time.now()
        rate = rospy.Rate(5)
        
        while (rospy.Time.now() - start_time).to_sec() < timeout:
            if self.latest_color is None or self.latest_depth is None or self.camera_info is None:
                rate.sleep()
                continue
            
            img = self.latest_color.copy()
            depth_img = self.latest_depth.copy()
            
            results = self.model.predict(img, conf=self.conf_threshold, verbose=False, device=0)
            
            for r in results:
                boxes = r.boxes
                for box in boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    cls_name = self.model.names[cls_id].lower()
                    
                    rospy.loginfo(f"[读心术] 视觉雷达看到: '{cls_name}', 相似度: {conf:.2f}")
                    
                    mapped_name = YOLO_NAME_MAP.get(cls_name, cls_name)
                    
                    if mapped_name == target_name or cls_name == target_name:
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        
                        z_c = self._get_median_depth(depth_img, x1, y1, x2, y2)
                        if z_c is None or z_c <= 0 or math.isnan(z_c):
                            continue
                            
                        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                        fx, fy = self.camera_info.K[0], self.camera_info.K[4]
                        cx_K, cy_K = self.camera_info.K[2], self.camera_info.K[5]
                        
                        x_c = (cx - cx_K) * z_c / fx
                        y_c = (cy - cy_K) * z_c / fy
                        
                        try:
                            # 🌟 核心修复：纯数学矩阵降维打击，完美绕过 PyKDL！
                            
                            # 1. 向 TF 树索要坐标系之间的相对平移和旋转关系
                            trans = self.tf_buffer.lookup_transform(self.base_frame, self.camera_frame, rospy.Time(0), rospy.Duration(1.0))
                            
                            # 2. 提取平移向量
                            tx = trans.transform.translation.x
                            ty = trans.transform.translation.y
                            tz = trans.transform.translation.z
                            
                            # 3. 提取四元数并转换为 3x3 旋转矩阵
                            rx = trans.transform.rotation.x
                            ry = trans.transform.rotation.y
                            rz = trans.transform.rotation.z
                            rw = trans.transform.rotation.w
                            rot_mat = tft.quaternion_matrix([rx, ry, rz, rw])[:3, :3]
                            
                            # 4. 执行空间几何变换：旋转矩阵 * 坐标系点 + 平移向量
                            pt_cam_vec = np.array([x_c, y_c, z_c])
                            pt_base_vec = np.dot(rot_mat, pt_cam_vec) + np.array([tx, ty, tz])
                            
                            # 5. 打包结果发送
                            resp = GetObjectPoseResponse()
                            resp.success = True
                            resp.class_name = target_name
                            resp.confidence = conf
                            resp.x, resp.y, resp.z = pt_base_vec[0], pt_base_vec[1], pt_base_vec[2]
                            
                            rospy.loginfo(f"[yolo_detector] 🎯 完美锁定！真实识别为 [{cls_name}], 已映射为 [{target_name}]")
                            rospy.loginfo(f"坐标: (X:{resp.x:.3f}, Y:{resp.y:.3f}, Z:{resp.z:.3f})")
                            rospy.loginfo(f"======== 视觉模块重归休眠 ========")
                            return resp
                        except Exception as e:
                            rospy.logwarn(f"[yolo_detector] TF 数学计算或查找失败: {e}")
            
            rate.sleep()
            
        rospy.logwarn(f"[yolo_detector] ❌ 超时！在这 {timeout} 秒内没有看到 {target_name}")
        return GetObjectPoseResponse(success=False)

    @staticmethod
    def _get_median_depth(depth_img, x1, y1, x2, y2):
        h, w = depth_img.shape
        x1_c, y1_c = max(0, x1), max(0, y1)
        x2_c, y2_c = min(w - 1, x2), min(h - 1, y2)
        if x2_c <= x1_c or y2_c <= y1_c:
            return None
        roi = depth_img[y1_c:y2_c, x1_c:x2_c].copy()
        roi = roi[roi > 0]
        roi = roi[~np.isnan(roi)]
        if roi.size == 0:
            return None
        return float(np.median(roi))

if __name__ == '__main__':
    try:
        YOLODetector()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass