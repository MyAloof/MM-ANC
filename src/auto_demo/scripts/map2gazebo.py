#!/usr/bin/env python
# 将Mesh模型copy到指定gazebo仿真目录，并生成world文件entry，仅示例
import os, shutil
GAZEBO_MODELS_PATH = r'C:/path_to_gazebo_ws/models'  # 改为你实际路径
SRC_MESH_PATH = os.path.join(os.path.dirname(__file__), 'meshroom_out')
WORLD_FILE = os.path.join(os.path.dirname(__file__), 'auto_world.world')

def copy_models():
    for mesh in os.listdir(SRC_MESH_PATH):
        if mesh.endswith('.obj'):
            dst = os.path.join(GAZEBO_MODELS_PATH, mesh)
            shutil.copy(os.path.join(SRC_MESH_PATH, mesh), dst)

    print('已全部复制到Gazebo模型路径！')

def make_world():
    with open(WORLD_FILE, 'w') as wf:
        wf.write('<sdf version="1.6">\n  <world name="default">\n')
        for mesh in os.listdir(GAZEBO_MODELS_PATH):
            if mesh.endswith('.obj'):
                wf.write(f'    <include>\n      <uri>model://{mesh}</uri>\n    </include>\n')
        wf.write('  </world>\n</sdf>\n')
    print(f'仿真world已生成:{WORLD_FILE}')

if __name__ == '__main__':
    copy_models()
    make_world()
