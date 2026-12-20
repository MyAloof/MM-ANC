// Synchronous ROS Noetic TEB core. Time advances only in Gazebo, outside this process.
#include <teb_local_planner/optimal_planner.h>
#include <ros/ros.h>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <memory>
namespace teb=teb_local_planner;
int main(int argc,char** argv){
 ros::init(argc,argv,"mmanc_teb_core",ros::init_options::NoSigintHandler);
 ros::NodeHandle cfg_ns("/mmanc_control/TebLocalPlannerROS");
 teb::TebConfig cfg;
 cfg.loadRosParamFromNodeHandle(cfg_ns);
 if(std::abs(cfg.goal_tolerance.xy_goal_tolerance-.10)>1e-6 ||
    std::abs(cfg.goal_tolerance.yaw_goal_tolerance-.15)>1e-6 ||
    cfg.robot.max_vel_x!=.5 || cfg.robot.max_vel_theta!=2.) return 2;
 teb::Point2dContainer outline;
 for(auto x:{.25,-.25}){
   outline.emplace_back(x,.8*x);outline.emplace_back(x,-.8*x);
 }
 auto footprint=boost::make_shared<teb::PolygonRobotFootprint>(outline);
 teb::ObstContainer obstacles;
 for(int i=1;i<=4;i+=2){
   const double x=std::stod(argv[i]),y=std::stod(argv[i+1]);
   auto t=boost::make_shared<teb::PolygonObstacle>();
   for(double sign:{1.,-1.}){
     t->pushBackVertex(x+sign*.30,y+sign*.30);
     t->pushBackVertex(x+sign*.30,y-sign*.30);
   }
   t->finalizePolygon();obstacles.push_back(t);
 }
 std::unique_ptr<teb::TebOptimalPlanner> planner;
 double x,y,angle,v,w,tx,ty,ta,xy;
 int reset;
 std::cout<<std::setprecision(17)<<"TEB READY "<<cfg.trajectory.control_look_ahead_poses<<std::endl;
 while(std::cin>>reset>>x>>y>>angle>>v>>w>>tx>>ty>>ta>>xy){
   if(reset){
    cfg.goal_tolerance.xy_goal_tolerance=xy;
    planner.reset(new teb::TebOptimalPlanner(cfg,&obstacles,footprint));
   }
   if(std::hypot(tx-x,ty-y)<cfg.goal_tolerance.xy_goal_tolerance &&
      std::abs(std::remainder(ta-angle,2*M_PI))<cfg.goal_tolerance.yaw_goal_tolerance){
     std::cout<<"TEB stop 0 0"<<std::endl;continue;
   }
   geometry_msgs::Twist vel;
   vel.linear.x=v;vel.angular.z=w;
   double vx=0,vy=0,omega=0;
   if(!planner->plan(teb::PoseSE2(x,y,angle),teb::PoseSE2(tx,ty,ta),&vel,cfg.goal_tolerance.free_goal_vel) ||
      !planner->getVelocityCommand(vx,vy,omega,cfg.trajectory.control_look_ahead_poses) ||
      !std::isfinite(vx)||!std::isfinite(omega)){
      std::cout<<"TEB failed 0 0"<<std::endl;continue;
   }
   std::cout<<"TEB move "<<std::clamp(vx,-cfg.robot.max_vel_x_backwards,cfg.robot.max_vel_x)
            <<" "<<std::clamp(omega,-cfg.robot.max_vel_theta,cfg.robot.max_vel_theta)<<std::endl;
 }
 return 0;
}
