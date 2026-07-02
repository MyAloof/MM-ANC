#!/usr/bin/env python3
import rospy
import os
from std_msgs.msg import String
from geometry_msgs.msg import PoseStamped

# 简单词典映射（可由环境变量/配置文件覆盖）
DEFAULT_GOALS = {
    '去桌子': [1.2, 0.8, 0.0],
    '去瓶子': [0.6, -0.4, 0.0],
    '回起点': [0.0, 0.0, 0.0]
}

def load_goals_from_env():
    # 可通过环境变量NLP_GOALS传入JSON字符串覆盖，留空使用默认
    import json
    env = os.environ.get('NLP_GOALS', '')
    if env:
        try:
            return json.loads(env)
        except Exception:
            rospy.logwarn('NLP_GOALS 解析失败，将使用默认目标映射')
    return DEFAULT_GOALS

def publish_goal_from_intent(nl_text):
    goals = load_goals_from_env()
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    # 简单匹配：找到包含关键短语的目标
    for k, v in goals.items():
        if k in nl_text:
            pose.pose.position.x = v[0]
            pose.pose.position.y = v[1]
            pose.pose.position.z = v[2]
            pose.pose.orientation.w = 1.0
            pub.publish(pose)
            rospy.loginfo('NLP指令[%s]→目标位姿%s' % (nl_text, v))
            return
    rospy.logwarn('未匹配到NLP目标关键字：%s' % nl_text)

def cb(msg):
    publish_goal_from_intent(msg.data)

if __name__ == '__main__':
    rospy.init_node('nlp_intent_to_goal_node')
    pub = rospy.Publisher('/move_base_simple/goal', PoseStamped, queue_size=1)
    rospy.Subscriber('/nlp_query', String, cb)
    rospy.spin()

