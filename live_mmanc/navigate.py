"""A* on the project's map_new.pgm and closed-loop docking from Gazebo odometry."""
import heapq,math
import cv2,numpy as np,yaml
from project import NAV,Rot
def yaw(b):return float(Rot.from_quat(b[3:]).as_euler('xyz')[2])
def wrap(a):return math.atan2(math.sin(a),math.cos(a))
def plan(tables,goal):
 grid=yaml.safe_load((NAV/'maps/map_new.yaml').read_text())
 img=cv2.imread(str(NAV/'maps'/grid['image']),0)
 resolution=grid['resolution'];off=np.array(grid['origin'][:2])
 def cell(v):return tuple(np.rint((np.array(v[:2])-off)/resolution).astype(int))
 def point(i):return (off+np.array(i)*resolution).tolist()
 mask=(np.flipud(img).T<215).astype(np.uint8)
 for p in tables.values():
  x,y=cell(p);mask[x-6:x+7,y-6:y+7]=1
 clear=cv2.distanceTransform(1-mask,cv2.DIST_L2,5)*resolution
 def safe(v):return 0<=v[0]<len(mask) and 0<=v[1]<mask.shape[1] and clear[v]>.345
 a=cell([0,0]);b=cell(goal)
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
  return clear[samples[:,0],samples[:,1]].min()>.345
 while i<len(pts)-1:
  j=len(pts)-1
  while j>i and not free(pts[i],pts[j]):j-=1
  if j<=i:raise RuntimeError('path gap')
  out.append(point(pts[j]));i=j
 out[-1]=list(goal)
 return out
def drive(S,route,phase,q=(0.,)*6):
 precise=phase==3
 for j,(x,y) in enumerate(route):
  linear=angular=0.
  for _ in range(480):
   b=S.st['base'];dx=x-b[0];dy=y-b[1];d=math.hypot(dx,dy);a=yaw(b)
   if d<((.0013 if precise else .005) if j==len(route)-1 else .025):break
   e=wrap(math.atan2(dy,dx)-a)
   speed=min(.18 if precise else .51,d*2)*math.cos(e)**6 if abs(e)<.7 else 0.
   # At 80 ms per update limit acceleration during fine docking, when the
   # arm is extended and inertial loading otherwise moves the open fingers.
   if precise:
    linear+=float(np.clip(speed-linear,-.042,.03))
    angular+=float(np.clip(np.clip(2.8*e,-.60,.60)-angular,-.10,.10))
   else:
    linear=speed;angular=np.clip(2.8*e,-1.3,1.3)
   S.step(phase,40,[linear*math.cos(a),linear*math.sin(a),angular],q)
  else:raise ValueError('Waypoint timeout')
  S.step(phase,60,q=q)
 angular=0.
 for _ in range(120):
  e=wrap(math.pi/2-yaw(S.st['base']))
  if abs(e)<.002:break
  goal=np.clip(3*e,-.60,.60)
  angular+=float(np.clip(goal-angular,-.10,.10))
  S.step(phase,40,[0.,0.,angular],q)
 S.step(phase,100,q=q)
 b=S.st['base']
 if math.dist(b[:2],route[-1])>(.004 if precise else .011) or abs(wrap(math.pi/2-yaw(b)))>.005:raise ValueError('arrival failed')
 return b.tolist()

