#include <ros/ros.h>
#include <moveit/move_group_interface/move_group_interface.h>
#include <xarm_pick_place/TargetPickPose.h>
#include <trajectory_msgs/JointTrajectory.h>
#include <sensor_msgs/JointState.h>
#include <std_msgs/String.h>
#include <tf2/LinearMath/Quaternion.h>
#include <tf2_geometry_msgs/tf2_geometry_msgs.h>

class ContactPick {
  ros::NodeHandle n;
  moveit::planning_interface::MoveGroupInterface arm;
  ros::Publisher grip,phase;
  ros::ServiceServer service;
  void event(const std::string& s){std_msgs::String m;m.data=s;phase.publish(m);ROS_INFO_STREAM(s);}
  void gripper(double value){
    trajectory_msgs::JointTrajectory t;t.joint_names={"gripper_1_joint"};
    trajectory_msgs::JointTrajectoryPoint p;p.positions={value};p.time_from_start=ros::Duration(3);t.points={p};grip.publish(t);ros::Duration(4).sleep();
  }
  bool move(const geometry_msgs::Pose& p){
    arm.setStartStateToCurrentState();arm.clearPoseTargets();arm.setPoseTarget(p);
    moveit::planning_interface::MoveGroupInterface::Plan plan;
    auto rc=arm.plan(plan);if(!bool(rc)){event("planning_failure:"+std::to_string(rc.val));return false;}
    rc=arm.execute(plan);if(!bool(rc)){event("execution_failure:"+std::to_string(rc.val));return false;}return true;
  }
public:
  ContactPick():arm("xarm"){
    arm.setPoseReferenceFrame("base_link");arm.setEndEffectorLink("gripper_centor_link");
    arm.setPlannerId("RRTConnect");arm.setPlanningTime(5);
    arm.setMaxVelocityScalingFactor(.12);arm.setMaxAccelerationScalingFactor(.1);
    arm.setGoalPositionTolerance(.003);arm.setGoalOrientationTolerance(.05);
    grip=n.advertise<trajectory_msgs::JointTrajectory>("/gripper_controller/command",1);
    phase=n.advertise<std_msgs::String>("/revision/pick_phase",10,true);
    service=n.advertiseService("/revision/pick",&ContactPick::pick,this);
    event("ready");
  }
  bool pick(xarm_pick_place::TargetPickPose::Request& req,xarm_pick_place::TargetPickPose::Response& res){
    res.success=false;event("home");gripper(.1);arm.clearPoseTargets();arm.setStartStateToCurrentState();arm.setJointValueTarget(std::vector<double>(6,0));
    if(!bool(arm.move())){event("home_failure");return true;}
    geometry_msgs::Pose p;p.position.x=req.x-.06;p.position.y=req.y;p.position.z=req.z+.04;
    // Position-only pose search matches the existing stack's fallback.
    arm.clearPoseTargets();arm.setStartStateToCurrentState();arm.setPositionTarget(p.position.x,p.position.y,p.position.z,"gripper_centor_link");
    moveit::planning_interface::MoveGroupInterface::Plan pre;
    event("approach_plan");auto rc=arm.plan(pre);if(!bool(rc)){event("planning_failure:"+std::to_string(rc.val));return true;}
    event("approach_execute");if(!bool(arm.execute(pre))){event("execution_failure");return true;}
    p=arm.getCurrentPose("gripper_centor_link").pose;
    event("open");gripper(.65);
    p.position.x=req.x;p.position.z=req.z;event("reach");if(!move(p))return true;
    event("close");gripper(.0);
    p.position.z+=.10;event("lift");if(!move(p))return true;
    event("hold");ros::Duration(5).sleep();res.success=true;event("finished");return true;
  }
};
int main(int argc,char**argv){ros::init(argc,argv,"revision_contact_pick");ros::AsyncSpinner sp(3);sp.start();ContactPick node;ros::waitForShutdown();}
