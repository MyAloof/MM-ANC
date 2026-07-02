import yaml
import os
GZ_OBJ_CONFIG = os.path.join(os.path.dirname(__file__), '../../xarm_description/urdf/vrep_objects_config.yaml')
YOLO_LABELS = os.path.join(os.path.dirname(__file__), '../yolo_data/labels.txt')  # 假设存放labels

def load_labels(fname):
    with open(fname) as f:
        return [l.strip() for l in f.readlines()]

def main():
    with open(GZ_OBJ_CONFIG) as f:
        obj_yaml = yaml.safe_load(f)
    obj_cats = set(x['category'] for x in obj_yaml['objects'])
    yolo_cats = set(load_labels(YOLO_LABELS))
    miss_sim = obj_cats - yolo_cats
    miss_yolo = yolo_cats - obj_cats
    print(f"仿真物体未在YOLO训练集出现：{miss_sim if miss_sim else '无'}")
    print(f"YOLO训练集有但仿真未用对象：{miss_yolo if miss_yolo else '无'}")
if __name__ == "__main__":
    main()
