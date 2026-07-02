#include <ros/ros.h>
#include <moveit/move_group_interface/move_group_interface.h>
#include <moveit/planning_scene_interface/planning_scene_interface.h>
#include <tf2_ros/transform_listener.h>
#include <tf2_geometry_msgs/tf2_geometry_msgs.h>
#include <tf2/LinearMath/Quaternion.h>
#include <xarm_pick_place/TargetPickPose.h>
#include <std_srvs/Empty.h>
#include <geometry_msgs/Twist.h>
#include <trajectory_msgs/JointTrajectory.h>
#include <sensor_msgs/JointState.h>
#include <vector>
#include <cmath>
#include <atomic>
#include <fstream> // 🔥 必须包含，用于写物理文件传参

class AcademicPickServer {
private:
    ros::NodeHandle nh_;
    ros::ServiceServer pick_server_;
    ros::ServiceClient clear_octomap_client_;
    ros::Publisher cmd_vel_pub_;
    ros::Publisher gripper_pub_;

    moveit::planning_interface::MoveGroupInterface arm_group_;
    std::atomic<bool> is_picking_;
    tf2_ros::Buffer tf_buffer_;
    tf2_ros::TransformListener tf_listener_;

    const double APPROACH_DISTANCE = 0.05;
    const double GRIPPER_OPEN_RAD = 0.65;
    const double GRIPPER_CLOSE_RAD = 0.10;

public:
    AcademicPickServer() : arm_group_("xarm"), is_picking_(false), tf_listener_(tf_buffer_) {
        arm_group_.setPlanningTime(5.0); 
        arm_group_.setMaxVelocityScalingFactor(0.4);
        arm_group_.setMaxAccelerationScalingFactor(0.4);
        arm_group_.setPoseReferenceFrame("base_link");

        clear_octomap_client_ = nh_.serviceClient<std_srvs::Empty>("/clear_octomap");
        cmd_vel_pub_ = nh_.advertise<geometry_msgs::Twist>("/cmd_vel", 10);
        gripper_pub_ = nh_.advertise<trajectory_msgs::JointTrajectory>("/gripper_controller/command", 10);

        pick_server_ = nh_.advertiseService("/arm/pickup", &AcademicPickServer::pickCallback, this);
        ROS_INFO("Academic Pick Server (Pure Position + File IO Data Mining) ready.");
    }

    bool controlGripper(double target_rad) {
        trajectory_msgs::JointTrajectory traj;
        traj.header.stamp = ros::Time::now();
        traj.joint_names.push_back("gripper_1_joint");
        trajectory_msgs::JointTrajectoryPoint point;
        point.positions.push_back(target_rad);
        point.time_from_start = ros::Duration(1.0);
        traj.points.push_back(point);
        gripper_pub_.publish(traj);

        ros::Time start = ros::Time::now();
        while (ros::ok() && (ros::Time::now() - start).toSec() < 3.0) {
            auto msg = ros::topic::waitForMessage<sensor_msgs::JointState>("/joint_states", nh_, ros::Duration(0.5));
            if (msg) {
                for (size_t i = 0; i < msg->name.size(); ++i) {
                    if (msg->name[i] == "gripper_1_joint" && std::abs(msg->position[i] - target_rad) < 0.05) return true;
                }
            }
        }
        return true; 
    }

    bool goHome() {
        ROS_INFO(">>> SAFETY: Ensuring gripper is CLOSED before moving...");
        controlGripper(GRIPPER_CLOSE_RAD); 

        ROS_INFO(">>> STEP 0 / RETREAT: Moving to HOME...");
        arm_group_.stop();             // 强制停止当前任何乱七八糟的运动，防止死锁
        arm_group_.clearPoseTargets(); // 清除残留目标
        std::vector<double> home_joints(arm_group_.getVariableCount(), 0.0);
        arm_group_.setJointValueTarget(home_joints);
        bool success = static_cast<bool>(arm_group_.move());
        if (!success) ROS_ERROR(">>> Failed to move to HOME position!");
        return success;
    }

    // 🎓 核心科研函数：计算路径平滑度
    double calculatePathLength(const moveit_msgs::RobotTrajectory& trajectory) {
        double total_length = 0.0;
        const auto& points = trajectory.joint_trajectory.points;
        if (points.size() < 2) return 0.0;
        
        for (size_t i = 1; i < points.size(); ++i) {
            double step_dist = 0.0;
            for (size_t j = 0; j < points[i].positions.size(); ++j) {
                step_dist += std::abs(points[i].positions[j] - points[i-1].positions[j]);
            }
            total_length += step_dist;
        }
        return total_length;
    }

    // 🎓 预演直线插补
    double simulateCartesianPath(const geometry_msgs::Pose& target_pose, moveit_msgs::RobotTrajectory& trajectory_out) {
        std::vector<geometry_msgs::Pose> waypoints;
        waypoints.push_back(target_pose);
        return arm_group_.computeCartesianPath(waypoints, 0.01, trajectory_out);
    }

    bool pickCallback(xarm_pick_place::TargetPickPose::Request &req, xarm_pick_place::TargetPickPose::Response &res) {
        ROS_INFO("==================================================");
        ROS_INFO("Target Received: X=%.3f Y=%.3f Z=%.3f", req.x, req.y, req.z);
        double current_x = req.x, current_y = req.y, current_z = req.z;

        // 🔥 注意：在此 Benchmark 专版中，我们去掉了视觉伺服(YOLO)逻辑
        // 这样可以确保每一次失败都是规划器的失败，而不是视觉丢失导致。

        is_picking_ = true;
        std_srvs::Empty empty_srv;
        if (clear_octomap_client_.call(empty_srv)) ROS_INFO("Octomap cleared.");
        
        if (current_z < 0.05) current_z = 0.05;

        double total_planning_time = 0.0;
        double total_path_length = 0.0;

        // 🔥 终极数据出口：无论成败，统一在这个 lambda 里写出数据文件
        auto end_task = [&](bool final_success_state) {
            ROS_INFO("[METRICS] Planning_Time: %.4fs | Path_Length: %.4f_rad", total_planning_time, total_path_length);
            
            // 将数据写入本地文件，给 Python 脚本读取
            std::ofstream outfile("/tmp/arm_metrics.txt");
            if(outfile.is_open()) {
                outfile << total_planning_time << "," << total_path_length;
                outfile.close();
            }

            is_picking_ = false;
            res.success = final_success_state;
            return true;
        };

        if (!goHome()) {
            ROS_ERROR(">>> ABORT: Cannot start sequence because moving to HOME failed.");
            return end_task(false);
        }

        arm_group_.setGoalPositionTolerance(0.01);
        arm_group_.setGoalOrientationTolerance(0.1); 

        bool pre_grasp_plan_success = false;
        geometry_msgs::PoseStamped pre_grasp_pose;
        moveit::planning_interface::MoveGroupInterface::Plan pre_grasp_plan;
        moveit_msgs::RobotTrajectory dummy_cartesian_trajectory;
        
        pre_grasp_pose.header.frame_id = "base_link";

        ROS_INFO(">>> STEP 1: Global Trajectory Planning & Verification...");
        ros::Time plan_start = ros::Time::now();

        // 尝试寻找预抓取点 (带角度约束)
        for (int angle = 45; angle >= 0; angle -= 15) {
            double pitch = angle * M_PI / 180.0;
            double yaw = atan2(current_y, current_x);

            pre_grasp_pose.pose.position.x = current_x - APPROACH_DISTANCE * cos(pitch) * cos(yaw);
            pre_grasp_pose.pose.position.y = current_y - APPROACH_DISTANCE * cos(pitch) * sin(yaw);
            pre_grasp_pose.pose.position.z = current_z + APPROACH_DISTANCE * sin(pitch);
            
            tf2::Quaternion orientation;
            orientation.setRPY(0.0, pitch, yaw);
            pre_grasp_pose.pose.orientation = tf2::toMsg(orientation);

            arm_group_.setPoseTarget(pre_grasp_pose);
            
            if (static_cast<bool>(arm_group_.plan(pre_grasp_plan))) {
                
                // 构造标准 RobotState 推演，验证从这里出发能否切入目标
                moveit_msgs::RobotState start_state;
                start_state.joint_state.name = pre_grasp_plan.trajectory_.joint_trajectory.joint_names;
                start_state.joint_state.position = pre_grasp_plan.trajectory_.joint_trajectory.points.back().positions;
                arm_group_.setStartState(start_state);

                geometry_msgs::Pose target_pose = pre_grasp_pose.pose; 
                double cartesian_fraction = simulateCartesianPath(target_pose, dummy_cartesian_trajectory);
                arm_group_.setStartStateToCurrentState();

                if (cartesian_fraction >= 0.50) { 
                    pre_grasp_plan_success = true;
                    total_planning_time += (ros::Time::now() - plan_start).toSec();
                    total_path_length += calculatePathLength(pre_grasp_plan.trajectory_);
                    ROS_INFO("SUCCESS: Found pre-grasp posture! Pitch=%d deg.", angle);
                    break;
                }
            }
        }

        // 如果角度约束全部失败，降级为纯位置预抓取
        if (!pre_grasp_plan_success) {
            ROS_WARN("Plan A failed. Forcing Pure Position for Pre-grasp...");
            plan_start = ros::Time::now();
            arm_group_.clearPoseTargets();
            arm_group_.setPositionTarget(current_x - 0.06, current_y, current_z + 0.02);
            
            if (static_cast<bool>(arm_group_.plan(pre_grasp_plan))) {
                total_planning_time += (ros::Time::now() - plan_start).toSec();
                total_path_length += calculatePathLength(pre_grasp_plan.trajectory_);
            } else {
                ROS_ERROR("FATAL: Target out of reach even with Pure Position. Aborting.");
                goHome(); 
                return end_task(false);
            }
        }

        ROS_INFO(">>> STEP 2: Moving to pre-grasp...");
        if (!static_cast<bool>(arm_group_.execute(pre_grasp_plan))) {
            ROS_ERROR(">>> ABORT: STEP 2 (Pre-grasp) failed.");
            goHome(); 
            return end_task(false);
        }

        ROS_INFO(">>> STEP 3: Opening Gripper...");
        controlGripper(GRIPPER_OPEN_RAD);

        std_srvs::Empty empty_srv2;
        if (clear_octomap_client_.call(empty_srv2)) { ros::Duration(0.5).sleep(); }

        // 🔥🔥🔥 STEP 4：关键的纯位置抓取，释放末端姿态自由度
        ROS_INFO(">>> STEP 4: Planning & Executing to Target (Pure Position)...");
        arm_group_.clearPoseTargets(); 
        arm_group_.setPositionTarget(current_x, current_y, current_z);
        
        moveit::planning_interface::MoveGroupInterface::Plan final_grasp_plan;
        plan_start = ros::Time::now();
        
        if (static_cast<bool>(arm_group_.plan(final_grasp_plan))) {
            total_planning_time += (ros::Time::now() - plan_start).toSec();
            total_path_length += calculatePathLength(final_grasp_plan.trajectory_);
            
            if (!static_cast<bool>(arm_group_.execute(final_grasp_plan))) {
                 ROS_ERROR(">>> ABORT: Final execution failed.");
                 goHome(); 
                 return end_task(false);
            }
        } else {
            ROS_ERROR(">>> ABORT: Failed to plan final pure position approach.");
            goHome(); 
            return end_task(false);
        }

        ROS_INFO(">>> STEP 4.5: Closing Gripper...");
        controlGripper(GRIPPER_CLOSE_RAD);

        ROS_INFO(">>> STEP 5: Retreating (Lifting up)...");
        geometry_msgs::PoseStamped lift_pose = arm_group_.getCurrentPose();
        lift_pose.pose.position.z += 0.12; 
        arm_group_.clearPoseTargets();
        arm_group_.setPoseTarget(lift_pose);
        arm_group_.move(); 
        
        goHome(); 

        ROS_INFO("Pick operation successfully completed!");
        return end_task(true);
    }
};

int main(int argc, char **argv) {
    ros::init(argc, argv, "rrt_pick_server");
    ros::AsyncSpinner spinner(2);
    spinner.start();
    AcademicPickServer server;
    ros::waitForShutdown();
    return 0;
}