"""Build an isolated Gazebo world from the MM-ANC serial chain."""
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation as Rot
ROOT=Path(__file__).resolve().parents[2]
URDF=ROOT/'src/nav_demo/urdf/gazebo_arm.urdf.xacro'
WEIGHTS=ROOT/'src/yolo_detection/yolov8n.pt'
xml=ET.parse(URDF)
NAMES=['arm_'+str(i) for i in range(1,7)]+['gripper_1','gripper_2']
def numbers(a):return np.fromstring(a,sep=' ')
def fmt(v):return ' '.join(f'{x:.12g}' for x in v)
def params(name):
    j=xml.find(f'.//joint[@name="{name}_joint"]')
    o=j.find('origin'); l=j.find('limit')
    return numbers(o.get('xyz')),Rot.from_euler('xyz',numbers(o.get('rpy'))),j.find('parent').get('link'),float(l.get('lower').replace("${M_PI_2}","1.570796")),float(l.get('upper').replace("${M_PI_2}","1.570796"))
chain=[params(n) for n in NAMES]
def fk(q):
    p=np.array([0.,0.,.13]);r=Rot.identity()
    for (a,b,*_),s in zip(chain,q[:6]):
        p=p+r.apply(a);r=r*b*Rot.from_rotvec([0,0,s])
    return p,r

def surface(g,mu=0.9):
    return f'<geometry>{g}</geometry><surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2><slip1>0.0000001</slip1><slip2>0.0000001</slip2></ode></friction><contact><ode><kp>200000</kp><kd>20</kd><max_vel>0.1</max_vel><min_depth>0</min_depth></ode></contact></surface>'
def box(i,c,size,yaw=0):
    return f'<collision name="piece{i}"><pose>{fmt(c)} 0 0 {yaw}</pose>'+surface(f'<box><size>{fmt(size)}</size></box>')+'</collision>'
def fingers():
    # Piecewise approximation of the inner contour of the two mirrored finger STLs (mm).
    pts=np.array([(0,-10),(16,-7),(29,0),(45,6),(56,6),(60,5.96),(88,-6.23),(95,-11.6)])*.001
    s=''
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        d=b-a;e=np.linalg.norm(d)
        c=.5*(a+b)+.004*np.array([-d[1],d[0]])/e
        s+=box(i,[*c,0],[e,.008,.058],np.arctan2(d[1],d[0]))
    return s
def link(name,p,rot,m,I,col='',com=(0,0,0)):
    return f'<link name="{name}"><pose>{fmt(p)} {fmt(rot.as_euler("xyz"))}</pose><inertial><mass>{m}</mass><pose>{fmt(com)} 0 0 0</pose><inertia><ixx>{I}</ixx><iyy>{I}</iyy><izz>{I}</izz></inertia></inertial>{col}</link>'
def joint(name,kind,parent,child,axis,lo,hi):
    return f'<joint name="{name}" type="{kind}"><parent>{parent}</parent><child>{child}</child><axis><xyz>{axis}</xyz><limit><lower>{lo}</lower><upper>{hi}</upper></limit></axis></joint>'
def world(x,y,yaw,height=.38):
    s="""<sdf version="1.6"><world name="bench"><gravity>0 0 -9.81</gravity>
    <physics type="ode"><max_step_size>0.002</max_step_size><real_time_update_rate>0</real_time_update_rate>
    <ode><solver><type>world</type><iters>100</iters></solver><constraints><cfm>0.000001</cfm><erp>0.2</erp></constraints></ode></physics>"""
    s+=f'<model name="table"><static>true</static><link name="stand"><pose>{x} {y} {height/2} 0 0 0</pose>'+box(0,[0,0,0],[.16,.16,height])+'</link></model>'
    s+='<model name="sphere">'+link('ball',[x,y,height+.041],Rot.identity(),.03,.0000192,'<collision name="free">'+surface('<sphere><radius>0.04</radius></sphere>')+'</collision>')+'</model>'
    s+='<model name="robot"><self_collide>false</self_collide>'
    for a,axis,parent in [('x','1 0 0','world'),('y','0 1 0','x')]:
        s+=link(a,[0,0,.08],Rot.identity(),1,.1)+joint('rail_'+a,'prismatic',parent,a,axis,-1.,1.)
    p=np.array([0.,0.,.13]);r=Rot.from_euler('z',yaw)
    s+=link('base_link',p,r,100,.5,box(0,[0,0,-.05],[.5,.32,.10]))+joint('turn','revolute','y','base_link','0 0 1',-3,3)
    wrist=None
    for i,(n,(a,b,parent,lo,hi)) in enumerate(zip(NAMES,chain)):
        if i>=6:p,r=wrist
        p=p+r.apply(a);r=r*b
        if i==5:wrist=(p,r)
        com=numbers(xml.find(f'.//link[@name="{n}_link"]/inertial/origin').get('xyz'))
        if i>=6:col=fingers()
        else:
            mesh=ROOT/f'src/xarm_description/meshes/{n}_link.STL'
            col='<collision name="mesh">'+surface(f'<mesh><uri>{mesh.as_uri()}</uri></mesh>')+'</collision>'
        s+=link(n+'_link',p,r,.5 if i<6 else .08,.001 if i<6 else .00005,col,com)
        s+=joint(n+'_joint','revolute',parent,n+'_link','0 0 1',lo,hi)
    return s+'</model></world></sdf>'
