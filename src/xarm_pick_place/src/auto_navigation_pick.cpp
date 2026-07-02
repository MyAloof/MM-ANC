#include <ros/ros.h>
#include <geometry_msgs/PoseStamped.h>
#include <geometry_msgs/PoseArray.h>
#include <geometry_msgs/Twist.h>
#include <nav_msgs/Odometry.h>
#include <tf/transform_listener.h>
#include <tf/transform_broadcaster.h>
#include <tf/transform_datatypes.h>
#include <actionlib/client/simple_action_client.h>
#include <move_base_msgs/MoveBaseAction.h>
#include <xarm_pick_place/TargetPickPose.h>
#include <xarm_pick_place/TargetPlacePose.h>
#include <yaml-cpp/yaml.h>
#include <vector>
#include <string>
#include <cmath>
#include <algorithm>
#include <exception>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

class AutoNavigationPick {
private:
    ros::NodeHandle nh_;
    ros::NodeHandle private_nh_;
    
    // 订阅者和发布者
    ros::Subscriber workstation_poses_sub_;
    ros::Subscriber object_poses_sub_;
    ros::Subscriber odom_sub_;
    ros::Publisher cmd_vel_pub_;
    
    // 服务客户端
    ros::ServiceClient pick_client_;
    ros::ServiceClient place_client_;
    
    // TF相关
    tf::TransformListener tf_listener_;
    tf::TransformBroadcaster tf_broadcaster_;
    
    // 配置参数
    YAML::Node config_;
    std::string base_frame_;
    std::string map_frame_;
    
    // 状态变量
    std::vector<geometry_msgs::Pose> workstation_poses_;
    std::vector<geometry_msgs::Pose> object_poses_;
    std::vector<std::string> object_names_;
    geometry_msgs::Pose current_pose_;
    bool has_workstation_data_;
    bool has_object_data_;
    bool is_navigating_;
    bool is_picking_;
    
    // 导航参数
    double goal_tolerance_;
    double max_linear_velocity_;
    double max_angular_velocity_;
    
public:
    AutoNavigationPick() : private_nh_("~"), 
                          has_workstation_data_(false),
                          has_object_data_(false),
                          is_navigating_(false),
                          is_picking_(false) {
        
        // 加载配置
        loadConfig();
        
        // 初始化订阅者和发布者
        workstation_poses_sub_ = nh_.subscribe("/workstation_poses", 1, 
                                              &AutoNavigationPick::workstationCallback, this);
        object_poses_sub_ = nh_.subscribe("/object_poses", 1, 
                                         &AutoNavigationPick::objectCallback, this);
        odom_sub_ = nh_.subscribe("/odom", 1, 
                                 &AutoNavigationPick::odomCallback, this);
        cmd_vel_pub_ = nh_.advertise<geometry_msgs::Twist>("/cmd_vel", 1);
        
        // 初始化服务客户端
        pick_client_ = nh_.serviceClient<xarm_pick_place::TargetPickPose>("/arm/pickup");
        place_client_ = nh_.serviceClient<xarm_pick_place::TargetPlacePose>("/arm/place");
        
        ROS_INFO("Auto navigation and pick node initialized");
    }
    
    void loadConfig() {
        std::string config_file;
        private_nh_.param<std::string>("config_file", config_file, 
                                      "$(find xarm_pick_place)/config/workstation_config.yaml");
        
        try {
            config_ = YAML::LoadFile(config_file);
            base_frame_ = config_["base_link"].as<std::string>();
            map_frame_ = "map";
            
            // 导航参数
            auto nav_config = config_["mobile_base"]["navigation"];
            goal_tolerance_ = nav_config["goal_tolerance"].as<double>();
            max_linear_velocity_ = config_["mobile_base"]["max_linear_velocity"].as<double>();
            max_angular_velocity_ = config_["mobile_base"]["max_angular_velocity"].as<double>();
            
            ROS_INFO("Configuration loaded successfully");
        } catch (const std::exception& e) {
            ROS_ERROR("Failed to load configuration: %s", e.what());
        }
    }
    
    void workstationCallback(const geometry_msgs::PoseArray::ConstPtr& msg) {
        workstation_poses_ = msg->poses;
        has_workstation_data_ = true;
        ROS_INFO("Received %zu workstation poses", workstation_poses_.size());
    }
    
    void objectCallback(const geometry_msgs::PoseArray::ConstPtr& msg) {
        object_poses_ = msg->poses;
        has_object_data_ = true;
        ROS_INFO("Received %zu object poses", object_poses_.size());
    }
    
    void odomCallback(const nav_msgs::Odometry::ConstPtr& msg) {
        current_pose_ = msg->pose.pose;
    }
    
    bool navigateToWorkstation(const geometry_msgs::Pose& target_pose) {
        ROS_INFO("Navigating to workstation at (%.2f, %.2f, %.2f)", 
                 target_pose.position.x, target_pose.position.y, target_pose.position.z);
        
        is_navigating_ = true;
        
        // 计算目标位置（工作台前方）
        geometry_msgs::Pose navigation_target = target_pose;
        navigation_target.position.x -= 0.5;  // 在工作台前方0.5米
        
        ros::Rate rate(10);
        while (ros::ok() && is_navigating_) {
            // 计算当前位置到目标的距离和角度
            double dx = navigation_target.position.x - current_pose_.position.x;
            double dy = navigation_target.position.y - current_pose_.position.y;
            double distance = sqrt(dx*dx + dy*dy);
            double angle = atan2(dy, dx);
            
            // 获取当前朝向
            double current_yaw = tf::getYaw(current_pose_.orientation);
            double angle_diff = angle - current_yaw;
            
            // 标准化角度差
            while (angle_diff > M_PI) angle_diff -= 2*M_PI;
            while (angle_diff < -M_PI) angle_diff += 2*M_PI;
            
            // 检查是否到达目标
            if (distance < goal_tolerance_) {
                ROS_INFO("Reached workstation");
                is_navigating_ = false;
                return true;
            }
            
            // 发布速度命令
            geometry_msgs::Twist cmd_vel;
            
            // 角度控制
            if (fabs(angle_diff) > 0.1) {
                cmd_vel.angular.z = std::copysign(max_angular_velocity_, angle_diff);
                cmd_vel.linear.x = 0.0;
            } else {
                // 直线运动
                cmd_vel.linear.x = std::min(max_linear_velocity_, distance * 0.5);
                cmd_vel.angular.z = angle_diff * 0.5;  // 小的角度修正
            }
            
            cmd_vel_pub_.publish(cmd_vel);
            
            ros::spinOnce();
            rate.sleep();
        }
        
        return false;
    }
    
    bool pickObject(const geometry_msgs::Pose& object_pose, const std::string& object_name) {
        ROS_INFO("Picking object %s at (%.2f, %.2f, %.2f)", 
                 object_name.c_str(), object_pose.position.x, object_pose.position.y, object_pose.position.z);
        
        is_picking_ = true;
        
        // 调用抓取服务
        xarm_pick_place::TargetPickPose pick_srv;
        pick_srv.request.x = object_pose.position.x;
        pick_srv.request.y = object_pose.position.y;
        pick_srv.request.z = object_pose.position.z;
        
        if (pick_client_.call(pick_srv)) {
            if (pick_srv.response.success) {
                ROS_INFO("Successfully picked object %s", object_name.c_str());
                is_picking_ = false;
                return true;
            } else {
                ROS_ERROR("Failed to pick object %s", object_name.c_str());
            }
        } else {
            ROS_ERROR("Failed to call pick service");
        }
        
        is_picking_ = false;
        return false;
    }
    
    bool placeObject(const geometry_msgs::Pose& place_pose) {
        ROS_INFO("Placing object at (%.2f, %.2f, %.2f)", 
                 place_pose.position.x, place_pose.position.y, place_pose.position.z);
        
        // 调用放置服务
        xarm_pick_place::TargetPlacePose place_srv;
        place_srv.request.x = place_pose.position.x;
        place_srv.request.y = place_pose.position.y;
        place_srv.request.z = place_pose.position.z;
        
        if (place_client_.call(place_srv)) {
            if (place_srv.response.success) {
                ROS_INFO("Successfully placed object");
                return true;
            } else {
                ROS_ERROR("Failed to place object");
            }
        } else {
            ROS_ERROR("Failed to call place service");
        }
        
        return false;
    }
    
    void executePickAndPlaceTask() {
        if (!has_workstation_data_ || !has_object_data_) {
            ROS_WARN("Waiting for workstation and object data...");
            return;
        }
        
        // 选择第一个工作台和第一个物体
        if (workstation_poses_.empty() || object_poses_.empty()) {
            ROS_WARN("No workstations or objects available");
            return;
        }
        
        geometry_msgs::Pose target_workstation = workstation_poses_[0];
        geometry_msgs::Pose target_object = object_poses_[0];
        
        // 1. 导航到工作台
        if (navigateToWorkstation(target_workstation)) {
            ROS_INFO("Navigation completed successfully");
            
            // 2. 执行抓取
            if (pickObject(target_object, "target_object")) {
                ROS_INFO("Pick completed successfully");
                
                // 3. 导航到放置位置
                geometry_msgs::Pose place_pose;
                place_pose.position.x = 0.2;
                place_pose.position.y = -0.4;
                place_pose.position.z = 0.0;
                place_pose.orientation.w = 1.0;
                
                if (navigateToWorkstation(place_pose)) {
                    // 4. 执行放置
                    if (placeObject(place_pose)) {
                        ROS_INFO("Place completed successfully");
                        ROS_INFO("Complete pick and place task finished!");
                    }
                }
            }
        }
    }
    
    void run() {
        ros::Rate rate(1);  // 1Hz
        
        while (ros::ok()) {
            ros::spinOnce();
            
            // 执行自动抓取任务
            if (!is_navigating_ && !is_picking_) {
                executePickAndPlaceTask();
            }
            
            rate.sleep();
        }
    }
};

int main(int argc, char** argv) {
    ros::init(argc, argv, "auto_navigation_pick");
    
    AutoNavigationPick auto_nav;
    auto_nav.run();
    
    return 0;
} 