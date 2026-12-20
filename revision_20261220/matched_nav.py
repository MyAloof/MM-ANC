"""Equal-deadline control comparison on the project Gazebo robot, run by review_ui."""
from project import *
import json,yaml,random,shlex,time,select,contextlib
import paired,viewport
from rosview import rospy
HERE=Path(__file__).resolve().parent
PARAM=NAV/'config/teb_local_planner_params.yaml'
CONTROL=['TEB100','TEB003','TEB_Open','TEB_P']
DT=.05
LIMIT=320
def schedule(pilot):
 seed=2026122002 if not pilot else 110
 r=random.Random(seed);blocks=[]
 for j in range(1 if pilot else 12):
  length=r.uniform(2.36,2.455);yaw_offset=r.uniform(-.17,.17)
  for site in ('Open','Table'):
   a=r.uniform(-.055,.055) if site=='Open' else math.acos(r.uniform(.635,.825)/length)
   blocks.append(dict(block=site+('%02d'%(j+1)),site=site,goal=[length*math.cos(a),length*math.sin(a),a],initial_heading=a+yaw_offset))
 r.shuffle(blocks)
 return seed,[dict(b,control=c) for b in blocks for c in r.sample(CONTROL,len(CONTROL))]
def reply(p):
 while True:
  if not select.select([p.stdout],[],[],12)[0]:raise TimeoutError("TEB planner did not reply")
  s=p.stdout.readline()
  if not s:raise RuntimeError("TEB process exited")
  if s.startswith('TEB '):return s.split()[1:]
@contextlib.contextmanager
def bridge(S):
 S.note("Compiling ROS Noetic TebOptimalPlanner  /  single trajectory")
 args=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','teb_local_planner'],text=True))
 exe=S.tmp/'teb'
 proc=subprocess.run(['g++','-std=c++17','-O1',str(HERE/'teb_bridge.cpp'),*args,'-o',str(exe)],capture_output=True,text=True)
 if proc.returncode:raise RuntimeError(proc.stderr[-1100:])
 params=yaml.safe_load(PARAM.read_text())
 assert params['TebLocalPlannerROS']['footprint_model']['vertices']==[[.25,.2],[.25,-.2],[-.25,-.2],[-.25,.2]]
 rospy.set_param('/mmanc_control',params)
 with (S.tmp/'teb.log').open('w') as log:
  p=subprocess.Popen([str(exe),*map(str,sum(S.tables.values(),[]))],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,bufsize=1)
  try:
   greeting=reply(p)
   assert greeting[0]=='READY'
   yield p,int(greeting[1])
  finally:
   p.stdin.close()
   try:p.wait(4)
   except subprocess.TimeoutExpired:p.terminate();p.wait(4)
   if p.returncode:print((S.tmp/'teb.log').read_text()[-500:])
def odom(f):
 f.seek(-68*8,2)
 return np.frombuffer(f.read(68*8),dtype=np.float64)[23:26].copy()
def wrap(v):return math.remainder(v,2*math.pi)
def run(S,p,rec,folder):
 folder.mkdir()
 S.reset(0,0.,0.)
 goal=rec['goal'];a=goal[2];c=rec['control'];staged=c in ('TEB_Open','TEB_P')
 destination=[goal[0]-.30*math.cos(a),goal[1]-.30*math.sin(a),a] if staged else goal
 tol=.003 if c=='TEB003' else .10
 S.view.path([[0.,0.],destination[:2],goal[:2]])
 S.step(0,1000,vel=(0.,0.,rec['initial_heading']/2))
 S.step(0,250)
 start=S.st['tick'];assert start==2350
 steps=[];stage='teb';switch=None;stop=None;cause=None;previous=None
 with (S.tmp/'raw').open('rb',buffering=0) as f:
  for j in range(LIMIT):
   xyz=odom(f);x,y,theta=xyz
   dx,dy=goal[0]-x,goal[1]-y;dist=math.hypot(dx,dy)
   vel=ang=0.
   if stage=='teb':
    u=w=0.
    if previous is not None:
     diff=(xyz-previous)/DT
     u=float(diff[0]*math.cos(theta)+diff[1]*math.sin(theta));w=diff[2]
    line=' '.join(map(str,[int(j==0),x,y,theta,u,w,*destination,tol]))
    p.stdin.write(line+'\n');p.stdin.flush()
    state,V,W=reply(p);vel,ang=float(V),float(W)
    if state=='failed':stage='hold';stop=j;cause='planner_failure'
    elif state=='stop':
     if staged:stage='brake';switch=j
     else:stage='hold';stop=j;cause='tolerance'
    else:assert state=='move'
   if stage=='brake' and j-switch>=10:stage='terminal'
   if stage=='terminal':
    if c=='TEB_Open':
     if j-switch<50:vel=.15
     else:stage='hold';stop=j;cause='pulse_end'
    elif dist<.003:stage='hold';stop=j;cause='deadband'
    else:
     vel=min(.15,min(.8,.4+2*dist)*dist)
     ang=max(-.5,min(.5,.8*wrap(math.atan2(dy,dx)-theta)))
   steps.append([j,stage,*map(float,xyz),vel,ang])
   previous=xyz
   S.step(1,25,vel=(vel*math.cos(theta),vel*math.sin(theta),ang))
 S.step(2,500)
 a=np.fromfile(S.tmp/'raw',dtype=np.float64).reshape(-1,68)
 assert len(a)==start+25*LIMIT+500
 np.savez_compressed(folder/'states.npz',rows=a[:,[0,1,2,3,5,6,7,8,23,24,25,34,35,36,49,51,67]])
 err=math.dist(goal[:2],a[-1,2:4])*1000
 r=dict(**rec,handoff_tick=switch,stop_tick=stop,reason=cause or 'deadline',error_mm=err,commands=steps)
 (folder/'trial.json').write_text(json.dumps(r,allow_nan=False))
 S.note(f"{c}   {r['reason']}   |   settled XY: {err:.2f} mm")
def action(S,mode):
 pilot=mode=='pilot';seed,plan=schedule(pilot)
 with bridge(S) as (p,look):
  version=subprocess.check_output(['rosversion','teb_local_planner'],text=True).strip()
  src=paired.source_set()
  for f in [Path(__file__),HERE/'teb_bridge.cpp',PARAM]:src[str(f.relative_to(ROOT))]=sha(f)
  folder=HERE/(('pilot_'+time.strftime('%H%M%S')) if pilot else 'nav')
  folder.mkdir()
  doc=dict(plan=plan,seed=seed,role=mode,world=S.world_hash,sources=src,teb_version=version,lookahead=look,tables=S.tables,
    limits='320 x 50 ms. Brake until 16 s if stopped, then hold 1 s for everyone. stop_tick and handoff_tick use zero-based 50 ms intervals from 4.7 s. Staged controllers brake for 10 intervals after TEB100 at an upstream point. No extra time.',
    commands=['j','phase','odom_x','odom_y','odom_yaw','v','omega'],rows=['tick','phase','world_x','world_y','qx','qy','qz','qw','rail_x','rail_y','turn','vx','vy','w','fixed_contacts','sim_s','other_contacts'],
    primary='Paired final XY difference in mm, TEB_P minus TEB003 (same 3 mm trigger, 16 s common deadline). Two-sided paired sign test. No exclusions or replacements. Other comparisons descriptive.',
    secondary='World XY at common 8, 12 and 16 s, yaw at 17 s, within 10 mm at 17 s, handoff, exit time, contact flags and deadline counts. Pilot blocks excluded.')
  (folder/'design.json').write_text(json.dumps(doc,indent=2))
  for k,v in enumerate(plan,1):
   S.check();S.note(f"{mode}   {k}/{len(plan)}   {v['block']}   {v['control']}")
   if (k-1)%4==0:viewport.look([v['goal'][0]/2,v['goal'][1]/2,.25],[1.25,-1.65,3.8])
   run(S,p,v,folder/('%03d'%k))
  (folder/'COMPLETE').write_text(str(len(plan)))
  S.note(f'Completed {len(plan)} starts  |  {folder.name}')
