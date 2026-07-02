#!/usr/bin/env python3
import rospy
import actionlib
from geometry_msgs.msg import PoseStamped
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from std_srvs.srv import Empty
from std_msgs.msg import String
from xarm_pick_place.srv import TargetPickPose, ArmControl


def send_nav_goal(target):
    client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
    rospy.loginfo('Waiting for move_base...')
    client.wait_for_server()
    goal = MoveBaseGoal()
    goal.target_pose = target
    rospy.loginfo('Sending nav goal to (%.2f, %.2f, %.2f)',
                  target.pose.position.x, target.pose.position.y, target.pose.position.z)
    client.send_goal(goal)
    client.wait_for_result()
    state = client.get_state()
    rospy.loginfo('Navigation finished with state %d', state)
    return state == 3  # SUCCEEDED


def wait_detection(timeout_sec):
    # Optional: wait for YOLO detection topic; fallback immediately if not available
    detections_topic = rospy.get_param('~detections_topic', '/detections')
    msg = rospy.wait_for_message(detections_topic, String, timeout=timeout_sec)
    rospy.loginfo('Got detection: %s', getattr(msg, 'data', ''))
    return True


def call_pick(place=False):
    rospy.wait_for_service('/xarm_pick_place/ArmControl')
    ctrl = rospy.ServiceProxy('/xarm_pick_place/ArmControl', ArmControl)
    mode = 2 if place else 1
    rospy.loginfo('Calling ArmControl mode=%d', mode)
    resp = ctrl(mode)
    return resp.success


def call_target_pick_pose(pose):
    rospy.wait_for_service('/xarm_pick_place/TargetPickPose')
    srv = rospy.ServiceProxy('/xarm_pick_place/TargetPickPose', TargetPickPose)
    rospy.loginfo('Setting target pick pose in frame %s', pose.header.frame_id)
    return srv(pose.header.frame_id, pose.pose)


def main():
    rospy.init_node('full_chain_coordinator')

    # 1) Build target nav goal
    target = PoseStamped()
    target.header.frame_id = rospy.get_param('~nav_frame', 'odom')
    target.pose.position.x = rospy.get_param('~target_x', 1.0)
    target.pose.position.y = rospy.get_param('~target_y', 0.0)
    target.pose.orientation.w = 1.0

    # 2) Navigate
    if not send_nav_goal(target):
        rospy.logerr('Navigation failed, aborting full chain')
        return

    # 3) Wait for detection (non-fatal)
    try:
        wait_detection(timeout_sec=5.0)
    except Exception as e:
        rospy.logwarn('Detection wait skipped or failed: %s', e)

    # 4) Optionally set pick pose (fallback to a default in front of arm)
    pick_pose = PoseStamped()
    pick_pose.header.frame_id = rospy.get_param('~pick_frame', 'base_link')
    pick_pose.pose.position.x = rospy.get_param('~pick_x', 0.45)
    pick_pose.pose.position.y = rospy.get_param('~pick_y', 0.0)
    pick_pose.pose.position.z = rospy.get_param('~pick_z', 0.10)
    pick_pose.pose.orientation.w = 1.0
    try:
        call_target_pick_pose(pick_pose)
    except Exception as e:
        rospy.logwarn('TargetPickPose not set: %s', e)

    # 5) Pick action
    if not call_pick(place=False):
        rospy.logerr('Pick failed')
        return
    rospy.loginfo('Pick succeeded')

    # 6) Place action (optional)
    if rospy.get_param('~do_place', False):
        if call_pick(place=True):
            rospy.loginfo('Place succeeded')
        else:
            rospy.logwarn('Place failed')


if __name__ == '__main__':
    main()



