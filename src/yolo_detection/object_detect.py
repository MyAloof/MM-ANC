# 物体识别模块 
from ultralytics import YOLO
import cv2
import numpy as np
import json  # 用来保存识别结果，方便ROS项目读取

# ===================== 配置项 =====================
MODEL_PATH = 'C:/Users/cyff3/Desktop/catkin_ws/src/yolo_detection/yolov8n.pt'  # 你的模型路径
INPUT_TYPE = 'camera'  # 可选：'image'（识别单张图）/'camera'（实时识别）
IMAGE_PATH = 'C:/Users/cyff3/Desktop/test.jpg'  # 选image时改这个路径
SAVE_RESULT = True  # 是否保存识别结果到文件（给ROS用）
RESULT_SAVE_PATH = 'C:/Users/cyff3/Desktop/catkin_ws/src/result.json'
# =============================================================

# 初始化模型
model = YOLO(MODEL_PATH)
# 存储识别结果的列表（ROS能直接读取的格式）
detection_results = []

def detect_image(image_path):
    """识别单张图片，返回结构化结果"""
    img = cv2.imread(image_path)
    results = model(img)
    parse_results(results, img)
    # 保存结果到文件（ROS项目可直接读取）
    if SAVE_RESULT:
        with open(RESULT_SAVE_PATH, 'w', encoding='utf-8') as f:
            json.dump(detection_results, f, ensure_ascii=False, indent=2)
        print(f"✅ 识别结果已保存到：{RESULT_SAVE_PATH}")
    # 显示结果
    cv2.imshow('识别结果', results[0].plot())
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def detect_camera():
    """实时识别摄像头，持续输出结果"""
    cap = cv2.VideoCapture(0)  # 0=电脑自带摄像头
    print("📹 摄像头已打开，按 'q' 退出...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        results = model(frame)
        # 实时解析结果（打印到终端，ROS可订阅）
        detection_results.clear()  # 清空上一帧结果
        parse_results(results, frame)
        # 显示实时画面
        cv2.imshow('实时物体识别', results[0].plot())
        # 按q退出
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()

def parse_results(results, frame):
    """解析识别结果，转成ROS兼容的结构化数据"""
    for r in results[0].boxes:
        # 提取核心信息（科研项目需要的）
        obj_info = {
            "物体类别": model.names[int(r.cls)],
            "置信度": round(float(r.conf), 2),  # 准确率
            "坐标": {
                "左上角x": int(r.xyxy[0][0]),
                "左上角y": int(r.xyxy[0][1]),
                "右下角x": int(r.xyxy[0][2]),
                "右下角y": int(r.xyxy[0][3])
            },
            "画面尺寸": {"宽": frame.shape[1], "高": frame.shape[0]}
        }
        detection_results.append(obj_info)
        # 打印到终端（方便你看效果）
        print(f"🔍 识别到：{obj_info['物体类别']} | 置信度：{obj_info['置信度']}")

# 主程序：选择识别方式
if __name__ == '__main__':
    if INPUT_TYPE == 'image':
        detect_image(IMAGE_PATH)
    elif INPUT_TYPE == 'camera':
        detect_camera()
    else:
        print("❌ 输入类型错误！请把INPUT_TYPE改成 'image' 或 'camera'")