import os,yaml
# 检查mesh/urdf/world有效性/是否存在
mesh_root = '../../xarm_description/meshes/objects/'
urdf_yaml = '../../xarm_description/urdf/vrep_objects_config.yaml'
yolo_labels = '../yolo_data/labels.txt'
scene_world = '../../xarm_gazebo/worlds/auto_vrep_scene.world'
errs=[]
# yaml-urdf-mesh一致性
conf = yaml.safe_load(open(urdf_yaml))
for obj in conf['objects']:
    meshfile = obj['mesh'].replace('package://xarm_description/','../../xarm_description/')
    if not os.path.exists(meshfile): errs.append(f'MESH文件不存在: {meshfile}')
# world中每个物体是否引用
with open(scene_world) as f:
    wtxt = f.read()
for obj in conf['objects']:
    if obj['name'] not in wtxt:
        errs.append(f'world文件中缺少物体: {obj["name"]}')
# yolo label同步
if os.path.exists(yolo_labels):
    yolo_cats = [x.strip() for x in open(yolo_labels).readlines()]
    for obj in conf['objects']:
        if obj['category'] not in yolo_cats:
            errs.append(f'YOLO类别未覆盖仿真物体: {obj["category"]}')
# 云API密钥
import os
if not os.environ.get('ALIYUN_API_URL') or not os.environ.get('ALIYUN_APP_CODE'):
    errs.append('未配置ALIYUN云API密钥，NLP模块将不可用！')
print('检查结果:\n'+('\n'.join(errs) if errs else '一切正常！'))
