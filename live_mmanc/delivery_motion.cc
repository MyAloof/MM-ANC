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
void pose(ostream& out,const ignition::math::Pose3d& p){
 auto r=p.Rot(); out<<' '<<p.Pos()<<' '<<r.X()<<' '<<r.Y()<<' '<<r.Z()<<' '<<r.W();
}

#include <thread>
#include <atomic>
#include <unistd.h>
#include <poll.h>
#include <fcntl.h>
using namespace gazebo;
// One joint controller loaded by the actual Gazebo server. Only step when
// the desktop application requests a block. No model attachment or pose edits.
class Motion: public WorldPlugin{
 physics::WorldPtr w;
 physics::LinkPtr base,wrist;
 vector<physics::LinkPtr> bodies;
 vector<physics::JointPtr> J;
 int selected=0,phase=0,tick=0;
 double u[10]={},v[11]={};
 ofstream log,reply;
 event::ConnectionPtr start,finish;
 thread worker;
 atomic<bool> quit{false};
 public:
 ~Motion(){quit=true;if(worker.joinable())worker.join();}
 void Load(physics::WorldPtr world,sdf::ElementPtr) override{
  w=world;
  auto m=w->ModelByName("robot");
  for(string n:{"apple","bottle"}) bodies.push_back(w->ModelByName(n)->GetLink(n+"_link"));
  base=m->GetLink("base_link");wrist=m->GetLink("arm_6_link");
  auto cm=w->Physics()->GetContactManager();cm->SetNeverDropContacts(true);
  for(auto n:{"rail_x","rail_y","turn","arm_1_joint","arm_2_joint","arm_3_joint","arm_4_joint","arm_5_joint","arm_6_joint","gripper_1_joint","gripper_2_joint"}){
   auto j=m->GetJoint(n);if(!j){gzerr<<n<<" missing";return;}J.push_back(j);
  }
  u[9]=.69;
  start=event::Events::ConnectWorldUpdateBegin([this](const common::UpdateInfo&){
  for(int i=0;i<11;i++){
   double force=i<3?300.:(i<9?20.:0.14);
   v[i]=i<3?u[i]:clamp((u[min(i,9)]-J[i]->Position(0))*30.,-.35,.35);
   J[i]->SetParam("fmax",0,force);
   J[i]->SetParam("vel",0,v[i]);
  }
 });
 finish=event::Events::ConnectWorldUpdateEnd([this,cm](){
  double row[68]={};int k=0;
  row[k++]=++tick;row[k++]=phase;
  auto push=[&](const ignition::math::Pose3d& p){
   auto r=p.Rot(); auto a=p.Pos();
   for(double x:{a.X(),a.Y(),a.Z(),r.X(),r.Y(),r.Z(),r.W()})row[k++]=x;
  };
  push(base->WorldPose());push(bodies[selected]->WorldPose());push(wrist->WorldPose());
  for(auto& j:J)row[k++]=j->Position(0);
  for(double a:v)row[k++]=a;
  // Count active contact points per finger, support, other object and robot-support.
  for(unsigned i=0;i<cm->GetContactCount();i++){
   auto c=cm->GetContact(i);
   auto a=c->collision1->GetLink()->GetName(),b=c->collision2->GetLink()->GetName();
   string name=bodies[selected]->GetName();
   if(b==name)swap(a,b);
   auto robot=[](string n){return n=="base_link" || n.find("arm_")==0 || n.find("gripper_")==0;};
   auto fixed=[](string n){return n.find("table")==0 || n=="link";};
   if((robot(a)&&fixed(b))||(robot(b)&&fixed(a)))row[49]+=c->count;
   if(a!=name && ((robot(a)&&!fixed(b))||(robot(b)&&!fixed(a))))row[67]+=c->count;
   if(a==name){
    int index=b=="gripper_1_link"?0:(b=="gripper_2_link"?1:(fixed(b)?2:3));
    row[k+index]+=c->count;
    if(b=="table1_top")row[60]+=c->count;
    if(b=="table2_top")row[61]+=c->count;
   }
   for(int d=0;d<c->count;d++)row[k+5]=max(row[k+5],c->depths[d]);
  }
  row[51]=w->SimTime().Double();
  row[52]=selected;k=53;
  for(int i=0;i<2;i++)if(i!=selected)push(bodies[i]->WorldPose());
  log.write((char*)row,sizeof(row));
 });

 worker=thread([this](){
   string dir=getenv("MMANC_TEMP");
   int fd=open((dir+"/commands").c_str(),O_RDWR|O_NONBLOCK);
   reply.open(dir+"/states");reply<<setprecision(13);
   log.open(dir+"/raw",ios::binary);
   auto state=[&](){
    log.flush();reply<<"STATE "<<tick;pose(reply,base->WorldPose());
    for(auto& b:bodies)pose(reply,b->WorldPose());pose(reply,wrist->WorldPose());
    for(int i=3;i<11;i++)reply<<' '<<J[i]->Position(0);
    reply<<endl;
   };
   state();pollfd fds{fd,POLLIN,0};
   while(!quit){
    if(poll(&fds,1,80)<=0)continue;
    char buf[2048];int k=read(fd,buf,2047);if(k<=0)continue;
    buf[k]=0;istringstream msg(buf);int count;
    if(!(msg>>count>>phase>>selected)||selected<0||selected>1)return;
    if(count<0){
     w->SetPaused(true);w->Reset();tick=0;
     double x=0,y=0;if(!(msg>>x>>y)||abs(x)>.055||abs(y)>.01)return;
     for(auto& b:bodies){
       auto p=b->InitialRelativePose();
       p.Pos().X()+=x;p.Pos().Y()+=y;
       b->SetWorldPose(p);
     }
     log.close();log.open(dir+"/raw",ios::binary|ios::trunc);
     state();continue;
    }
    if(count==0 || count>400)return;
    for(auto& x:u)if(!(msg>>x))return;
    w->Step(count);state();
   }
   close(fd);
 });
 }
};
GZ_REGISTER_WORLD_PLUGIN(Motion)
