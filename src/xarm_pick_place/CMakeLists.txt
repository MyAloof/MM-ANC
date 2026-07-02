cmake_minimum_required(VERSION 2.8.3)
project(xarm_pick_place)
add_compile_options(-std=gnu++14)

find_package(catkin REQUIRED COMPONENTS
  moveit_ros_planning
  moveit_ros_planning_interface
  moveit_visual_tools
  shape_msgs
  moveit_msgs
  xarm_driver
  sensor_msgs
  geometry_msgs
  nav_msgs
  move_base_msgs
  actionlib
  actionlib_msgs
  tf
  tf2_ros
  pcl_ros
  pcl_conversions
  std_msgs
  roscpp
  cmake_modules
)

find_package(Boost REQUIRED system thread)
find_package(PCL REQUIRED COMPONENTS common io)

add_service_files(
  FILES
  AddObject.srv
  TargetPickPose.srv
  TargetPlacePose.srv
  RemoveObjects.srv
  ArmControl.srv
  PlanBenchmark.srv
)

generate_messages(
  DEPENDENCIES
  std_msgs
  actionlib_msgs
  geometry_msgs
  sensor_msgs
  shape_msgs
  moveit_msgs
)

catkin_package(
  INCLUDE_DIRS include
  CATKIN_DEPENDS geometry_msgs nav_msgs move_base_msgs actionlib actionlib_msgs sensor_msgs tf tf2_ros pcl_ros pcl_conversions xarm_driver moveit_msgs std_msgs roscpp
)

include_directories(include ${catkin_INCLUDE_DIRS} ${Boost_INCLUDE_DIRS})
include_directories(${PCL_INCLUDE_DIRS})
link_directories(${PCL_LIBRARY_DIRS})
add_definitions(${PCL_DEFINITIONS})

# pick_place_server
add_executable(server_pick_place src/pick_place_server.cpp)
add_dependencies(server_pick_place xarm_pick_place_gencpp ${${PROJECT_NAME}_EXPORTED_TARGETS} ${catkin_EXPORTED_TARGETS})
target_link_libraries(server_pick_place ${catkin_LIBRARIES} ${Boost_LIBRARIES})

# ====================================================================
# ★ 核心修复：完全注释掉 yolo_to_pick 的编译，因为它依赖废弃的 darknet_ros
# ====================================================================
# add_executable(yolo_to_pick src/yolo_to_pick.cpp)
# add_dependencies(yolo_to_pick xarm_pick_place_gencpp ${${PROJECT_NAME}_EXPORTED_TARGETS} ${catkin_EXPORTED_TARGETS})
# target_link_libraries(yolo_to_pick ${catkin_LIBRARIES} ${Boost_LIBRARIES} ${PCL_LIBRARIES})

# pick_place_client
add_executable(client_pick_place src/pick_place_client.cpp)
add_dependencies(client_pick_place xarm_pick_place_gencpp ${${PROJECT_NAME}_EXPORTED_TARGETS} ${catkin_EXPORTED_TARGETS})
target_link_libraries(client_pick_place ${catkin_LIBRARIES} ${Boost_LIBRARIES})

# rrt_pick_server (MoveIt RRT grasp planner)
add_executable(rrt_pick_server src/rrt_pick_server.cpp)
add_dependencies(rrt_pick_server ${${PROJECT_NAME}_EXPORTED_TARGETS} ${catkin_EXPORTED_TARGETS})
target_link_libraries(rrt_pick_server ${catkin_LIBRARIES} ${Boost_LIBRARIES})

# plan_benchmark_server (pure planning benchmark)
add_executable(plan_benchmark_server src/plan_benchmark_server.cpp)
add_dependencies(plan_benchmark_server xarm_pick_place_gencpp ${${PROJECT_NAME}_EXPORTED_TARGETS} ${catkin_EXPORTED_TARGETS})
target_link_libraries(plan_benchmark_server ${catkin_LIBRARIES} ${Boost_LIBRARIES})

install(TARGETS server_pick_place client_pick_place rrt_pick_server plan_benchmark_server
  RUNTIME DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

install(DIRECTORY include
        DESTINATION ${CATKIN_PACKAGE_INCLUDE_DESTINATION}
)

install(DIRECTORY launch
        DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)

install(DIRECTORY config
        DESTINATION ${CATKIN_PACKAGE_INCLUDE_DESTINATION}
)

install(DIRECTORY meshes
        DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)