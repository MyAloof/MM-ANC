import rospy
import cv2
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import os
save_dir = '/tmp/yolo_sim_imgs/'
os.makedirs(save_dir,exist_ok=True)
bridge = CvBridge()
cnt = [0]
def cb(msg):
    img = bridge.imgmsg_to_cv2(msg,'bgr8')
    fname = os.path.join(save_dir, f'img_{cnt[0]:05d}.png')
    cv2.imwrite(fname, img)
    print(f'Save {fname}')
    cnt[0] += 1
rospy.init_node('capture_sim_imgs')
rospy.Subscriber('/camera_link/image_raw', Image, cb)
rospy.spin()
