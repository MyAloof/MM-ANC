from project import *
import wrist_rgbd as camera,navigate,json,time,importlib
importlib.reload(camera)
importlib.reload(navigate)
def observe(S,obj,folder,meta):
 i=['apple','bottle'].index(obj)
 S.note('Autonomous navigation  /  map_new  /  '+obj)
 x,y=S.tables['table1' if i else 'table2']
 route=navigate.plan(S.tables,[x,y-.73]);meta['route']=route
 S.view.path([[0,0]]+route)
 meta['arrival']=navigate.drive(S,route,1)
 S.note('Inspecting the table with the arm-mounted RGB-D camera')
 q=[0,-.46,0,-.30,0,.22+.14*i]
 S.step(2,1450,q=q)
 rgb,z,stamp=camera.sample(S,q,folder)
 meta.update(stamp=stamp,wrist=S.st['wrist'].tolist(),joints=S.st['q'].tolist())
 S.note('YOLOv8n  /  Gazebo RGB-D frame captured at %.3f s'%stamp)
 meta['boxes']=camera.yolo(S,rgb,DIR/'models/wrist.pt')
 S.note(str(meta['boxes'])[:160])
 return rgb,z,q
def lift(S,obj,pt,q,m):
 ball=obj=='apple'
 dock=(pt[:2]-np.array([0.,.418 if ball else .414])).tolist()
 m['dock']=dock
 S.note('Visual docking  /  wrist target (m) '+str(pt.round(4)))
 S.view.path([S.st['base'][:2].tolist(),dock])
 b=np.array(navigate.drive(S,[dock],3,q))
 m['docked']=b.tolist()
 rel=Rot.from_euler('z',-navigate.yaw(b)).apply(pt-[b[0],b[1],0.])
 # Pitch downward so that the original wrist-camera housing clears the tabletop.
 pitch=.068 if ball else 0.
 rel[2]+= .13-b[2]+.122*math.sin(pitch)
 if ball:rel[:2]+=(.007+.122*(1-math.cos(pitch)))*rel[:2]/np.linalg.norm(rel[:2])
 m['ik']=rel.tolist()
 path=np.array([ik(rel+[0.,0.,h]) for h in np.linspace(.1 if ball else .064,0,91)])
 path[:,5]-=pitch
 if abs(np.diff(path,axis=0)).max()>.01395:raise ValueError('Joint rate infeasible')
 S.note('Approach  /  6-axis xArm')
 S.step(4,2100,q=path[0])
 if max(abs(S.st['q'][:6]-path[0]))>.005:raise ValueError('approach tracking error')
 S.note('Descending to the YOLO + depth target')
 for a in path[1:]:S.step(5,20,q=a)
 S.step(5,150,q=a)
 S.note('Closing both finger joints under torque limits')
 for g in (np.linspace(.69,.36,170) if ball else np.linspace(.69,.30,201))[1:]:S.step(6,6,q=a,grip=g)
 S.step(6,120,q=a,grip=.16)
 S.note('Lifting  /  monitoring contacts')
 for a in path[-2::-1]:S.step(7,20,q=a,grip=.16)
 S.step(7,150,q=a,grip=.16)
 S.note('Holding for 5.0 simulated seconds')
 S.step(8,2501,q=a,grip=.16)
from measure import assess
from fit_wrist import view,fit
import random
APPLE='去桌子那里帮我拿一个苹果'
BOTTLE='去水瓶桌检测瓶子并抓取'
def tasks(mode,cmd):
 if mode!='test':return [dict(command=BOTTLE if mode=='bottle' else cmd,expected='bottle' if mode=='bottle' else None,dx=0.,dy=0.)]
 rng=random.Random(19001220)
 plan=[]
 for obj,s in [('apple',APPLE),('apple','take a apple from the table'),('bottle',BOTTLE),('bottle','take a bottle from the table')]:
  for _ in range(5):plan.append(dict(command=s,expected=obj,dx=rng.uniform(-.033,.033),dy=rng.uniform(-.005,.005)))
 rng.shuffle(plan)
 return plan
def meaning(seq):
 if not isinstance(seq,list) or len(seq) not in (2,3):raise ValueError('This demonstration needs a navigation and detection request.')
 if any(not isinstance(j,dict) or set(j)!={'action','target'} or not isinstance(j['target'],str) for j in seq):raise ValueError('Invalid actions')
 if [a['action'] for a in seq]!=['NAVIGATE','DETECT','PICK'][:len(seq)]:raise ValueError('Unexpected action order')
 v=seq[1]['target'].strip().lower()
 if v not in ['apple','bottle'] or (len(seq)==3 and v!=seq[2]['target'].strip().lower()):raise ValueError('Requested object is not present in scene_objects.')
 area=seq[0]['target'].strip().lower()
 if area not in ('桌子','table',*(['苹果桌','apple table'] if v=='apple' else ['水瓶桌','bottle table'])):raise ValueError('No matching station for this object.')
 return v
def trial(S,record,folder):
 folder.mkdir();m=dict(**record,stage='language',interventions=0)
 start=time.monotonic();active=False
 try:
  seq,reply,toks,stop=S.bot.generate(record['command'])
  m.update(output=seq,raw=reply,tokens=toks,stop=int(stop),parser_s=time.monotonic()-start)
  S.note('Qwen 7B  /  '+reply.replace('\n',' ')[:205])
  obj=meaning(seq);i=['apple','bottle'].index(obj)
  if record['expected'] and (obj!=record['expected'] or len(seq)!=3):raise ValueError('Incorrect plan for the requested command')
  m.update(index=i,object=obj,stage='navigation')
  view(S,i)
  S.reset(i,record['dx'],record['dy']);active=True
  rgb,z,q=observe(S,obj,folder,m)
  m['stage']='detection'
  pt=camera.locate(rgb,z,m['boxes'],obj,np.array(m['wrist']))
  m['pred']=pt.tolist()
  if len(seq)==2:m['stage']='detection_complete'
  else:
   m['stage']='grasp'
   lift(S,obj,pt,q,m)
   m['stage']='hold_end'
 except ValueError as ex:m['error']=str(ex);S.note(str(ex))
 if active:
  a=np.fromfile(S.tmp/'raw',np.float64).reshape(-1,68)
  assert len(a)==S.st['tick']
  packed=np.rint(a*1e7).astype(np.int64).T
  np.savez_compressed(folder/'trace.npz',samples=packed)
  m['result']=assess(packed.T/1e7,m)
  # One recording quantum divided by the time step is 0.00005 rad/s.
  measured=float(np.abs(np.diff(packed[26:34],axis=1)).max())/20000.
  m['result']['max_measured_rad_s']=measured
  if measured>.35005 and m['result']['ok']:
   m['result'].update(ok=False,grade='Fail',phase='velocity_limit')
 else:m['result']=dict(ok=False,grade='Fail',phase=m['stage'])
 m['wall_s']=time.monotonic()-start
 (folder/'trial.json').write_text(json.dumps(m,ensure_ascii=False,indent=2,allow_nan=False))
 r=m['result']
 S.note(f"{r['grade']}  /  {r['phase']}   lift {r.get('min_hold_mm',0):.2f} mm   rotation {r.get('turn_deg',0):.2f} deg    contact {r.get('bilateral',0)}/2501")
 return m
def action(S,mode,cmd):
 if mode=='camera':fit(S);return
 if not (DIR/'models/wrist.pt').is_file():raise ValueError('Run wrist calibration first')
 if S.bot is None:
  S.note('Verifying Qwen2.5-7B-Instruct Q4_0 and initializing GPU kernels')
  import torch
  torch.set_num_threads(2)
  from local_qwen import Coordinator
  S.bot=Coordinator()
  S.bot.generate('请导航到初始点。')
 S.check()
 p=tasks(mode,cmd)
 folder=DIR/'runs'/(time.strftime('%Y%m%d_%H%M%S')+'_'+mode)
 folder.mkdir(parents=True)
 cfg=dict(mode=mode,plan=p,sources=sources(),world=S.world_hash,model=S.bot.meta,python=sys.executable)
 (folder/'design.json').write_text(json.dumps(cfg,indent=2,ensure_ascii=False))
 complete=secure=0
 for k,r in enumerate(p,1):
  S.check();S.note(f"{k:02} / {len(p):02}   "+r['command'])
  m=trial(S,r,folder/('%03d'%k))
  complete+=int(m['result']['ok']);secure+=int(m['result']['grade']=='Secure')
  S.note(f'{folder.name}  |  complete {complete}/{k}    secure {secure}/{k}')
  if len(p)>1:time.sleep(1.)
 (folder/'COMPLETE').write_text(str(len(p)))
