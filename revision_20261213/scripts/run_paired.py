"""Matched local Qwen / frozen script runs. See PAIRED_PROTOCOL.md."""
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
rospy.init_node('revision_paired',anonymous=True)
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
model.predict(np.zeros((480,640,3),np.uint8),conf=.25,device=0,verbose=False)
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
def reset(x,y,kind):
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
 if kind=='apple':
  half=.04;make(target,'<sphere><radius>0.04</radius></sphere>','false','0.95 0.02 0.02',(x,y,.721))
 else:
  # Simple geometry proxies: a blue narrow-neck bottle or a yellow handled cup.
  bottle=kind=='bottle';half=.075 if bottle else .05;radius=.03 if bottle else .04
  color='0.05 0.25 0.90 1' if bottle else '0.98 0.72 0.04 1'
  def cyl(r,h):return f'<cylinder><radius>{r}</radius><length>{h}</length></cylinder>'
  def block(w,d,h):return f'<box><size>{w} {d} {h}</size></box>'
  def part(idx,g,dz,dy=0):
   v=f'<pose>0 {dy} {dz} 0 0 0</pose><geometry>{g}</geometry>'
   return f'<collision name="c{idx}">{v}</collision><visual name="v{idx}">{v}<material><ambient>{color}</ambient><diffuse>{color}</diffuse></material></visual>'
  parts=part(0,cyl(radius,2*half),0)
  if bottle:parts+=part(1,cyl(.014,.05),.1)
  else:parts+=part(1,block(.01,.035,.008),.03,.055)+part(2,block(.01,.035,.008),-.03,.055)+part(3,block(.01,.008,.064),0,.07)
  sdf=f'<sdf version="1.6"><model name="{target}"><static>false</static><link name="body"><inertial><mass>0.06</mass><inertia><ixx>0.00013</ixx><iyy>0.00013</iyy><izz>0.00005</izz></inertia></inertial>{parts}</link></model></sdf>'
  assert spawn(target,sdf,'',pos(x,y,.681+half),'world').success
 rospy.sleep(1.0);b=at('robot');a=at(target);j=[states.get(k) for k in names]
 print('reset',b[:3],a[:3],round(max(map(abs,j[:6])),4))
 assert np.linalg.norm(b[:2])<.01 and abs(b[2]-.08)<.02 and abs(a[2]-(.68+half))<.003 and max(map(abs,j[:6]))<.08, str([b,a,j])
 return dict(robot=b,object_pose=a,support=at(support),joints=j)
def observe(out,row,kind):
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
 for box in model.predict(im.copy(),conf=.25,device=0,verbose=False)[0].boxes:
  label=model.names[int(box.cls[0])].lower();mapped=YOLO_NAME_MAP.get(label,label);bb=list(map(int,box.xyxy[0]));u,v,w,h=bb
  z=YOLODetector._get_median_depth(dep,*bb);row['boxes'].append([label,mapped,float(box.conf[0]),bb,z if z and math.isfinite(z) else None])
  if mapped!=kind or not z or not math.isfinite(z):continue
  t=buf.lookup_transform('base_link','camera_link_optical',rospy.Time(0),rospy.Duration(2)).transform
  cam=[((u+w)/2-K[2])*z/K[0],((v+h)/2-K[5])*z/K[4],z];row['TF']=vec(t.translation)+quat(t.rotation)
  return (Rot.from_quat(quat(t.rotation)).apply(cam)+vec(t.translation)).tolist()

from parser_baseline import parse
from local_qwen import Coordinator
bot=Coordinator()
print('unscored warmup',bot.generate('现在请去初始点。')[1],flush=True)
torch.cuda.empty_cache()
import csv
places={'初始点':0.,'桌子':.17,'大门':.30,'苹果桌':.20,'水瓶桌':.23}
def execute(out,trial):
 global target,support
 truth=json.loads(trial['expected']);kind=truth[1]['target'] if len(truth)>1 else 'apple'
 x=places[truth[0]['target']]+.40 if len(truth)>1 else .85;y=0.
 for attempt in range(1,4):
  target=f'revision_target_{run}_{out.stem}_{attempt}';support=f'revision_pedestal_{run}_{out.stem}_{attempt}'
  try:initial=reset(x,y,kind);break
  except AssertionError as exc:
   with (D/'resets.ndjson').open('a') as log:log.write(json.dumps([out.stem,attempt,clock(),wall(),str(exc)])+'\n')
   if attempt==3:raise
 phases.clear();row=dict(reset_attempt=attempt,id=trial['id'],rep=int(trial['rep']),split=trial['split'],initial=initial,command=trial['instruction'],expected=truth,interventions=0,stage='parse_error',success=False)
 row.update(condition=trial['condition'],order=int(trial['order']),schedule=int(out.stem))
 row['start']=[clock(),wall()];t=wall()
 if trial['condition']=='C1L':
  seq,raw,tokens,stop=bot.generate(trial['instruction'])
  dt=wall()-t
  row.update(raw=raw,tokens=tokens,stop=stop)
 else:
  seq=parse(trial['instruction'])
  dt=wall()-t
  assert seq==json.loads(trial['output'])
 row.update(parser_s=dt,output=seq)
 if seq!=truth:return row
 tx=places[seq[0]['target']];row['goal_x']=tx
 g=MoveBaseGoal();g.target_pose.header.frame_id='map';g.target_pose.header.stamp=rospy.Time.now();g.target_pose.pose=pos(tx,0,0);nav.send_goal(g)
 done=nav.wait_for_result(rospy.Duration(6))
 if not done:nav.cancel_goal();nav.wait_for_result(rospy.Duration(2))
 vel.publish(Twist());rospy.sleep(.25);b=at('robot');rot=Rot.from_quat(b[3:]);yaw=rot.as_euler('xyz')[2]
 row.update(nav_status=nav.get_state(),arrival=b,yaw_deg=float(np.degrees(yaw)),nav_end=[clock(),wall()],target_before=at(target))
 if not done:row['stage']='timeout';return row
 if row['nav_status']!=3 or math.hypot(b[0]-tx,b[1])>.10 or abs(yaw)>.15:row['stage']='navigation';return row
 if len(seq)==1:row.update(stage='navigation_complete',success=True);return row
 pred=observe(out,row,seq[1]['target']);row.update(pred=pred,vision_end=[clock(),wall()])
 if pred is None:row['stage']='no_target_pose';return row
 # Ground truth is only used by the scorer, not for issuing pickup coordinates.
 gt=rot.inv().apply(np.array(row['target_before'][:3])-b[:3])-[0,0,.05];err=float(np.linalg.norm(gt-pred));row['pose_error_m']=err
 if len(seq)==2:row.update(stage='detection_complete' if err<=.10 else 'wrong_target',success=err<=.10);return row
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
 if err>.10:row['stage']='wrong_target'
 if row['peak_lift']>=.05:row['stage']='review_trajectory'
 return row

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=R/'data/coordination_parse_trials.csv';trials=list(csv.DictReader(inputs.open()));assert len(trials)==60
manifest=json.loads((R/'data/evidence_manifest.json').read_text())
assert sha(R/'scripts/parser_baseline.py')==manifest['frozen_baseline_sha256']
config=dict(source=sha(inputs),script=sha(__file__),parser=manifest['frozen_baseline_sha256'],places=places,weights=sha(weights),confidence=.25,robot=sha(R/'scratch/diagnostic_robot_effort.urdf'),torch=torch.__version__,python=sys.executable,K=K)
config.update(coordinator=bot.meta,protocol=sha(R/'PAIRED_PROTOCOL.md'))
previous=json.loads((R/'data/execution_c2/config.json').read_text())
for key in ('source','parser','places','weights','confidence','robot','K'):
 assert json.loads(json.dumps(config[key]))==previous[key],key
f=D/'config.json';txt=json.dumps(config,indent=2)
if f.exists():assert f.read_text()==txt
else:f.write_text(txt)
rng=random.Random(20261218)
first=['C1L','C2']*30
rng.shuffle(first)
schedule=[dict(t,condition=c) for t,a in zip(trials,first) for c in (a,'C2' if a=='C1L' else 'C1L')]
for j,trial in enumerate(schedule,1):
 out=D/f'{j:03}.json'
 if out.exists():continue
 print(trial['condition'],trial['order'],trial['id'],flush=True)
 try:
  row=execute(out,trial);row.update(end=[clock(),wall()],final=at(target))
  temp=out.with_suffix('.partial')
  temp.write_text(json.dumps(row,allow_nan=False,ensure_ascii=False));temp.replace(out)
  print('completed',out.stem,row['stage'],row['success'],round(row['parser_s'],5),flush=True)
 except Exception as exc:
  out.with_suffix('.invalid').write_text(repr(exc));raise
