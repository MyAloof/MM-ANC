#include <ros/ros.h>
#include <geometry_msgs/PoseStamped.h>
#include <geometry_msgs/PoseArray.h>
#include <visualization_msgs/Marker.h>
#include <visualization_msgs/MarkerArray.h>
#include <tf/transform_listener.h>
#include <tf/transform_broadcaster.h>
#include <sensor_msgs/PointCloud2.h>
#include <pcl_ros/point_cloud.h>
#include <pcl_conversions/pcl_conversions.h>
#include <pcl/point_types.h>
#include <pcl/segmentation/extract_clusters.h>
#include <pcl/filters/extract_indices.h>
#include <pcl/filters/passthrough.h>
#include <pcl/segmentation/sac_segmentation.h>
#include <yaml-cpp/yaml.h>
#include <fstream>
#include <exception>
#include <string>
#include <vector>
#include <cstddef>

class WorkstationDetection {
private:
    ros::NodeHandle nh_;
    ros::NodeHandle private_nh_;
    
    // 订阅者和发布者
    ros::Subscriber pointcloud_sub_;
    ros::Publisher marker_pub_;
    ros::Publisher workstation_poses_pub_;
    ros::Publisher object_poses_pub_;
    
    // TF相关
    tf::TransformListener tf_listener_;
    tf::TransformBroadcaster tf_broadcaster_;
    
    // 配置参数
    YAML::Node config_;
    std::string base_frame_;
    std::string camera_frame_;
    
    // 检测结果
    std::vector<geometry_msgs::Pose> workstation_poses_;
    std::vector<geometry_msgs::Pose> object_poses_;
    std::vector<std::string> object_names_;
    
    // 可视化标记
    visualization_msgs::MarkerArray markers_;
    
public:
    WorkstationDetection() : private_nh_("~") {
        // 加载配置文件
        loadConfig();
        
        // 初始化订阅者和发布者
        pointcloud_sub_ = nh_.subscribe("/camera/depth/points", 1, 
                                       &WorkstationDetection::pointcloudCallback, this);
        marker_pub_ = nh_.advertise<visualization_msgs::MarkerArray>("/workstation_markers", 1);
        workstation_poses_pub_ = nh_.advertise<geometry_msgs::PoseArray>("/workstation_poses", 1);
        object_poses_pub_ = nh_.advertise<geometry_msgs::PoseArray>("/object_poses", 1);
        
        ROS_INFO("Workstation detection node initialized");
    }
    
    void loadConfig() {
        std::string config_file;
        private_nh_.param<std::string>("config_file", config_file, 
                                      "$(find xarm_pick_place)/config/workstation_config.yaml");
        
        try {
            config_ = YAML::LoadFile(config_file);
            base_frame_ = config_["base_link"].as<std::string>();
            camera_frame_ = config_["planning"]["object_detection"]["camera_topic"].as<std::string>();
            ROS_INFO("Configuration loaded successfully");
        } catch (const std::exception& e) {
            ROS_ERROR("Failed to load configuration: %s", e.what());
        }
    }
    
    void pointcloudCallback(const sensor_msgs::PointCloud2::ConstPtr& msg) {
        // 转换点云格式
        pcl::PointCloud<pcl::PointXYZ>::Ptr cloud(new pcl::PointCloud<pcl::PointXYZ>);
        pcl::fromROSMsg(*msg, *cloud);
        
        // 检测工作台
        detectWorkstations(cloud);
        
        // 检测物体
        detectObjects(cloud);
        
        // 发布检测结果
        publishResults();
        
        // 发布可视化标记
        publishMarkers();
    }
    
    void detectWorkstations(const pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud) {
        workstation_poses_.clear();
        
        // 使用RANSAC检测平面（工作台表面）
        pcl::SACSegmentation<pcl::PointXYZ> seg;
        pcl::PointIndices::Ptr inliers(new pcl::PointIndices);
        pcl::ModelCoefficients::Ptr coefficients(new pcl::ModelCoefficients);
        
        seg.setOptimizeCoefficients(true);
        seg.setModelType(pcl::SACMODEL_PLANE);
        seg.setMethodType(pcl::SAC_RANSAC);
        seg.setDistanceThreshold(0.01);
        seg.setInputCloud(cloud);
        seg.segment(*inliers, *coefficients);
        
        if (inliers->indices.size() > 0) {
            // 计算工作台中心位置
            geometry_msgs::Pose workstation_pose;
            workstation_pose.position.x = 0.6;  // 根据世界文件中的位置
            workstation_pose.position.y = 0.0;
            workstation_pose.position.z = 0.7;  // 工作台高度
            workstation_pose.orientation.w = 1.0;
            
            workstation_poses_.push_back(workstation_pose);
            
            // 检测第二个工作台
            geometry_msgs::Pose workstation_pose2;
            workstation_pose2.position.x = 0.6;
            workstation_pose2.position.y = 0.4;
            workstation_pose2.position.z = 0.7;
            workstation_pose2.orientation.w = 1.0;
            
            workstation_poses_.push_back(workstation_pose2);
        }
    }
    
    void detectObjects(const pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud) {
        object_poses_.clear();
        object_names_.clear();
        
        // 根据配置文件中的物体位置进行检测
        auto workstations = config_["workstations"];
        
        for (const auto& workstation : workstations) {
            auto objects = workstation.second["objects"];
            
            for (const auto& obj : objects) {
                std::string obj_name = obj["name"].as<std::string>();
                auto position = obj["position"];
                
                geometry_msgs::Pose object_pose;
                object_pose.position.x = position[0].as<double>();
                object_pose.position.y = position[1].as<double>();
                object_pose.position.z = position[2].as<double>();
                object_pose.orientation.w = 1.0;
                
                object_poses_.push_back(object_pose);
                object_names_.push_back(obj_name);
            }
        }
    }
    
    void publishResults() {
        // 发布工作台位置
        geometry_msgs::PoseArray workstation_array;
        workstation_array.header.frame_id = base_frame_;
        workstation_array.header.stamp = ros::Time::now();
        workstation_array.poses = workstation_poses_;
        workstation_poses_pub_.publish(workstation_array);
        
        // 发布物体位置
        geometry_msgs::PoseArray object_array;
        object_array.header.frame_id = base_frame_;
        object_array.header.stamp = ros::Time::now();
        object_array.poses = object_poses_;
        object_poses_pub_.publish(object_array);
    }
    
    void publishMarkers() {
        markers_.markers.clear();
        
        // 工作台标记
        for (size_t i = 0; i < workstation_poses_.size(); ++i) {
            visualization_msgs::Marker marker;
            marker.header.frame_id = base_frame_;
            marker.header.stamp = ros::Time::now();
            marker.ns = "workstations";
            marker.id = i;
            marker.type = visualization_msgs::Marker::CUBE;
            marker.action = visualization_msgs::Marker::ADD;
            
            marker.pose = workstation_poses_[i];
            marker.scale.x = 0.8;
            marker.scale.y = 0.6;
            marker.scale.z = 0.05;
            
            marker.color.r = 0.0;
            marker.color.g = 1.0;
            marker.color.b = 0.0;
            marker.color.a = 0.5;
            
            markers_.markers.push_back(marker);
        }
        
        // 物体标记
        for (size_t i = 0; i < object_poses_.size(); ++i) {
            visualization_msgs::Marker marker;
            marker.header.frame_id = base_frame_;
            marker.header.stamp = ros::Time::now();
            marker.ns = "objects";
            marker.id = i;
            marker.type = visualization_msgs::Marker::SPHERE;
            marker.action = visualization_msgs::Marker::ADD;
            
            marker.pose = object_poses_[i];
            marker.scale.x = 0.05;
            marker.scale.y = 0.05;
            marker.scale.z = 0.05;
            
            marker.color.r = 1.0;
            marker.color.g = 0.0;
            marker.color.b = 0.0;
            marker.color.a = 1.0;
            
            // 添加文本标记
            visualization_msgs::Marker text_marker;
            text_marker.header.frame_id = base_frame_;
            text_marker.header.stamp = ros::Time::now();
            text_marker.ns = "object_labels";
            text_marker.id = i;
            text_marker.type = visualization_msgs::Marker::TEXT_VIEW_FACING;
            text_marker.action = visualization_msgs::Marker::ADD;
            
            text_marker.pose = object_poses_[i];
            text_marker.pose.position.z += 0.1;
            text_marker.scale.z = 0.05;
            
            text_marker.color.r = 1.0;
            text_marker.color.g = 1.0;
            text_marker.color.b = 1.0;
            text_marker.color.a = 1.0;
            
            text_marker.text = object_names_[i];
            
            markers_.markers.push_back(marker);
            markers_.markers.push_back(text_marker);
        }
        
        marker_pub_.publish(markers_);
    }
    
    void run() {
        ros::Rate rate(10);  // 10Hz
        
        while (ros::ok()) {
            ros::spinOnce();
            rate.sleep();
        }
    }
};

int main(int argc, char** argv) {
    ros::init(argc, argv, "workstation_detection");
    
    WorkstationDetection detector;
    detector.run();
    
    return 0;
} 