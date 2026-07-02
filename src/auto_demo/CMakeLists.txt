cmake_minimum_required(VERSION 3.0.2)
project(auto_demo)

find_package(catkin REQUIRED COMPONENTS
  roscpp
  rospy
  std_msgs
  sensor_msgs
  geometry_msgs
  moveit_ros_planning_interface
  vision_msgs
)

catkin_package()

include_directories(
  ${catkin_INCLUDE_DIRS}
)

catkin_install_python(PROGRAMS 
  scripts/auto_grasp_control.py
  scripts/yolov8_detector.py
  scripts/nlp_intent_to_goal.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

