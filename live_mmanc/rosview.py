"""Publish actual Gazebo joint values, odometry, and project scene to RViz."""
from project import *
import rospy,threading,time
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import JointState,Image
from visualization_msgs.msg import Marker,MarkerArray
from geometry_msgs.msg import TransformStamped,PoseStamped
from nav_msgs.msg import Path as RosPath
def stamped(p,r):
 t=TransformStamped();t.transform.translation.x,t.transform.translation.y,t.transform.translation.z=p
 q=t.transform.rotation;q.x,q.y,q.z,q.w=r
 return t
def setpose(m,p,r=[0,0,0,1]):
 m.pose.position.x,m.pose.position.y,m.pose.position.z=p
 q=m.pose.orientation;q.x,q.y,q.z,q.w=r
def mark(k,p,c,shape,dim):
 m=Marker();m.ns='project';m.id=k;m.type=shape;m.header.frame_id='map'
 setpose(m,p);m.color.r,m.color.g,m.color.b=c;m.color.a=1.
 m.scale.x,m.scale.y,m.scale.z=dim
 return m
class View:
 def __init__(self,raw,parts):
  rospy.init_node('mmanc_3d',disable_signals=True)
  tree=ET.fromstring(raw)
  for link in tree.findall('link'):
   for v in link.findall('visual'):
    if v.find('material') is None:
     name=link.get('name')
     c='.10 .13 .16 1' if name.startswith('wheel') else '.16 .33 .48 1'
     ET.SubElement(ET.SubElement(v,'material',name='sim_'+name),'color',rgba=c)
  rospy.set_param('/robot_description',ET.tostring(tree,encoding='unicode'))
  self.tf=rospy.Publisher('/tf',TFMessage,queue_size=4)
  self.scene=rospy.Publisher('/mmanc/scene',MarkerArray,queue_size=2,latch=True)
  self.plan=rospy.Publisher('/mmanc/plan',RosPath,queue_size=1,latch=True)
  self.joints=rospy.Publisher('/joint_states',JointState,queue_size=1)
  self.cam={};self.subscribers=[]
  for key,name in [('rgb','/end_camera/image_raw'),('z','/end_camera/depth/image_raw')]:
   self.subscribers.append(rospy.Subscriber(name,Image,lambda m,k=key:self.cam.update({k:m}),queue_size=1,buff_size=2**23))
  self.graph=[]
  for j in ET.fromstring(raw).findall('joint'):
   o=j.find('origin')
   self.graph.append((j.get('name'),j.find('parent').get('link'),j.find('child').get('link'),vec(o),Rot.from_euler('xyz',vec(o,'rpy')),vec(j.find('axis'))))
  self.markers=[mark(0,[0,-1.2,-.08],[.45,.56,.69],Marker.MESH_RESOURCE,[1.,1.,1.])]
  self.markers[0].mesh_resource='package://map_1/meshes/base_link.STL'
  self.bodies=[]
  for n,p,g,c in parts:
   node=ET.fromstring(g)
   if node.tag=='box':shape=Marker.CUBE;dim=np.fromstring(node.findtext('size'),sep=' ')
   else:
    d=float(node.findtext('radius'))*2
    shape=Marker.CYLINDER if node.tag=='cylinder' else Marker.SPHERE
    dim=[d,d,d if shape==Marker.SPHERE else float(node.findtext('length'))]
   m=mark(len(self.markers),p,c,shape,dim);self.markers.append(m)
   if n in ['apple','bottle']:self.bodies.append((m,['apple','bottle'].index(n)))
  self.state=None;self.frames=0;self.end=threading.Event()
  self.thread=threading.Thread(target=self.refresh,daemon=True);self.thread.start()
 def refresh(self):
  while not self.end.wait(.04) and not rospy.is_shutdown():
   st=self.state
   if st is None:continue
   now=rospy.Time.now();b=st['base'];q=st['q'];vals=dict(zip((n+'_joint' for n in world.NAMES),q))
   tr=stamped(b[:3]-[0,0,.05],b[3:]);tr.header.frame_id='map';tr.child_frame_id='dummy_link';frames=[tr]
   for name,parent,child,p,r,a in self.graph:
    tr=stamped(p,(r*Rot.from_rotvec(a*vals.get(name,0.))).as_quat())
    tr.header.frame_id=parent;tr.child_frame_id=child;frames.append(tr)
   for t in frames:t.header.stamp=now
   self.tf.publish(TFMessage(frames))
   js=JointState();js.header.stamp=now;js.name=list(vals);js.position=list(q);self.joints.publish(js)
   for m,i in self.bodies:
    v=st['objects'][i];setpose(m,v[:3],v[3:])
   self.scene.publish(MarkerArray(self.markers));self.frames+=1
 def path(self,route):
  msg=RosPath();msg.header.frame_id='map';msg.header.stamp=rospy.Time.now()
  for x,y in route:
   s=PoseStamped();s.header=msg.header;setpose(s,[x,y,.012]);msg.poses.append(s)
  self.plan.publish(msg)
 def close(self):
  self.end.set();self.thread.join(1);rospy.signal_shutdown('window closed')

