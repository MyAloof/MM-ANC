// Gazebo 11 standalone ODE server. Actuation uses bounded joint motors only.
#include <gazebo/gazebo.hh>
#include <gazebo/physics/physics.hh>
#include <gazebo/physics/ContactManager.hh>
#include <gazebo/physics/Contact.hh>
#include <gazebo/common/Events.hh>
#include <iomanip>
#include <fstream>
#include <cmath>
#include <algorithm>
using namespace gazebo;
using namespace std;
using Pose=ignition::math::Pose3d;
void pose(ostream& out,const Pose& p){
 auto r=p.Rot(); out<<' '<<p.Pos()<<' '<<r.X()<<' '<<r.Y()<<' '<<r.Z()<<' '<<r.W();
}
int main(int argc,char** argv){
 if(argc!=3)return 1;
 ofstream log(argv[2],ios::binary);
 gazebo::setupServer();
 auto w=gazebo::loadWorld(argv[1]);
 if(!w)return 2;
 auto m=w->ModelByName("robot");
 auto obj=w->ModelByName("sphere")->GetLink("ball");
 auto base=m->GetLink("base_link"),wrist=m->GetLink("arm_6_link");
 auto cm=w->Physics()->GetContactManager();
 cm->SetNeverDropContacts(true);
 vector<physics::JointPtr> J;
 for(auto n:{"rail_x","rail_y","turn","arm_1_joint","arm_2_joint","arm_3_joint","arm_4_joint","arm_5_joint","arm_6_joint","gripper_1_joint","gripper_2_joint"}){
  auto j=m->GetJoint(n);if(!j){cerr<<n<<" missing\n";return 3;}J.push_back(j);
 }
 int left=0,phase=-1,tick=0; double u[10]={},v[11]={};
 cout<<setprecision(13);
 auto start=event::Events::ConnectWorldUpdateBegin([&](const common::UpdateInfo&){
  if(!left){
   cout<<"STATE "<<tick;pose(cout,base->WorldPose());pose(cout,obj->WorldPose());
   for(int i=3;i<11;i++)cout<<' '<<J[i]->Position(0);
   cout<<endl;
   if(!(cin>>left>>phase)||left<=0){log.flush();std::quick_exit(0);}
   for(auto& x:u)if(!(cin>>x))std::quick_exit(4);
  }
  for(int i=0;i<11;i++){
   double force=i<3?300.:(i<9?20.:0.14);
   v[i]=i<3?u[i]:clamp((u[min(i,9)]-J[i]->Position(0))*30.,-.35,.35);
   J[i]->SetParam("fmax",0,force);
   J[i]->SetParam("vel",0,v[i]);
  }
 });
 auto finish=event::Events::ConnectWorldUpdateEnd([&](){
  double row[52]={};int k=0;
  row[k++]=++tick;row[k++]=phase;
  auto push=[&](const Pose& p){
   auto r=p.Rot(); auto a=p.Pos();
   for(double x:{a.X(),a.Y(),a.Z(),r.X(),r.Y(),r.Z(),r.W()})row[k++]=x;
  };
  push(base->WorldPose());push(obj->WorldPose());push(wrist->WorldPose());
  for(auto& j:J)row[k++]=j->Position(0);
  for(double a:v)row[k++]=a;
  // Count active contact points per finger, support, other object and robot-support.
  for(unsigned i=0;i<cm->GetContactCount();i++){
   auto c=cm->GetContact(i);
   auto a=c->collision1->GetLink()->GetName(),b=c->collision2->GetLink()->GetName();
   if(b=="ball")swap(a,b);
   if(a=="ball"){
    int index=b=="gripper_1_link"?0:(b=="gripper_2_link"?1:(b=="stand"?2:3));
    row[k+index]+=c->count;
   }else if(a=="stand"||b=="stand")row[k+4]+=c->count;
   for(int d=0;d<c->count;d++)row[k+5]=max(row[k+5],c->depths[d]);
  }
  row[51]=w->SimTime().Double();
  log.write((char*)row,sizeof(row));left--;
 });
 w->RunBlocking(40000);
 gazebo::shutdown();
 return 5;
}
