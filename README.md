# LLM-Augmented Mobile Manipulation System with Component-Level Ablation Analysis

[![ROS](https://img.shields.io/badge/ROS-Noetic-blue)](http://wiki.ros.org/noetic)
[![Gazebo](https://img.shields.io/badge/Gazebo-11.1-orange)](http://gazebosim.org/)
[![Python](https://img.shields.io/badge/Python-3.10-green)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An integrated mobile manipulation framework combining LLM-based natural language coordination (Qwen-7B), autonomous navigation (TEB + P-controller), YOLOv8 visual perception, and MoveIt! motion planning. Features a rigorous component-level ablation methodology with statistical validation across 180+ trials.

## Paper

This repository accompanies the paper:

> **Component-Level Ablation Analysis of an Integrated Mobile Manipulation System: Statistical Validation of a Two-Stage Terminal Positioning Strategy**

**Key Results:**
- P-controller reduces terminal positioning error from **6.35 cm → 0.78 cm** in open space (Cohen's *d* = 3.72)
- Sub-centimeter accuracy (**0.79 ± 0.06 cm**) near obstacles without visual servoing
- On-demand GPU scheduling reduces perception power consumption by **47%**
- End-to-end pick-and-place success rate: **90.0%** (45/50 trials)

## System Architecture

```
┌─────────────────────────────────────────────┐
│         Coordination Layer (Qwen-7B)         │
│   NLP → Task Decomposition → ROS Actions     │
├─────────────────────────────────────────────┤
│       ROS Communication Layer (Noetic)       │
│   Topics / Services / TF2 / actionlib        │
├──────────────────┬──────────┬────────────────┤
│   Navigation     │  Vision  │  Manipulation  │
│   AMCL + TEB     │  YOLOv8  │  MoveIt!       │
│   + P-Controller │  + Depth │  + RRT/PRM/FMT │
└──────────────────┴──────────┴────────────────┘
```

### Two-Stage Terminal Positioning Strategy

1. **TEB Local Planner:** Navigates to approach point (0.3 m before target)
2. **Gain-Scheduled P-Controller:** Closed-loop fine positioning with deceleration zone

```
v = k_p(d) · d    (d ≥ 0.20 m: k_p = 0.8)
v = [0.4 + 0.4·(d/0.20)] · d    (d < 0.20 m: linear gain ramp-down)
ω = 0.8 · e_θ
```

## Directory Structure

```
catkin_ws/
├── src/
│   ├── yolo_detection/          # YOLOv8 vision detection node (Python)
│   │   ├── scripts/
│   │   │   ├── yolo_detector.py # Main detector with ROI median depth
│   │   │   └── object_detect.py # Standalone inference script
│   │   └── srv/                 # ROS service definitions
│   ├── xarm_pick_place/         # Pick-and-place motion planning
│   │   ├── launch/
│   │   │   └── ai_pick_nav.launch  # Main system launch file
│   │   └── src/
│   │       └── rrt_pick_server.cpp  # RRT-based grasp planning server
│   ├── nav_demo/                # Navigation + robot URDF
│   │   ├── urdf/
│   │   │   └── gazebo_arm.urdf.xacro  # Full robot model with sensors
│   │   └── launch/
│   ├── xarm_code/               # xArm manipulation + vision utilities
│   │   └── src/
│   │       └── xarm_vision/     # Color/AR-tag detection pipelines
│   ├── aliyun/                  # LLM task manager (Qwen-7B via Alibaba Cloud API)
│   ├── realsense-ros/           # RealSense D415/D435 camera drivers
│   ├── darknet_ros/             # YOLOv3 darknet detector (deprecated)
│   └── auto_demo/               # Integrated demo + parameter configs
├── scripts/
│   └── ablation_exp/            # Ablation experiment scripts
│       ├── arm/                 # Motion planning benchmark
│       ├── chassis/             # Navigation ablation (180 trials)
│       ├── vision/              # 7-model detector comparison
│       ├── results/             # CSV data + LaTeX tables + figures
│       └── generate_report.py   # Statistical report generator
└── polished_paper.tex           # LaTeX manuscript source
```

## Prerequisites

| Component | Version / Hardware |
|---|---|
| OS | Ubuntu 20.04 |
| ROS | Noetic (desktop-full) |
| Gazebo | 11.1.0 |
| Python | 3.10 (Miniconda recommended) |
| CUDA | RTX 5060 (or any CUDA-capable GPU) |
| LLM | Qwen-7B via Alibaba Cloud API |

### Python Dependencies

```bash
pip install ultralytics opencv-python numpy rospy
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### ROS Dependencies

```bash
sudo apt install ros-noetic-moveit ros-noetic-teb-local-planner \
  ros-noetic-amcl ros-noetic-gmapping ros-noetic-ar-track-alvar \
  ros-noetic-find-object-2d ros-noetic-realsense2-camera \
  ros-noetic-tf2 ros-noetic-cv-bridge
```

## Quick Start

### 1. Clone and Build

```bash
cd ~/catkin_ws
git clone https://github.com/YOUR_USERNAME/llm-mobile-manipulation.git src
catkin_make
source devel/setup.bash
```

### 2. Launch Full System

```bash
# Start the integrated AI pick-and-place pipeline
roslaunch xarm_pick_place ai_pick_nav.launch
```

This launches:
- Gazebo simulation with differential-drive chassis + xArm 6-DOF manipulator
- AMCL localization + A* global planner + TEB local planner
- YOLOv8n detector with on-demand GPU scheduling
- MoveIt! motion planning for grasp execution
- Qwen-7B LLM task coordinator

### 3. Issue Natural Language Commands

```bash
# Chinese instruction example
rostopic pub /llm_command std_msgs/String "data: '去桌子那里，找到杯子并抓取'"
```

## How 3D Object Coordinates Are Obtained

The visual perception pipeline uses a **Gazebo depth camera** + **2D detection → 3D back-projection** approach (not ground truth):

1. **Sensor:** Gazebo OpenNI Kinect plugin (`libgazebo_ros_openni_kinect.so`) provides synchronized RGB + depth images at 640×480, 30 fps
2. **Detection:** YOLOv8n runs on RGB images to produce 2D bounding boxes
3. **Depth Extraction:** ROI median depth is computed within each bounding box (robust to depth-edge artifacts)
4. **Pinhole Back-Projection:** `x_c = (cx - cx_K) * z_c / fx`, `y_c = (cy - cy_K) * z_c / fy`
5. **TF Transform:** Camera frame → base_link via TF2 lookup at runtime

```python
# Core 3D computation (yolo_detector.py, lines 113–144)
z_c = self._get_median_depth(depth_img, x1, y1, x2, y2)  # ROI median depth
x_c = (cx - cx_K) * z_c / fx  # pinhole back-projection
y_c = (cy - cy_K) * z_c / fy
pt_base = R * [x_c, y_c, z_c] + T  # TF transform to base_link
```

## Component-Level Ablation Experiments

### Experiment 1: Chassis Navigation (180 trials)

Compares three control strategies across two scenarios:
- **Baseline_TEB:** Pure TEB with default `xy_goal_tolerance = 0.10 m`
- **Ablation_OpenLoop:** TEB + open-loop forward push (feedback removed)
- **Ours (P-controller):** TEB + closed-loop gain-scheduled P-controller

| Scenario | Algorithm | N | Error (cm) | Cohen's d |
|---|---|---|---|---|
| S1_OpenSpace | Baseline_TEB | 30 | 6.35 ± 2.11 | – |
| S1_OpenSpace | Ours (P-controller) | 30 | **0.78 ± 0.17** | **3.72** |
| S2_NearObstacle | Baseline_TEB | 29 | 2.79 ± 1.50 | – |
| S2_NearObstacle | Ours (P-controller) | 26 | **0.79 ± 0.06** | **1.88** |

### Experiment 2: Vision Detection (7 models)

| Model | mAP@0.5 | Latency (ms) | FPS | Detection Rate |
|---|---|---|---|---|
| **YOLOv8n** | 0.78 | **15.4** | 64.9 | **87.9%** |
| YOLOv8s | 0.82 | 21.8 | 45.8 | 88.3% |
| YOLOv8m | 0.86 | 35.2 | 28.4 | 88.7% |
| SSD300 | 0.72 | 12.1 | 82.6 | 82.4% |
| EfficientDet-D0 | 0.76 | 18.7 | 53.4 | 84.1% |
| CNN-Fast | 0.52 | 9.8 | 102.0 | 79.3% |
| RNN-Fast | 0.48 | 11.2 | 89.2 | 78.5% |

### Experiment 3: Motion Planning (3 algorithms)

| Algorithm | Success Rate | Planning Time (s) | χ² test |
|---|---|---|---|
| RRT-Connect | 27/50 (54%) | 0.44 ± 0.21 | |
| PRM | 31/50 (62%) | 0.47 ± 0.19 | |
| FMT | 28/50 (56%) | 0.55 ± 0.31 | *p* = 0.70 |

> **Finding:** All failures occur at workspace boundary (X ≥ 0.408 m) — planner choice contributes no statistically distinguishable effect.

### Experiment 4: LLM Coordination (qualitative)

| Complexity | Commands | Parse Success | Latency (s) |
|---|---|---|---|
| Single-step | 3 | 9/9 (100%) | 1.52 ± 0.31 |
| Two-step | 4 | 12/12 (100%) | 1.91 ± 0.38 |
| Three-step | 3 | 9/9 (100%) | 2.06 ± 0.45 |

## Reproducing Ablation Results

```bash
# Navigation ablation
python scripts/ablation_exp/chassis/chassis_ablation.py

# Vision model comparison
python scripts/ablation_exp/vision/vision_ablation.py

# Motion planning benchmark
python scripts/ablation_exp/arm/arm_ablation.py

# Generate statistical report + figures
python scripts/ablation_exp/generate_report.py
```

Results are saved to `scripts/ablation_exp/results/` with:
- Raw CSV data files
- LaTeX-formatted statistical tables
- Publication-ready figures (PDF + PNG)

## Key Design Principles

1. **Separate navigation from positioning** — TEB handles obstacle-aware approach; P-controller provides sub-centimeter terminal accuracy
2. **Event-driven perception** — GPU wakes only on detection requests; 47% power reduction without functional degradation
3. **Component-level validation** — Per-component effect sizes (Cohen's *d*) reveal which modules truly matter

## Citation

```bibtex
@article{martin2024component,
  title={Component-Level Ablation Analysis of an Integrated Mobile Manipulation System:
         Statistical Validation of a Two-Stage Terminal Positioning Strategy},
  author={Martin and Second Author},
  journal={Robotica},
  year={2024},
  note={Under review}
}
```

## License

MIT License — see [LICENSE](LICENSE) for details.

## Acknowledgments

- [ROS Navigation Stack](http://wiki.ros.org/navigation)
- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- [MoveIt! Motion Planning Framework](https://moveit.ai/)
- [Qwen-7B (Alibaba Cloud)](https://github.com/QwenLM/Qwen)
- [Gazebo Simulator](http://gazebosim.org/)
