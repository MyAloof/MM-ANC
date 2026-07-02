#if 0
// =======================================================================
// ★ 警告：该节点已被彻底弃用！
// 已被 Python 版本的 YOLOv8 视觉模块 yolo_detector.py 完全替代。
// 加入 #if 0 是为了防止环境中缺失 darknet_ros_msgs 导致编译失败。
// =======================================================================

// node: yolo_to_pick
// Subscribe to darknet_ros bounding boxes and depth pointcloud, compute 3D position
// and call /arm/pickup service (xarm_pick_place/TargetPickPose)

#include <ros/ros.h>
#include <darknet_ros_msgs/BoundingBoxes.h>
#include <sensor_msgs/PointCloud2.h>
// ... (原有代码逻辑被安全冻结) ...
#endif

// 提供一个空的 main 函数以备万一被编译链接
int main(int argc, char** argv) {
    return 0;
}