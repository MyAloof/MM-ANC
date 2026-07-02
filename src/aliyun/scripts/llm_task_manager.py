#!/home/martin/miniconda3/envs/pytorch/bin/python
# -*- coding: utf-8 -*-

import sys
import os
import time
import traceback

# ======================================================================
# ★ 核心防御：强制注入 ROS 环境变量，防止 gnome-terminal 丢失 Python 路径！
# ======================================================================
sys.path.append('/opt/ros/noetic/lib/python3/dist-packages')
sys.path.append('/mnt/d/linux_program/catkin_ws/devel/lib/python3/dist-packages')

try:
    import rospy
    import json
    import dashscope
    from dashscope import Generation
    import actionlib
    from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
    from tf.transformations import quaternion_from_euler
    from std_srvs.srv import Empty

    from xarm_pick_place.srv import TargetPickPose, TargetPickPoseRequest
    from yolo_detection.srv import GetObjectPose, GetObjectPoseRequest
except Exception as e:
    print("======================================================")
    print("❌ 导入库失败！(通常是因为新终端丢失了 ROS 或 Conda 环境变量)")
    print("错误信息：")
    print(traceback.format_exc())
    print("======================================================")
    print("窗口将在此冻结 60 秒以便查看报错，请截图排查...")
    time.sleep(60)
    sys.exit(1)


class RobotBrain:
    def __init__(self):
        rospy.init_node('llm_task_manager', anonymous=True)
        
        # ========================================================
        # ★ 完美黄金停车位计算：
        # 桌沿在 Y=2.75，小车前半截长 0.25。
        # 目标点设为 Y=2.45，则车头在 Y=2.70，离桌子仅 5 厘米！
        # 苹果在 Y=2.80，机械臂基座(Y=2.45)到苹果距离为 35 厘米，处于最佳抓取区间！
        # ========================================================
        self.locations = {
            "table":  (0.730, 2.450, 1.570),
            "桌子":   (0.730, 2.450, 1.570),
            "苹果桌": (0.730, 2.450, 1.570),

            "水瓶桌": (-5.220, 5.510, 1.570), 
            "大门":   (-4.440, 0.270, 0.0),
            "初始点": (-4.440, 0.270, 0.0),
        }
        
        # 自动补齐 API KEY，防止新终端继承失败
        if not os.environ.get("DASHSCOPE_API_KEY"):
            os.environ["DASHSCOPE_API_KEY"] = "sk-23c68d1c01cc40aeaa3613f84e5f4dce"
            rospy.logwarn("由于终端隔离，已自动在内部注入 DASHSCOPE_API_KEY。")
            
        rospy.loginfo("正在连接底盘导航系统 (move_base) ...")
        self.nav_client = actionlib.SimpleActionClient('move_base', MoveBaseAction)
        if not self.nav_client.wait_for_server(rospy.Duration(2.0)):
            rospy.logwarn("未检测到 move_base，部分导航指令可能会跳过。")
        else:
            rospy.loginfo("导航系统连接成功！")

        rospy.loginfo("==== 阿里云通义千问大模型调度大脑已完全启动 ====")

    def call_aliyun_llm(self, user_command):
        rospy.loginfo(f"🧠 [LLM] 正在深度解析用户指令: '{user_command}' ...")
        system_prompt = """
        你是一个智能机器人的中央控制大脑。机器人拥有三个底层模块：
        1. NAVIGATE (自主导航)：移动到指定的地点（如 "桌子", "苹果桌", "初始点"）。
        2. DETECT (物体检测)：使用视觉寻找物体（输出目标名时请尽量输出标准英文单词，如 "apple", "bottle", "cup"）。
        3. PICK (运动规划抓取)：对前置 DETECT 识别到的物体进行机械臂抓取（目标名称需要与DETECT保持一致）。
        
        请将用户的自然语言指令拆解为顺序执行的任务列表。
        必须严格输出 JSON 数组格式，绝对不要包含任何其他废话或 markdown 标记。
        
        【标准示例】
        用户：去桌子那里帮我拿一个苹果
        输出：
        [
            {"action": "NAVIGATE", "target": "桌子"},
            {"action": "DETECT", "target": "apple"},
            {"action": "PICK", "target": "apple"}
        ]
        """
        try:
            response = Generation.call(
                model='qwen-plus',
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_command}
                ],
                result_format='message'
            )
            if response.status_code == 200:
                result_text = response.output.choices[0]['message']['content']
                result_text = result_text.replace('```json', '').replace('```', '').strip()
                return json.loads(result_text)
            else:
                rospy.logerr(f"[LLM] 阿里云 API 失败: {response.message}")
                return []
        except Exception as e:
            rospy.logerr(f"[LLM] JSON 解析出错: {str(e)}")
            return []

    def execute_navigation(self, target_name):
        rospy.loginfo(f"🚀 [NAVIGATE] 规划路径中，前往目标地点: {target_name} ...")
        if target_name not in self.locations:
            rospy.logwarn(f"未知地点: {target_name}，取消导航。")
            return False
            
        try:
            rospy.wait_for_service('/move_base/clear_costmaps', timeout=1.0)
            clear_costmaps = rospy.ServiceProxy('/move_base/clear_costmaps', Empty)
            clear_costmaps()
            rospy.sleep(0.5) 
        except Exception:
            pass

        x, y, theta = self.locations[target_name]
        goal = MoveBaseGoal()
        goal.target_pose.header.frame_id = "map"
        goal.target_pose.header.stamp = rospy.Time.now()
        
        goal.target_pose.pose.position.x = x
        goal.target_pose.pose.position.y = y
        goal.target_pose.pose.position.z = 0.0
        
        q = quaternion_from_euler(0, 0, theta)
        goal.target_pose.pose.orientation.x = q[0]
        goal.target_pose.pose.orientation.y = q[1]
        goal.target_pose.pose.orientation.z = q[2]
        goal.target_pose.pose.orientation.w = q[3]

        self.nav_client.send_goal(goal)
        wait = self.nav_client.wait_for_result(rospy.Duration(120.0))
        
        if not wait:
            rospy.logerr("❌ [NAVIGATE] 导航超时！")
            self.nav_client.cancel_goal()
            return False
        return self.nav_client.get_state() == actionlib.GoalStatus.SUCCEEDED

    def execute_detection(self, object_name):
        object_name = object_name.lower()
        rospy.loginfo(f"👁️ [DETECT] 启动 3D 视觉模块，搜索目标: {object_name} ...")
        try:
            rospy.wait_for_service('/yolo/get_object_pose', timeout=5.0)
            yolo_srv = rospy.ServiceProxy('/yolo/get_object_pose', GetObjectPose)
            req = GetObjectPoseRequest()
            req.object_name = object_name
            req.timeout = 5.0
            resp = yolo_srv(req)
            if resp.success:
                # ★ 核心防穿模机制：强行把抓取点抬高
                safe_z = 0.55
                final_z = safe_z if resp.z < 0.55 else resp.z
                rospy.loginfo(f"🎯 [DETECT] 锁定目标 {resp.class_name}！位置: ({resp.x:.3f}, {resp.y:.3f}, {final_z:.3f})")
                return (resp.x, resp.y, final_z) 
            else:
                rospy.logerr(f"❌ [DETECT] 未发现 {object_name}。")
                return None
        except Exception as e:
            rospy.logerr(f"❌ [DETECT] YOLO 服务异常: {e}")
            return None

    def execute_pick(self, coords):
        x, y, z = coords
        rospy.loginfo(f"🦾 [PICK] MoveIt! 逆运动学规划中，尝试抓取空间坐标: ({x:.3f}, {y:.3f}, {z:.3f})")
        try:
            rospy.wait_for_service('/arm/pickup', timeout=5.0)
            pick_srv = rospy.ServiceProxy('/arm/pickup', TargetPickPose)
            resp = pick_srv(TargetPickPoseRequest(x=x, y=y, z=z))
            if resp.success:
                rospy.loginfo("✅ [PICK] 抓取动作执行完毕！")
                return True
            else:
                rospy.logerr("❌ [PICK] 抓取规划失败 (可能超出工作空间或存在碰撞危险)。")
                return False
        except Exception as e:
            rospy.logerr(f"❌ [PICK] 抓取服务未响应: {e}")
            return False

    def run_task(self, user_command):
        task_list = self.call_aliyun_llm(user_command)
        if not task_list: 
            rospy.logwarn("任务生成为空，结束本次执行。")
            return
            
        rospy.loginfo(f"📋 生成的执行流:\n{json.dumps(task_list, ensure_ascii=False, indent=2)}")
        last_detected_coords = None
        
        for step in task_list:
            action = step.get("action")
            target = step.get("target")
            
            if action == "NAVIGATE":
                success = self.execute_navigation(target)
                if not success: break
            elif action == "DETECT":
                last_detected_coords = self.execute_detection(target)
                if not last_detected_coords: break
            elif action == "PICK":
                if not last_detected_coords:
                    last_detected_coords = self.execute_detection(target)
                if last_detected_coords: 
                    self.execute_pick(last_detected_coords)
                    
        rospy.loginfo("============== 当前任务流结束 ==============\n")

if __name__ == '__main__':
    try:
        # ★ 过滤 ROS launch 传入的隐藏参数
        argv = rospy.myargv(argv=sys.argv)
        
        print("==================================================")
        print(" 🤖 大模型任务交互终端启动中...")
        print("==================================================")
        
        brain = RobotBrain()
        
        # 判断是接收参数还是进入打字交互模式
        if len(argv) > 1:
            command = ' '.join(argv[1:])
            print(f"检测到预设指令，直接执行: {command}")
            brain.run_task(command)
        else:
            while not rospy.is_shutdown():
                try:
                    user_input = input("\n🎙️ 请输入自然语言指令 (输入 'q' 退出): ")
                    if user_input.lower() == 'q': break
                    if user_input.strip() == "": continue
                    brain.run_task(user_input)
                except EOFError:
                    rospy.sleep(1.0)
                
    except Exception as e:
        print("\n❌ 发生致命错误导致崩溃！")
        print(traceback.format_exc())
        print("\n窗口将在此冻结 600 秒以便查看报错信息...")
        time.sleep(600)