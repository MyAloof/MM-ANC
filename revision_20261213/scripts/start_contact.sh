#!/bin/bash
set -eo pipefail
source /opt/ros/noetic/setup.bash
source /mnt/d/linux_program/catkin_ws/devel/setup.bash
export ROS_MASTER_URI=http://localhost:11321
export ROS_HOSTNAME=localhost
cd /mnt/d/linux_program/catkin_ws
exec revision_20261213/scratch/contact_pick > revision_20261213/scratch/contact_pick.log 2>&1
