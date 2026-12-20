"""A* on the project's map_new.pgm and closed-loop docking from Gazebo odometry."""
import heapq,math
import cv2,numpy as np,yaml
from project import NAV,Rot,ROOM,MAP,ET
def yaw(b):return float(Rot.from_quat(b[3:]).as_euler('xyz')[2])
def wrap(a):return math.atan2(math.sin(a),math.cos(a))
def plan(tables,start,goal,padding=.60):
 grid=yaml.safe_load((NAV/'maps/map_new.yaml').read_text())
 img=cv2.imread(str(NAV/'maps'/grid['image']),0)
 resolution=grid['resolution'];off=np.array(grid['origin'][:2])
 def cell(v):return tuple(np.rint((np.array(v[:2])-off)/resolution).astype(int))
 def point(i):return (off+np.array(i)*resolution).tolist()
 mask=(np.flipud(img).T<215).astype(np.uint8,order="C")
 # Incorporate the wall-top triangles of the actual world. The legacy
 # occupancy bitmap misses the south-west corner of the internal wall.
 triangles=np.fromfile(ROOM,dtype=[('n','f4',3),('v','f4',(3,3)),('extra','u2')],offset=84)['v']
 origin=np.fromstring(ET.parse(MAP).findtext('world/model/link/pose'),sep=' ')
 assert not np.any(origin[3:])
 for tri in triangles+origin[:3]:
  if tri[:,2].min()>1.:
   poly=np.rint((tri[:,:2]-off)/resolution).astype(np.int32)
   cv2.fillConvexPoly(mask,np.ascontiguousarray(poly[:,::-1]),1)
 for p in tables.values():
  x,y=cell(p);mask[x-6:x+7,y-6:y+7]=1
 clear=cv2.distanceTransform(1-mask,cv2.DIST_L2,5)*resolution
 def safe(v):return 0<=v[0]<len(mask) and 0<=v[1]<mask.shape[1] and clear[v]>padding
 a=cell(start);b=cell(goal)
 if not safe(b) or not safe(a):raise ValueError(f'occupied waypoint {a} {b}, clearance {clear[a]} {clear[b]}')
 heap=[(0.,a)];dist={a:0};parent={};done=set()
 while heap:
  _,v=heapq.heappop(heap)
  if v in done:continue
  if v==b:break
  done.add(v)
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
   k=(v[0]+dx,v[1]+dy);cost=dist[v]+math.hypot(dx,dy)
   if cost>=dist.get(k,float('inf')) or not safe(k):continue
   if dx*dy and not (safe((v[0],k[1])) and safe((k[0],v[1]))):continue
   parent[k]=v;dist[k]=cost;heapq.heappush(heap,(cost+math.dist(k,b),k))
 if b not in parent:raise ValueError('no route')
 pts=[b]
 while b!=a:b=parent[b];pts.append(b)
 pts.reverse();out=[];i=0
 def free(v,z):
  samples=np.rint(np.linspace(v,z,int(math.dist(v,z)*3)+2)).astype(int)
  return clear[samples[:,0],samples[:,1]].min()>padding
 while i<len(pts)-1:
  j=len(pts)-1
  while j>i and not free(pts[i],pts[j]):j-=1
  if j<=i:raise RuntimeError('path gap')
  out.append(point(pts[j]));i=j
 out[-1]=list(goal)
 return out
def rise(v,target,inc):
 return v+float(np.clip(target-v,-inc,inc))
class Travel:
 def __init__(self,S,phase,q,g):
  self.S,self.phase,self.q,self.g=S,phase,q,g
 def step(self,v=0.,omega=0.,n=40):
  theta=yaw(self.S.st['base'])
  self.S.step(self.phase,n,[v*math.cos(theta),v*math.sin(theta),omega],self.q,self.g)
 def face(self,theta):
  omega=0.
  for _ in range(210):
   e=wrap(theta-yaw(self.S.st['base']))
   if abs(e)<.001 and abs(omega)<.007:break
   cmd=math.copysign(min(.64,2.45*abs(e),math.sqrt(1.0*abs(e))),e)
   omega=rise(omega,cmd,.049)
   self.step(omega=omega)
  else:raise ValueError('turn did not converge')
  self.step(n=48)
 def line(self,target,reverse=False,slow=False,mid=None):
  b=self.S.st['base'];p=np.array(target)
  direction=p-b[:2];start=float(np.linalg.norm(direction))
  if start<.0009:return
  sign=-1 if reverse else 1
  phi=math.atan2(sign*direction[1],sign*direction[0])
  if abs(wrap(phi-yaw(b)))>.001:self.face(phi)
  speed=0.;omega=0.;steps=0
  for _ in range(750):
   b=self.S.st['base'];delta=p-b[:2];dist=float(np.linalg.norm(delta))
   if dist<.0011:break
   if dist<.55*start and mid is not None:mid();mid=None
   e=wrap(math.atan2(sign*delta[1],sign*delta[0])-yaw(b))
   if abs(e)>.9 and dist>.002:raise ValueError('unexpected tracking deviation')
   target_speed=min(.215 if slow else .53,1.9*dist,math.sqrt(.51*dist))
   speed=rise(speed,target_speed,.026)
   omega=rise(omega,np.clip(e*2.6,-.3,.3),.07)
   self.step(sign*speed,omega);steps+=1
  else:raise ValueError('drive timeout')
  self.step(n=80)
  if math.dist(p,self.S.st['base'][:2])>.003:raise ValueError('waypoint error')
 def along(self,goal,mid=None):
  start=self.S.st['base'][:2].tolist()
  pts=plan(self.S.tables,start,goal,.605 if self.phase==10 else .435)
  self.S.view.path([start]+pts)
  longest=int(np.argmax([math.dist(a,b) for a,b in zip([start]+pts,pts)]))
  for j,p in enumerate(pts):self.line(p,mid=mid if j==longest else None)
  return [start]+pts
 def back(self,distance):
  b=self.S.st['base'];a=yaw(b);end=b[:2]-distance*np.array([math.cos(a),math.sin(a)])
  self.S.view.path([b[:2],end])
  self.line(end,reverse=True,slow=True)
