import requests
import base64
import os

# 你可以在此处配置阿里云API接口，也可以用环境变量覆盖
ALIYUN_API_URL = os.environ.get('ALIYUN_API_URL', 'https://realiyun.market.alicloudapi.com/keypoint') # 示例接口
ALIYUN_APP_CODE = os.environ.get('ALIYUN_APP_CODE', 'your_real_code')
# 如果有不同模型也可分别配置

HEADERS = {
    'Authorization': f'APPCODE {ALIYUN_APP_CODE}'
}

def call_aliyun_human_pose(image_path):
    """上传图片至阿里云人体关键点识别API，返回关键关节点坐标列表
    (你可根据官方API文档调整body和返回字段)
    """
    if not ALIYUN_API_URL or 'your_real_code' in ALIYUN_APP_CODE:
        raise RuntimeError('请用 export ALIYUN_API_URL/ALIYUN_APP_CODE 或直接填写密钥，确保接口和KEY有效!')
    with open(image_path, 'rb') as f:
        img_b64 = base64.b64encode(f.read()).decode()
    body = {'image': img_b64 }
    try:
        resp = requests.post(ALIYUN_API_URL, headers=HEADERS, json=body, timeout=6)
        resp.raise_for_status()
        res = resp.json()
        # 示例解析方式; 你需根据实际返回结果结构解析
        if 'data' in res:
            # 列表，含各关节坐标（具体字段以实际API文档为准）
            keypoints = res['data'].get('pose', [])
        else:
            keypoints = res.get('human_list', [{}])[0].get('keypoints', [])
        return keypoints
    except Exception as e:
        print(f'[阿里云API调用失败]: {e}')
        return []

# 示例语义意图转目标算法 placeholder

def call_aliyun_nlp_intent(text):
    """调用阿里云NLP意图识别API，将自然语句转为目标类别/坐标/区域
    (你需根据实际API填写body和解析返回)
    """
    NLP_API_URL = os.environ.get('ALIYUN_NLP_API_URL', 'https://nlp.aliyun.com/api/demo/semantic')
    body = {'text': text}
    try:
        resp = requests.post(NLP_API_URL, headers=HEADERS, json=body, timeout=6)
        resp.raise_for_status()
        res = resp.json()
        # 解析方式仅示例
        if 'result' in res:
            # 返回解析意图和slots
            return res['result'].get('slots', {})
        return {}
    except Exception as e:
        print(f'[阿里云NLP API调用失败]: {e}')
        return {}
