#!/bin/bash
set -eo pipefail
cd /mnt/d/linux_program/catkin_ws
source /opt/ros/noetic/setup.bash
source devel/setup.bash
source /home/martin/miniconda3/etc/profile.d/conda.sh
conda activate pytorch
export ROS_MASTER_URI=http://localhost:11321 ROS_HOSTNAME=localhost GAZEBO_MASTER_URI=http://localhost:11355
export ROS_LOG_DIR=$PWD/revision_20261213/scratch/ros_logs
mkdir -p $ROS_LOG_DIR
exec roslaunch revision_20261213/scripts/navigation.launch >revision_20261213/scratch/nav.log 2>&1
