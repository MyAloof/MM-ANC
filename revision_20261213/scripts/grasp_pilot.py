"""Contact-dynamics pilot, not a historical episode or a full-stack 2B result."""
from pathlib import Path
import rospy,threading,time,json,csv,numpy as np,sys
from scipy.spatial.transform import Rotation
from gazebo_msgs.srv import SpawnModel,DeleteModel,GetModelState,GetLinkState,GetWorldProperties
from geometry_msgs.msg import Pose
from sensor_msgs.msg import JointState
from xarm_pick_place.srv import TargetPickPose
from moveit_msgs.msg import CollisionObject,PlanningScene
from shape_msgs.msg import SolidPrimitive
from std_srvs.srv import Empty
R=Path(__file__).resolve().parents[2];O=R/'revision_20261213/data'
service=sys.argv[1] if len(sys.argv)>1 else '/arm/pickup'
prefix=sys.argv[2] if len(sys.argv)>2 else ('contact_v2' if service=='/revision/pick' else 'grasp_contact_pilot')
target_local=np.array([.35,0,.4]) if prefix in ['contact_v3','contact_v4_pd'] else np.array([.38,0,.11])
rospy.init_node('grasp_contact_pilot',anonymous=True)
pub=rospy.Publisher('/joint_states',JointState,queue_size=10)
sub=rospy.Subscriber('/chassis/joint_states',JointState,lambda m:pub.publish(m))
get=rospy.ServiceProxy('/gazebo/get_model_state',GetModelState)
link=rospy.ServiceProxy('/gazebo/get_link_state',GetLinkState)
spawn=rospy.ServiceProxy('/gazebo/spawn_sdf_model',SpawnModel)
delete=rospy.ServiceProxy('/gazebo/delete_model',DeleteModel)
time.sleep(2)
root=get('robot','world').pose
q=root.orientation; rot=Rotation.from_quat([q.x,q.y,q.z,q.w])
base=np.array([root.position.x,root.position.y,root.position.z])+rot.apply([0,0,.05])
xyz=base+rot.apply(target_local);print('base',base,'target',xyz,flush=True)
def make(name,size,mass,static,xyz):
    geom=f'<box><size>{size[0]} {size[1]} {size[2]}</size></box>'
    inertia=[mass*(size[1]**2+size[2]**2)/12,mass*(size[0]**2+size[2]**2)/12,mass*(size[0]**2+size[1]**2)/12]
    sdf=f'''<sdf version="1.6"><model name="{name}"><static>{str(static).lower()}</static><link name="body"><inertial><mass>{mass}</mass><inertia><ixx>{inertia[0]}</ixx><iyy>{inertia[1]}</iyy><izz>{inertia[2]}</izz></inertia></inertial><collision name="collision"><geometry>{geom}</geometry><surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision><visual name="visual"><geometry>{geom}</geometry><material><ambient>0.8 0.1 0.1 1</ambient><diffuse>0.8 0.1 0.1 1</diffuse></material></visual></link></model></sdf>'''
    p=Pose();p.position.x,p.position.y,p.position.z=xyz;p.orientation.w=1
    result=spawn(name,sdf,'',p,'world');assert result.success,result.status_message
    return sdf
# Deletion is queued in Gazebo: wait until old entities disappear while physics
# is running, before reusing their names. Otherwise a late deletion can remove
# the newly spawned support and invalidate the entire episode.
rospy.ServiceProxy('/gazebo/unpause_physics',Empty)()
world=rospy.ServiceProxy('/gazebo/get_world_properties',GetWorldProperties)
for name in ['revision_target','revision_pedestal']:
    if name in world().model_names:
        assert delete(name).success
        deadline=time.monotonic()+10
        while name in world().model_names:
            if time.monotonic()>deadline:raise RuntimeError('Entity deletion did not finish: '+name)
            time.sleep(.1)
rospy.ServiceProxy('/gazebo/pause_physics',Empty)()
height=float(xyz[2]-.015)
make('revision_pedestal',[.12,.12,height],1,True,[xyz[0],xyz[1],height/2])
sdf=make('revision_target',[.03,.03,.03],.03,False,xyz)
(O/'pilot_target.sdf').write_text(sdf)
rospy.ServiceProxy('/gazebo/unpause_physics',Empty)()
# The pedestal must also be visible to the planner.
scene_pub=rospy.Publisher('/planning_scene',PlanningScene,queue_size=1,latch=True)
co=CollisionObject();co.id='revision_pedestal';co.header.frame_id='base_link';co.operation=CollisionObject.ADD
prim=SolidPrimitive();prim.type=SolidPrimitive.BOX;prim.dimensions=[.12,.12,height]
pos=Pose();pos.position.x=target_local[0];pos.position.z=height/2-base[2];pos.orientation.w=1
co.primitives=[prim];co.primitive_poses=[pos]
scene=PlanningScene();scene.is_diff=True;scene.world.collision_objects=[co];scene_pub.publish(scene)
time.sleep(2)
observed=get('revision_target','world').pose.position.z
if abs(observed-xyz[2])>.005:raise RuntimeError(f'Invalid scene reset: target z {observed} differs from intended {xyz[2]}')
rows=[];stop=threading.Event()
def sample():
    while not stop.is_set():
        t=rospy.Time.now().to_sec();m=get('revision_target','world');e=link('robot::arm_6_link','world')
        if m.success and e.success:
            p=m.pose;ee=e.link_state.pose
            rows.append([t,time.perf_counter(),p.position.x,p.position.y,p.position.z,p.orientation.x,p.orientation.y,p.orientation.z,p.orientation.w,ee.position.x,ee.position.y,ee.position.z,ee.orientation.x,ee.orientation.y,ee.orientation.z,ee.orientation.w])
        time.sleep(.05)
thread=threading.Thread(target=sample);thread.start()
t0=time.perf_counter();result={}
def call():
    try: result['service_success']=rospy.ServiceProxy(service,TargetPickPose)(*target_local).success
    except Exception as e:result['error']=str(e)
worker=threading.Thread(target=call,daemon=True);worker.start();worker.join(180)
if worker.is_alive():result['infrastructure_timeout']=True
time.sleep(3);stop.set();thread.join(5)
result['elapsed_wall_s']=time.perf_counter()-t0;result['samples']=len(rows)
if rows:
    z=np.array(rows)[:,4];result.update(initial_z=float(z[0]),max_z=float(z.max()),final_z=float(z[-1]),max_lift_m=float(z.max()-z[0]))
with (O/f'{prefix}_trajectory.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['sim_time','wall_time','x','y','z','qx','qy','qz','qw','ee_x','ee_y','ee_z','ee_qx','ee_qy','ee_qz','ee_qw']);w.writerows(rows)
(O/f'{prefix}.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
