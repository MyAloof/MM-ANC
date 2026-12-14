#!/bin/bash
set -eo pipefail
cd /mnt/d/linux_program/catkin_ws
source /opt/ros/noetic/setup.bash
source devel/setup.bash
source /home/martin/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
export ROS_MASTER_URI=http://localhost:11321
export GAZEBO_MASTER_URI=http://localhost:11355
export ROS_HOSTNAME=localhost
export GAZEBO_MODEL_DATABASE_URI=''
export LIBGL_ALWAYS_SOFTWARE=1
export PYTHONUNBUFFERED=1
export ROS_LOG_DIR=/mnt/d/linux_program/catkin_ws/revision_20261213/scratch/ros_logs
mkdir -p "$ROS_LOG_DIR"
roslaunch -p 11321 revision_20261213/scripts/simulation.launch > revision_20261213/scratch/simulation.log 2>&1
