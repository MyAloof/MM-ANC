#!/usr/bin/env python
# coding:utf-8
'''
自动批量化流程：
1. 视频分帧(使用ffmpeg)
2. 用meshroom命令行进行建模
3. 导入blender处理，自动化生成URDF/SDF
请根据实际安装路径补全meshroom/blender可执行文件路径。
'''
import os, sys, subprocess, shutil

FFMPEG_PATH = 'ffmpeg'  # 系统PATH包含即可
MESHROOM_BIN = r'C:/Program Files/Meshroom-2021.1.0/meshroom_batch.exe'  # 需自定义
BLENDER_BIN = r'C:/Program Files/Blender Foundation/Blender 3.0/blender.exe'  # 需自定义

WORK_ROOT = os.path.abspath(os.path.dirname(__file__))
IMG_DIR = os.path.join(WORK_ROOT, 'images')
POINTCLOUD_DIR = os.path.join(WORK_ROOT, 'meshroom_out')
BLENDER_SCRIPT = os.path.join(WORK_ROOT, 'blender_urdf_export.py')

# 1. 视频分帧
def extract_frames(video_path, out_dir, frame_ratio=2):
    if not os.path.exists(out_dir): os.makedirs(out_dir)
    cmd = [FFMPEG_PATH, '-i', video_path, '-vf', f'fps=1/{frame_ratio}', os.path.join(out_dir, 'frame_%04d.png')]
    print(' '.join(cmd)); subprocess.check_call(cmd)

# 2. Meshroom处理
def run_meshroom(images_dir, out_dir):
    cmd = [MESHROOM_BIN, '--input', images_dir, '--output', out_dir]
    print(' '.join(cmd)); subprocess.check_call(cmd)

# 3. Blender自动导出URDF（需自定义blender_python脚本实现batch导出）
def run_blender_export(obj_path, py_script):
    cmd = [BLENDER_BIN, '--background', '--python', py_script, '--', obj_path]
    print(' '.join(cmd)); subprocess.check_call(cmd)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--video', required=True)
    parser.add_argument('--auto_blender', action='store_true')
    args = parser.parse_args()

    print('[流程] 视频分帧处理…')
    extract_frames(args.video, IMG_DIR)

    print('[流程] meshroom建模…')
    run_meshroom(IMG_DIR, POINTCLOUD_DIR)
    obj_path = os.path.join(POINTCLOUD_DIR, 'texturedMesh.obj')

    if args.auto_blender:
        print('[流程] Blender自动导出URDF/SDF…')
        run_blender_export(obj_path, BLENDER_SCRIPT)
    print('全部完成！')
