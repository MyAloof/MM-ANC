#!/usr/bin/env python
import rospy
import tf
from geometry_msgs.msg import Pose
def object_position_pose(t,o):
    #话题名为： objection_position_pose，
    #后面订阅这个话题时要使用这个名字
    pub = rospy.Publisher('/objection_position_pose',Pose,queue_size=10)
    p = Pose()
    rate = rospy.Rate(5)
    p.position.x = t[0]
    p.position.y = t[1]
    p.position.z = t[2]

    p.orientation.x = o[0]
    p.orientation.y = o[1]
    p.orientation.z = o[2]
    p.orientation.w = o[3]
    pub.publish(p)
    rate.sleep()

if __name__ == '__main__':
   rospy.init_node('tf_listener',anonymous=True)#初始化一个节点
   listener = tf.TransformListener()
   rate = rospy.Rate(10.0)
   while not rospy.is_shutdown():
   #主要需要修改的就是这个地方，前面的world是你的机械臂的世界坐标系，一般不要修改，后面的object_33是目标坐标系的名字，需要修改，这个名字需要与你在rviz下面看到的名字保持一致.看下图。
   #这一步就是将目标的坐标从目标坐标系转换到世界诶坐标系。注意这个(trans,rot) ，后面会用到，分别表示旋转和平移。
       try:
           (trans,rot) = listener.lookupTransform('/base_link', '/object_12', rospy.Time(0))
           print("trans:")
           print(trans)
           print("rot:")
           print(rot)
           object_position_pose(trans,rot)
       except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
           continue
       rate.sleep()