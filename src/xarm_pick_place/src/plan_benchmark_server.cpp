#include <ros/ros.h>
#include <moveit/move_group_interface/move_group_interface.h>
#include <moveit/planning_scene_interface/planning_scene_interface.h>
#include <tf2_ros/transform_listener.h>
#include <tf2_geometry_msgs/tf2_geometry_msgs.h>
#include <tf2/LinearMath/Quaternion.h>
#include <xarm_pick_place/PlanBenchmark.h>
#include <std_srvs/Empty.h>
#include <cmath>
#include <future>
#include <functional>
#include <mutex>
#include <condition_variable>

struct PlanResult {
    moveit::planning_interface::MoveItErrorCode error;
    moveit::planning_interface::MoveGroupInterface::Plan plan;
    std::mutex mtx;
    std::condition_variable cv;
    bool done = false;

    void set(moveit::planning_interface::MoveItErrorCode e) {
        std::lock_guard<std::mutex> l(mtx);
        error = e;
        done = true;
        cv.notify_one();
    }

    bool wait(double timeout_sec) {
        std::unique_lock<std::mutex> l(mtx);
        return cv.wait_for(l, std::chrono::milliseconds(static_cast<long>(timeout_sec * 1000)),
                           [this] { return done; });
    }
};

class PlanBenchmarkServer {
private:
    ros::NodeHandle &nh_;
    ros::ServiceServer plan_benchmark_server_;
    ros::ServiceClient clear_octomap_client_;
    moveit::planning_interface::MoveGroupInterface arm_group_;
    tf2_ros::Buffer tf_buffer_;
    tf2_ros::TransformListener tf_listener_;
    const double APPROACH_DISTANCE = 0.12;

public:
    PlanBenchmarkServer(ros::NodeHandle &nh)
        : nh_(nh), arm_group_("xarm"), tf_listener_(tf_buffer_) {
        arm_group_.setPlannerId("RRTConnectkConfigDefault");
        arm_group_.setPlanningTime(10.0);
        arm_group_.setMaxVelocityScalingFactor(0.2);
        arm_group_.setMaxAccelerationScalingFactor(0.2);
        arm_group_.setPoseReferenceFrame("base_link");
        arm_group_.setGoalPositionTolerance(0.01);
        arm_group_.setGoalOrientationTolerance(0.05);
        clear_octomap_client_ = nh_.serviceClient<std_srvs::Empty>("/clear_octomap");
        plan_benchmark_server_ = nh_.advertiseService("/arm/plan_benchmark", &PlanBenchmarkServer::planBenchmarkCallback, this);
        ROS_INFO("Plan Benchmark Server ready at /arm/plan_benchmark");
    }

    bool runPlanning(const geometry_msgs::PoseStamped &target,
                     PlanResult &result) {
        arm_group_.setPoseTarget(target);
        moveit::planning_interface::MoveItErrorCode err = arm_group_.plan(result.plan);
        result.set(err);
        return true;
    }

    bool runPlanningPosition(double x, double y, double z,
                            PlanResult &result) {
        arm_group_.clearPoseTargets();
        arm_group_.setPositionTarget(x, y, z);
        moveit::planning_interface::MoveItErrorCode err = arm_group_.plan(result.plan);
        result.set(err);
        return true;
    }

    bool planWithTimeout(const geometry_msgs::PoseStamped &target,
                         double timeout_sec) {
        PlanResult result;
        std::thread t([this, &target, &result] {
            this->runPlanning(target, result);
        });

        bool finished = result.wait(timeout_sec);
        t.join();

        if (!finished) {
            ROS_WARN("Planning timed out after %.1f s", timeout_sec);
            return false;
        }
        bool ok = (result.error.val == moveit_msgs::MoveItErrorCodes::SUCCESS);
        if (!ok) {
            ROS_WARN("Planning failed: error code %d", result.error.val);
        }
        return ok;
    }

    bool planPositionWithTimeout(double x, double y, double z,
                                 double timeout_sec) {
        PlanResult result;
        std::thread t([this, x, y, z, &result] {
            this->runPlanningPosition(x, y, z, result);
        });

        bool finished = result.wait(timeout_sec);
        t.join();

        if (!finished) {
            ROS_WARN("Planning (position) timed out after %.1f s", timeout_sec);
            return false;
        }
        bool ok = (result.error.val == moveit_msgs::MoveItErrorCodes::SUCCESS);
        if (!ok) {
            ROS_WARN("Planning (position) failed: error code %d", result.error.val);
        }
        return ok;
    }

    bool planBenchmarkCallback(xarm_pick_place::PlanBenchmark::Request &req,
                              xarm_pick_place::PlanBenchmark::Response &res) {
        ros::Time callback_start = ros::Time::now();
        ROS_INFO("Plan benchmark: X=%.3f Y=%.3f Z=%.3f", req.x, req.y, req.z);

        try {
            std_srvs::Empty empty_srv;
            clear_octomap_client_.call(empty_srv);
            ROS_INFO("Octomap cleared.");
        } catch (const std::exception &e) {
            ROS_WARN("clear_octomap call failed: %s", e.what());
        }

        double x = req.x;
        double y = req.y;
        double z = req.z;
        if (z < 0.05) z = 0.05;

        bool plan_success = false;
        bool use_pure_position = false;
        geometry_msgs::PoseStamped pre_grasp_pose, final_grasp_pose;
        pre_grasp_pose.header.frame_id = "base_link";
        final_grasp_pose.header.frame_id = "base_link";

        int angles_tried = 0;
        const int MAX_ANGLE = 90;
        const int ANGLE_STEP = 10;
        const double PLAN_TIMEOUT = 8.0;
        const double LOOP_TIMEOUT = 25.0;

        ros::Time loop_start = ros::Time::now();
        for (int angle = 0; angle <= MAX_ANGLE; angle += ANGLE_STEP) {
            if ((ros::Time::now() - loop_start).toSec() > LOOP_TIMEOUT) {
                ROS_WARN("Planning loop total time exceeded %.1f s, breaking.", LOOP_TIMEOUT);
                break;
            }
            angles_tried++;
            double pitch = angle * M_PI / 180.0;
            double yaw = std::atan2(y, x);

            final_grasp_pose.pose.position.x = x;
            final_grasp_pose.pose.position.y = y;
            final_grasp_pose.pose.position.z = z;
            tf2::Quaternion orientation;
            orientation.setRPY(0.0, pitch, yaw);
            final_grasp_pose.pose.orientation = tf2::toMsg(orientation);

            pre_grasp_pose = final_grasp_pose;
            pre_grasp_pose.pose.position.x -= APPROACH_DISTANCE * std::cos(pitch) * std::cos(yaw);
            pre_grasp_pose.pose.position.y -= APPROACH_DISTANCE * std::cos(pitch) * std::sin(yaw);
            pre_grasp_pose.pose.position.z += APPROACH_DISTANCE * std::sin(pitch);

            if (planWithTimeout(pre_grasp_pose, PLAN_TIMEOUT)) {
                plan_success = true;
                ROS_INFO("Plan found! Pitch=%d deg, angles_tried=%d", angle, angles_tried);
                break;
            }
        }

        if (!plan_success) {
            ROS_WARN("Plan A failed. Trying Plan B (pure position)...");
            use_pure_position = true;
            if (planPositionWithTimeout(x - 0.10, y, z + 0.05, PLAN_TIMEOUT)) {
                plan_success = true;
                ROS_INFO("Plan B (pure position) found!");
            }
        }

        double planning_time = (ros::Time::now() - callback_start).toSec();

        res.success = plan_success;
        res.planning_time_s = planning_time;
        res.angles_tried = angles_tried;

        if (plan_success) {
            res.response_type = use_pure_position ? "PLAN_B" : "PLAN_A";
            res.message = use_pure_position
                ? "Plan found via Plan B (pure position)"
                : "Plan found via Plan A (iterative angle search)";
        } else {
            res.response_type = "FAILED";
            res.message = "No feasible plan found after all attempts";
        }

        ROS_INFO("Result: success=%d, type=%s, time=%.2fs, angles=%d",
                 res.success, res.response_type.c_str(), res.planning_time_s, res.angles_tried);
        return true;
    }
};

int main(int argc, char **argv) {
    ros::init(argc, argv, "plan_benchmark_server");
    ros::NodeHandle nh;
    ros::AsyncSpinner spinner(1);
    spinner.start();
    PlanBenchmarkServer server(nh);
    ros::waitForShutdown();
    return 0;
}
