"""Independent simulation stress series. Launch from catkin_ws with ros_python.sh."""
import sys,time,json,hashlib,threading,random,math
from pathlib import Path
import rospy,actionlib,tf2_ros,numpy as np,torch
from scipy.spatial.transform import Rotation as Rot
from PIL import Image as Picture
from gazebo_msgs.srv import SpawnModel,DeleteModel,GetModelState,GetWorldProperties,SetModelState,GetLinkState,SetModelConfiguration
from gazebo_msgs.msg import ModelState
from geometry_msgs.msg import Pose,Twist
from sensor_msgs.msg import Image,CameraInfo,JointState
from std_msgs.msg import String
from std_srvs.srv import Empty
from controller_manager_msgs.srv import SwitchController
from move_base_msgs.msg import MoveBaseAction,MoveBaseGoal
from moveit_msgs.msg import CollisionObject,PlanningScene
from shape_msgs.msg import SolidPrimitive
from xarm_pick_place.srv import TargetPickPose
sys.path.insert(0,'src/yolo_detection/scripts')
from yolo_detector import YOLODetector,YOLO_NAME_MAP,YOLO
R=Path(__file__).resolve().parents[1]
run=sys.argv[1];assert run.isidentifier()
D=R/'data'/run;D.mkdir(exist_ok=True)
assert 'miniconda3/envs/pytorch/' in sys.executable and torch.cuda.is_available()
rospy.init_node('revision_series',anonymous=True)
clock=rospy.get_time;wall=time.monotonic
svc=lambda n,t:rospy.ServiceProxy('/gazebo/'+n,t)
get=svc('get_model_state',GetModelState);link=svc('get_link_state',GetLinkState)
world=svc('get_world_properties',GetWorldProperties);delete=svc('delete_model',DeleteModel);spawn=svc('spawn_sdf_model',SpawnModel)
switch=rospy.ServiceProxy('/controller_manager/switch_controller',SwitchController)
vel=rospy.Publisher('/cmd_vel',Twist,queue_size=2)
scene_pub=rospy.Publisher('/planning_scene',PlanningScene,queue_size=1,latch=True)
nav=actionlib.SimpleActionClient('/move_base',MoveBaseAction);assert nav.wait_for_server(rospy.Duration(10))
buf=tf2_ros.Buffer();listener=tf2_ros.TransformListener(buf)
phases=[];states={}
def joints(m):states.update(zip(m.name,m.position))
subs=[rospy.Subscriber('/joint_states',JointState,joints),rospy.Subscriber('/revision/pick_phase',String,lambda m:phases.append([clock(),wall(),m.data]))]
weights=Path('src/yolo_detection/yolov8n.pt');model=YOLO(str(weights));model.to(0)
model.predict(np.zeros((480,640,3),np.uint8),conf=.1,device=0,verbose=False)
from collections import deque
colors=deque(maxlen=12);depths=deque(maxlen=12)
color_sub=rospy.Subscriber('/end_camera/image_raw',Image,colors.append,queue_size=1,buff_size=2000000)
depth_sub=rospy.Subscriber('/end_camera/depth/image_raw',Image,depths.append,queue_size=1,buff_size=2000000)
K=rospy.wait_for_message('/end_camera/depth/camera_info',CameraInfo,timeout=8).K
vec=lambda p:[p.x,p.y,p.z];quat=lambda p:vec(p)+[p.w]
def pose(p):return vec(p.position)+quat(p.orientation)
def pos(x,y,z):
 p=Pose();p.position.x=x;p.position.y=y;p.position.z=z;p.orientation.w=1;return p
def at(name):
 m=get(name,'world');assert m.success;return pose(m.pose)
def make(n,geom,static,color,xyz):
 sdf=f'''<sdf version="1.6"><model name="{n}"><static>{static}</static><link name="body"><inertial><mass>0.03</mass><inertia><ixx>0.0000192</ixx><iyy>0.0000192</iyy><izz>0.0000192</izz></inertia></inertial><collision name="c"><geometry>{geom}</geometry><surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision><visual name="v"><geometry>{geom}</geometry><material><ambient>{color} 1</ambient><diffuse>{color} 1</diffuse></material></visual></link></model></sdf>'''
 result=spawn(n,sdf,'',pos(*xyz),'world');assert result.success,result.status_message
names=[f'arm_{i}_joint' for i in range(1,7)]+['gripper_1_joint','gripper_2_joint']
def reset(x,y):
 vel.publish(Twist())
 for n in [v for v in world().model_names if v.startswith(('revision_target','revision_pedestal'))]:
  if n in world().model_names:
   assert delete(n).success;end=wall()+8
   while n in world().model_names:
    assert wall()<end;time.sleep(.05)
 controllers=['xarm_controller','gripper_controller'];assert switch([],controllers,2,False,5).ok
 svc('pause_physics',Empty)()
 try:
  assert svc('set_model_configuration',SetModelConfiguration)('robot','robot_description',names,[0.]*8).success
  m=ModelState();m.model_name='robot';m.reference_frame='world';m.pose=pos(0,0,.08)
  assert svc('set_model_state',SetModelState)(m).success
 finally:svc('unpause_physics',Empty)()
 assert switch(controllers,[],2,False,5).ok
 make(support,'<box><size>0.16 0.16 0.68</size></box>','true','0.45 0.45 0.45',(x,y,.34))
 rospy.sleep(.15)
 make(target,'<sphere><radius>0.04</radius></sphere>','false','0.95 0.02 0.02',(x,y,.721))
 rospy.sleep(1.5);b=at('robot');a=at(target);j=[states.get(k) for k in names]
 print('reset',b[:3],a[:3],round(max(map(abs,j[:6])),4))
 assert np.linalg.norm(b[:2])<.01 and abs(b[2]-.08)<.02 and abs(a[2]-.72)<.003 and max(map(abs,j[:6]))<.04, str([b,a,j])
 return dict(robot=b,apple=a,support=at(support),joints=j)
def observe(out,row):
 start=clock();limit=wall()+5
 while True:
  ds={d.header.stamp.to_nsec():d for d in list(depths)};pairs=[(m,ds[m.header.stamp.to_nsec()]) for m in list(colors) if m.header.stamp.to_sec()>start and m.header.stamp.to_nsec() in ds]
  if pairs:msg,depth=pairs[0];break
  assert wall()<limit,'no synchronized RGB-D';time.sleep(.015)
 im=np.frombuffer(msg.data,np.uint8).reshape(msg.height,msg.width,3);dep=np.frombuffer(depth.data,np.float32).reshape(depth.height,depth.width)
 assert msg.encoding in ('rgb8','bgr8') and depth.encoding=='32FC1'
 rgb=im if msg.encoding=='rgb8' else im[:,:,::-1];Picture.fromarray(rgb).save(out.with_suffix('.png'))
 red=(rgb[:,:,0]>100)&(rgb[:,:,1]<60)&(rgb[:,:,2]<60)
 row.update(rgb_time=msg.header.stamp.to_sec(),depth_time=depth.header.stamp.to_sec(),encoding=msg.encoding,red_pixels=int(red.sum()),boxes=[])
 for box in model.predict(im.copy(),conf=.1,device=0,verbose=False)[0].boxes:
  label=model.names[int(box.cls[0])].lower();mapped=YOLO_NAME_MAP.get(label,label);bb=list(map(int,box.xyxy[0]));u,v,w,h=bb
  z=YOLODetector._get_median_depth(dep,*bb);row['boxes'].append([label,mapped,float(box.conf[0]),bb,z if z and math.isfinite(z) else None])
  if mapped!='apple' or not z or not math.isfinite(z):continue
  t=buf.lookup_transform('base_link','camera_link_optical',rospy.Time(0),rospy.Duration(2)).transform
  cam=[((u+w)/2-K[2])*z/K[0],((v+h)/2-K[5])*z/K[4],z];row['TF']=vec(t.translation)+quat(t.rotation)
  return (Rot.from_quat(quat(t.rotation)).apply(cam)+vec(t.translation)).tolist()
def episode(out,x,y):
 global target,support
 for attempt in range(1,4):
  target=f'revision_target_{run}_{out.stem}_{attempt}';support=f'revision_pedestal_{run}_{out.stem}_{attempt}'
  try:initial=reset(x,y);break
  except AssertionError as exc:
   with (D/'resets.ndjson').open('a') as log:log.write(json.dumps([out.stem,attempt,clock(),wall(),str(exc)])+'\n')
   if attempt==3:raise
 phases.clear();row=dict(reset_attempt=attempt,id=out.stem,initial=initial,command='navigate then pick apple',start=[clock(),wall()],grade='Fail',interventions=0)
 g=MoveBaseGoal();g.target_pose.header.frame_id='map';g.target_pose.header.stamp=rospy.Time.now();g.target_pose.pose=pos(.02,0,0);nav.send_goal(g)
 if not nav.wait_for_result(rospy.Duration(12)):
  nav.cancel_goal();nav.wait_for_result(rospy.Duration(2))
 if nav.get_state()==3:
  from nav_msgs.msg import Odometry
  row['terminal']=[];t0=wall()
  while wall()-t0<8:
   o=rospy.wait_for_message('/odom',Odometry,timeout=2).pose.pose;dx=.32-o.position.x;dy=-o.position.y;dist=math.hypot(dx,dy)
   if dist<.003:break
   a=math.atan2(dy,dx)-Rot.from_quat(quat(o.orientation)).as_euler('xyz')[2];cmd=Twist();cmd.linear.x=min(.15,dist*min(.8,.4+2*dist));cmd.angular.z=max(-.5,min(.5,.8*math.atan2(math.sin(a),math.cos(a))))
   row['terminal'].append([clock(),wall(),o.position.x,o.position.y,cmd.linear.x,cmd.angular.z]);vel.publish(cmd);rospy.sleep(.05)
  vel.publish(Twist());rospy.sleep(.2);row['before_alignment']=at('robot');t0=wall()
  while wall()-t0<3:
   o=rospy.wait_for_message('/odom',Odometry,timeout=2).pose.pose;a=Rot.from_quat(quat(o.orientation)).as_euler('xyz')[2]
   if abs(a)<.06:break
   cmd=Twist();cmd.angular.z=max(-.6,min(.6,-3*a));vel.publish(cmd);rospy.sleep(.05)
 vel.publish(Twist());rospy.sleep(.35);b=at('robot');rot=Rot.from_quat(b[3:]);yaw=rot.as_euler('xyz')[2]
 row.update(nav_status=nav.get_state(),arrival=b,yaw_deg=float(np.degrees(yaw)),nav_end=[clock(),wall()],target_before=at(target))
 print('nav',row['nav_status'],b[:3],row['yaw_deg'])
 if row['nav_status']!=3:row['stage']='navigation';return row
 pred=observe(out,row);row.update(pred=pred,vision_end=[clock(),wall()]);print('vision',row['red_pixels'],row['boxes'],pred)
 if pred is None:row['stage']='perception';return row
 co=CollisionObject();co.id='revision_pedestal';co.header.frame_id='base_link';co.operation=CollisionObject.ADD
 prim=SolidPrimitive();prim.type=SolidPrimitive.BOX;prim.dimensions=[.16,.16,.68]
 p=pos(*(rot.inv().apply(np.array([x,y,.34])-b[:3])-[0,0,.05]));p.orientation.x,p.orientation.y,p.orientation.z,p.orientation.w=rot.inv().as_quat()
 co.primitives=[prim];co.primitive_poses=[p];scene=PlanningScene();scene.is_diff=True;scene.world.collision_objects=[co];scene_pub.publish(scene);rospy.sleep(.2)
 trace=[];result=[]
 def call():result.append(rospy.ServiceProxy('/revision/pick',TargetPickPose)(*pred).success)
 th=threading.Thread(target=call,daemon=True);th.start();deadline=wall()+180
 while True:
  t=clock();a=at(target);m=link('robot::arm_6_link','world');assert m.success;e=pose(m.link_state.pose);r=Rot.from_quat(e[3:]);tcp=np.array(e[:3])+r.apply([0,.125,0]);rt=r*Rot.from_euler('xyz',[-math.pi/2,0,math.pi/2]);relative=rt.inv().apply(np.array(a[:3])-tcp);q=(rt.inv()*Rot.from_quat(a[3:])).as_quat()
  trace.append([t,wall(),*a,*tcp,*rt.as_quat(),*relative,*q]);assert wall()<deadline,'service timeout'
  if not th.is_alive():break
  time.sleep(.05)
 assert result and len(trace)>1;row.update(service=result[0],phases=list(phases),trace=trace,stage=phases[-1][2] if phases else 'unknown',peak_lift=max(r[4] for r in trace)-row['target_before'][2]);print(row['stage'],row['peak_lift'])
 if row['peak_lift']>=.05:row['grade']='review_trajectory'
 return row
rng=random.Random(20261215);points=[[round(rng.uniform(.69,.75),5),round(rng.uniform(-.045,.045),5)] for _ in range(50)] if run=='stress50' else [[.72,0]]
hashfile=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
config=dict(points=points,joints=names,seed=20261215,weights=hashfile(weights),script=hashfile(__file__),model=hashfile(R/'scratch/diagnostic_robot_effort.urdf'),torch=torch.__version__,python=sys.executable,K=K,trace_columns='sim wall object_xyz_xyzw tcp_xyz_xyzw relative_xyz_xyzw',planner_requested='RRTConnect',goal=[.32,0,0],max_attempts_per_point=1,max_reset_tries=3)
f=D/'config.json';txt=json.dumps(config,indent=2)
if f.exists():assert f.read_text()==txt
else:f.write_text(txt)
for i,(x,y) in enumerate(points,1):
 out=D/f'{i:02d}.json'
 if out.exists():continue
 target=f'revision_target_{run}_{i}';support=f'revision_pedestal_{run}_{i}'
 print('episode',i,x,y)
 try:
  row=episode(out,x,y);row.update(end=[clock(),wall()],final=at(target));out.write_text(json.dumps(row,allow_nan=False));print('completed',i,row['stage'],row['grade'])
 except Exception as exc:
  out.with_suffix('.invalid').write_text(repr(exc));raise






