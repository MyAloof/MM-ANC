#!/bin/bash
set -eo pipefail
source /opt/ros/noetic/setup.bash
source /mnt/d/linux_program/catkin_ws/devel/setup.bash
source /home/martin/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
export ROS_MASTER_URI=http://localhost:11321
export GAZEBO_MASTER_URI=http://localhost:11355
export ROS_HOSTNAME=localhost
export PYTHONUNBUFFERED=1
cd /mnt/d/linux_program/catkin_ws
exec python "$@"
