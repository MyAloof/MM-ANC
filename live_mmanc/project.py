"""Construct a transient Gazebo world from the project's actual launch inputs."""
import os,sys,math,subprocess,hashlib,copy,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as Rot
DIR=Path(__file__).resolve().parent
ROOT=DIR.parent
SRC=ROOT/'src'
NAV=SRC/'nav_demo'
MAP=SRC/'map_1/worlds/map_1.world'
ARM=NAV/'urdf/gazebo_xarm.urdf.xacro'
SCENE=NAV/'urdf/scene_objects.urdf.xacro'
MESH=SRC/'xarm_description/meshes'
ROOM=SRC/'map_1/meshes/base_link.STL'
sys.path[:0]=[str(ROOT/'revision_20261218/scripts'),str(ROOT/'revision_20261213/scripts')]
import world,pads
world.box=pads.modified
from world import fmt
from kinematics import ik
def expand(path):
 return subprocess.check_output(['/opt/ros/noetic/bin/xacro',str(path)],text=True)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def sources():
 return {str(p.relative_to(ROOT)):sha(p) for p in [MAP,ROOM,ARM,SCENE,world.URDF,NAV/'maps/map_new.pgm',NAV/'maps/map_new.yaml',*sorted(MESH.glob('*.STL')),ROOT/'revision_20261218/scripts/world.py',ROOT/'revision_20261218/scripts/pads.py',ROOT/'revision_20261213/scripts/local_qwen.py',ROOT/'revision_20261213/data/system_prompt.txt',DIR/'project.py',DIR/'station.py',DIR/'motion.cc',DIR/'driver.py',DIR/'kinematics.py',DIR/'wrist_rgbd.py',DIR/'navigate.py',DIR/'desktop.py',DIR/'rosview.py',DIR/'project.rviz',DIR/'measure.py',DIR/'fit_wrist.py',DIR/'models/wrist.pt',SRC/'yolo_detection/scripts/yolo_detector.py',world.WEIGHTS]}
def vec(node,key='xyz'):
 if node is None:return np.zeros(3)
 return np.fromstring(node.get(key,'0 0 0'),sep=' ')
def pose(p,r=None):return fmt(p)+' '+('0 0 0' if r is None else fmt(r.as_euler('xyz')))
def tag(node,k,text):ET.SubElement(node,k).text=str(text)
def material(v,c):
 mat=ET.SubElement(v,'material')
 tag(mat,'ambient',fmt([*np.array(c)*.78,1]))
 tag(mat,'diffuse',fmt([*c,1]));tag(mat,'specular','0.12 0.12 0.12 1')
def geo(node):
 g=next(iter(node.find('geometry')))
 if g.tag=='mesh':
  path=g.get('filename').replace('package://xarm_description/',str(SRC/'xarm_description')+'/')
  if not Path(path).is_file():raise FileNotFoundError(path)
  return f'<mesh><uri>{Path(path).as_uri()}</uri></mesh>'
 return '<'+g.tag+'>'+''.join(f'<{k}>{v}</{k}>' for k,v in g.attrib.items())+'</'+g.tag+'>'
def transforms(root,base):
 ans={base:(np.zeros(3),Rot.identity())}
 def link(name):
  if name not in ans:
   j=root.find(f'./joint/child[@link="{name}"]/..')
   p,r=link(j.find('parent').get('link'));o=j.find('origin')
   ans[name]=(p+r.apply(vec(o)),r*Rot.from_euler('xyz',vec(o,'rpy')))
  return ans[name]
 for node in root.findall('link'):link(node.get('name'))
 return ans
def add_visual(parent,name,p,r,g,c):
 v=ET.SubElement(parent,'visual',name=name);tag(v,'pose',pose(p,r))
 v.append(ET.fromstring('<geometry>'+g+'</geometry>'));material(v,c)
def add_contact(parent,name,p,r,g):
 parent.append(ET.fromstring(f'<collision name="{name}"><pose>{pose(p,r)}</pose>'+world.surface(g)+'</collision>'))
def model(w,name,static=False):
 m=ET.SubElement(w,'model',name=name);tag(m,'static',str(static).lower());return m
def scene(w,tree,dx=0.,dy=0.):
 tf=transforms(tree,'objects_world_link')
 tables={n:tf[n+'_center'][0][:2].tolist() for n in ('table1','table2')}
 parts=[]
 for node in tree.findall('link'):
  name=node.get('name');v=node.find('visual')
  if v is None:continue
  o=v.find('origin');p,r=tf[name];p=p+r.apply(vec(o));g=geo(v)
  color=tree.find('./material[@name="'+v.find('material').get('name')+'"]/color')
  c=vec(color,'rgba')[:3]
  if name in ('apple_link','bottle_link'):
   n=name.split('_')[0];isball=n=='apple'
   p=p+[dx,dy,.0003];m=.030 if isball else .051
   rad=float(v.find('geometry')[0].get('radius'));h=.08 if isball else float(v.find('geometry')[0].get('length'))
   inertia=.4*m*rad**2 if isball else m*(3*rad**2+h**2)/12
   part=ET.fromstring(world.link(name,p,r,m,inertia))
   if not isball:part.find('inertial/inertia/izz').text=str(m*rad**2/2)
   model(w,n).append(part);pos=np.zeros(3)
  else:
   n=name;part=ET.SubElement(model(w,n,True),'link',name=name);pos=p
  add_visual(part,'visual',pos,r,g,c);add_contact(part,'contact',pos,r,geo(node.find('collision')))
  parts.append((n,p.tolist(),g,c.tolist()))
 return tables,parts
def robot(w,tree):
 # Retain the exact URDF link transforms and meshes. Planar velocity drives
 # replace competing ROS controllers. The original Xacro also drives a planar base.
 tf=transforms(tree,'dummy_link')
 rob=ET.fromstring(world.world(.73,2.9,0.)).find('world/model[@name="robot"]')
 w.append(rob)
 for j in ['rail_x','rail_y','turn']:
  l=rob.find(f'joint[@name="{j}"]/axis/limit')
  l.find('lower').text='-26';l.find('upper').text='26'
 b=rob.find('link[@name="base_link"]');b.remove(b.find('collision'))
 for node in tree.findall('link'):
  name=node.get('name')
  if not node.findall('visual'):continue
  host=name if name.startswith(('arm_','gripper_')) else ('arm_6_link' if name=='camera_link' else 'base_link')
  parent=rob.find(f'link[@name="{host}"]')
  hp,hr=tf[host];lp,lr=tf[name]
  for v in node.findall('visual'):
   o=v.find('origin');p=hr.inv().apply(lp-hp+lr.apply(vec(o)));r=hr.inv()*lr*Rot.from_euler('xyz',vec(o,'rpy'))
   c=vec(v.find('material/color'),'rgba')[:3] if v.find('material/color') is not None else [.2,.28,.34]
   if name.startswith('wheel'):c=[.10,.13,.16]
   if name=='chassis_link':c=[.16,.33,.48]
   if name.startswith('arm_'):c=[.91,.93,.96] if name not in ('arm_1_link','arm_4_link','arm_6_link') else [.17,.37,.57]
   add_visual(parent,name+'_visual',p,r,geo(v),c)
  if host==name and name!='base_link':continue
  for col in node.findall('collision'):
   if name.startswith('wheel'):continue
   o=col.find('origin');p=hr.inv().apply(lp-hp+lr.apply(vec(o)));r=hr.inv()*lr*Rot.from_euler('xyz',vec(o,'rpy'))
   add_contact(parent,name+'_contact',p,r,geo(col))
  if name=='camera_link':
   cam=copy.deepcopy(tree.find('gazebo[@reference="camera_link"]/sensor'))
   tag(cam,'pose',pose(hr.inv().apply(lp-hp),hr.inv()*lr));tag(cam,'always_on','true')
   cam.find('update_rate').text='8'
   parent.append(cam)
def build(tmp,focus='apple',dx=0.,dy=0.):
 raw=expand(ARM);obj=expand(SCENE)
 tree=ET.parse(MAP);w=tree.find('world')
 for q in w.findall('plugin'):w.remove(q)
 # Avoid rendering the coincident ground plane on top of the actual STL floor.
 plane=next(x for x in w.findall('include') if x.findtext('uri')=='model://ground_plane')
 w.remove(plane);ground=ET.parse('/usr/share/gazebo-11/models/ground_plane/model.sdf').find('model')
 ground.find('link').remove(ground.find('link/visual'));w.append(ground)
 # The source's <scale> is outside <mesh> and ignored by sdformat. Mesh is in metres.
 for k in ('visual','collision'):
  b=w.find('model/link/'+k);s=b.find('scale')
  if s is not None:b.remove(s)
  b.find('geometry/mesh/uri').text=ROOM.as_uri()
 material(w.find('model/link/visual'),[.78,.81,.84])
 physics=ET.fromstring(world.world(.73,2.9,0.)).find('world/physics')
 physics.find('real_time_update_rate').text='0'
 w.append(physics)
 w.append(ET.fromstring('<scene><ambient>.62 .62 .62 1</ambient><background>.74 .81 .91 1</background><shadows>false</shadows><grid>false</grid></scene>'))
 tables,parts=scene(w,ET.fromstring(obj),dx,dy)
 robot(w,ET.fromstring(raw))
 x,y=tables['table2' if focus=='apple' else 'table1']
 gui=ET.SubElement(w,'gui');cam=ET.SubElement(gui,'camera',name='user_camera')
 tag(cam,'pose',fmt([x+1.03,y-1.12,1.025,0.,.43,2.46]))
 tag(cam,'view_controller','orbit')
 ET.SubElement(w,'plugin',filename=str(tmp/'motion.so'),name='mmanc_motion')
 path=tmp/'map_1.world';tree.write(path,encoding='utf-8')
 return path,raw,tables,parts

