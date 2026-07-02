#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import PoseStamped
from vision_msgs.msg import Detection2DArray
import random

TARGET_CLASS = rospy.get_param('/auto_grasp/target_class', 'bottle')

def detections_cb(msg):
    # 遍历检测结果，若存在目标类别则生成抓取位姿（示例）
    for det in msg.detections:
        # 兼容不同发布格式，尝试读取类别名
        cls = ''
        if det.results:
            hyp = det.results[0]
            if hyp.id:
                cls = str(hyp.id)
            if hasattr(hyp, 'hypothesis') and hasattr(hyp.hypothesis, 'class_id'):
                cls = hyp.hypothesis.class_id
        if cls == TARGET_CLASS:
            rospy.loginfo('检测到目标: %s，生成抓取姿态' % cls)
            pose = PoseStamped()
            pose.header.frame_id = 'base_link'
            pose.pose.position.x = random.uniform(0.2, 0.5)
            pose.pose.position.y = random.uniform(-0.2, 0.2)
            pose.pose.position.z = 0.1
            pose.pose.orientation.w = 1.0
            rospy.loginfo('抓取位姿: %s' % pose)
            # TODO: 调用MoveIt执行抓取
            break

def main():
    rospy.init_node('auto_grasp_control')
    rospy.Subscriber('/yolov8/detections', Detection2DArray, detections_cb)
    rospy.spin()

if __name__ == '__main__':
    main()

