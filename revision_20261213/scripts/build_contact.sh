#!/bin/bash
set -eo pipefail
source /opt/ros/noetic/setup.bash
source /mnt/d/linux_program/catkin_ws/devel/setup.bash
cd /mnt/d/linux_program/catkin_ws
mkdir -p revision_20261213/scratch
g++ -std=c++14 -O2 revision_20261213/scripts/contact_pick.cpp -o revision_20261213/scratch/contact_pick -Idevel/include $(pkg-config --cflags --libs roscpp moveit_ros_planning_interface tf2_ros tf2_geometry_msgs)
