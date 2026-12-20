from project import *
import driver as pickup,haul,viewport,time,importlib,json,navigate,random
from measure import assess,drift
for lib in (haul,viewport):importlib.reload(lib)
BASE=DIR/'delivery_runs'
def start(S):
 if S.bot is None:
  S.note('Qwen2.5-7B  |  loading verified local GPU weights')
  import torch
  from local_qwen import Coordinator
  torch.set_num_threads(2)
  S.bot=Coordinator();S.bot.generate('请导航到初始点。')
def path_for(m,clearance=0.):
 ball=m['index']==0
 rel=np.array(m['ik'])
 qs=np.array([ik(rel+[0.,0.,h]) for h in np.linspace(.1 if ball else .064,clearance,91)])
 if ball:qs[:,5]-=.068
 if np.max(np.abs(np.diff(qs,axis=0)))>.01398:raise ValueError('delivery trajectory infeasible')
 return qs
def transport(S,m,folder,shots):
 i=m['index'];flip=1 if i==0 else -1
 target=np.array(m['destination']);src=np.array(m['docked']);pt=np.array(m['pred'])
 top=path_for(m)[0]
 if shots:
  focus=pt+[0.,-.042,.082 if not i else .058]
  viewport.shot(S,folder,'grip_side',focus,[-.58,-.18,.11])
  viewport.shot(S,folder,'grip_oblique',focus,[-.38,.44,.25])
  viewport.shot(S,folder,'grip_overhead',focus,[.20,.27,.58])
  viewport.shot(S,folder,'grip_rviz')
 S.note('Holding target  |  clear the source table before any turn')
 haul.Travel(S,9,top,.400).back(.60)
 # Infer the loaded offset from odometry and the original wrist estimate.
 # No object poses from the simulator are read by the motion planner.
 angle=-math.pi/2
 reach=Rot.from_euler('z',angle-navigate.yaw(src)).apply(pt-[*src[:2],0.])[:2]
 parking=target-reach
 first=parking+[0.,.67]
 m.update(place_base=parking.tolist(),approach=first.tolist())
 S.note('Loaded A* route  |  destination %+.3f, %+.3f m'%tuple(target))
 viewport.look([-2.4,4.45,.35],[1.5,-4.7,9.6])
 def midpoint():
  if shots:
   b=S.st['base']
   viewport.shot(S,folder,'navigation_map',[-2.45,4.8,0.],[1.5,-4.1,10.4])
   viewport.shot(S,folder,'navigation_rviz')
   viewport.shot(S,folder,'navigation_carry',[*b[:2],.35],[-1.06*flip,-1.1,.70])
 travel=haul.Travel(S,10,top,.400)
 m['carry_route']=travel.along(first,midpoint)
 viewport.look([*target,.45],[-1.15,1.0,.64])
 S.note('Destination approach  |  carrying under finger contact')
 dock=haul.Travel(S,11,top,.400);S.view.path([first,parking])
 dock.line(parking,slow=True);dock.face(angle)
 b=S.st['base'];m['placed_base']=b.tolist()
 # Start opening with the object just above the surface. The finger motors
 # release the load as gravity establishes support.
 extra=.00065+src[2]-b[2]
 qs=path_for(m,extra)
 S.note('Lowering  |  transfer to table support')
 for a in qs[1:]:S.step(12,20,q=a,grip=.400)
 S.step(12,160,q=a,grip=.400)
 S.note('Opening gripper and waiting for settling')
 S.step(13,740,q=a,grip=.69)
 if shots:
  viewport.shot(S,folder,'release', [*target,.55 if not i else .60],[.52,.33,.225])
 for a in qs[-2::-1]:S.step(14,20,q=a,grip=.69)
 S.step(14,150,q=a)
 S.note('Backing away  |  restoring arm joints')
 haul.Travel(S,15,top,.69).back(.61)
 S.step(16,2850)
 if shots:
  center=[*target,.525 if not i else .572]
  viewport.shot(S,folder,'place_close',center,[.52,.44,.245])
  viewport.shot(S,folder,'place_table',[target[0]-.35*m['offset'],target[1]-.125,.47],[-.68,.68,.62])
  viewport.shot(S,folder,'place_top',[target[0]-.7*m['offset'],target[1]-.13,.49],[.15,.32,.97])
  viewport.shot(S,folder,'place_retreat',[*target,.43],[1.33,1.20,1.02])
 S.note('Return A* route  |  restore start position, yaw and joints')
 viewport.look([*m['initial_base'][:2],.40],[1.40,-1.3,.72])
 home=haul.Travel(S,17,[0.]*6,.69)
 m['home_route']=home.along(m['initial_base'][:2]);home.face(navigate.yaw(m['initial_base']))
 S.step(18,1501)
 if shots:viewport.shot(S,folder,'home', [0.,0.,.44],[.91,-.93,.45])
 m['stage']='returned'
def validate(a,m):
 if m['stage']!='returned':return dict(ok=False,phase=m['stage'])
 fold=a[a[:,1]<=8]
 r=assess(fold,dict(m,stage='hold_end'))
 r['grasp_ok']=r['ok'] and r['grade']=='Secure'
 h=a[np.isin(a[:,1],[9,10,11])]
 u=a[(a[:,1]>=7)&(a[:,1]<=11)]
 release=a[a[:,1]>=15];end=a[a[:,1]==18]
 d,angle=drift(u)
 b=a[1099];z=b[11]
 e=np.linalg.norm(release[:,9:11]-m['destination'],axis=1)*1000
 peak=np.abs(np.diff(a[:,26:34],axis=0)).max()/.002
 v=Rot.from_quat(release[:,12:16]).apply([0.,0.,1.])
 v2=Rot.from_quat(b[12:16]).apply([0.,0.,1.])
 orient=float(np.max(np.degrees(np.arccos(np.clip(v@v2,-1,1)))))
 r.update(ticks=len(a),sim_s=float(a[-1,51]),speed_peak_rad_s=float(peak),collision=int(a[:,[49,67]].sum()),other_shift_mm=float(np.max(np.linalg.norm(a[1100:,53:56]-b[53:56],axis=1))*1000),
  carry_distance_m=float(np.linalg.norm(np.diff(h[:,2:4],axis=0),axis=1).sum()),carry_rise_mm=float((h[:,11].min()-z)*1000),
  carry_contact_loss=int(np.any(h[:,45:47]<.5,axis=1).sum()),carry_support=int(h[:,47:49].sum()),slip_mm=d,rotation_deg=angle,
  placement_mm=float(e[-1]),max_placement_mm=float(e.max()),height_error_mm=float(np.max(abs(release[:,11]-z))*1000),tilt_deg=orient,
  no_table_steps=int(np.sum(release[:,60+m['index']]<.5)),post_finger_contacts=int(release[:,45:47].sum()),
  return_mm=float(1000*np.linalg.norm(a[-1,2:4]-b[2:4])),return_yaw_deg=math.degrees(abs(navigate.wrap(navigate.yaw(a[-1,2:9])-navigate.yaw(b[2:9])))),
  joint_error_rad=float(abs(a[-1,26:34]-b[26:34]).max()),release_motion_mm=float(np.linalg.norm(end[:,9:12]-end[0,9:12],axis=1).max()*1000))
 conditions=dict(grasp=r['grasp_ok'],speed=peak<=.350051,obstacles=r['collision']==0 and r['other_shift_mm']<=5,
  carry=r['carry_distance_m']>6 and r['carry_rise_mm']>=50 and not r['carry_contact_loss'] and not r['carry_support'] and d<=10 and angle<=10,
  placement=r['max_placement_mm']<=20 and r['height_error_mm']<=3 and not r['no_table_steps'] and not r['post_finger_contacts'] and r['release_motion_mm']<=2 and (m['index']==0 or orient<=5),
  home=r['return_mm']<=10 and r['return_yaw_deg']<=1 and r['joint_error_rad']<=.01)
 r['checks']={k:bool(v) for k,v in conditions.items()}
 r['ok']=all(conditions.values());r['phase']=next((k for k,v in conditions.items() if not v),'returned')
 return r
def tasks(mode,cmd,offset):
 if mode=='pilot':
  return [dict(command=pickup.APPLE,expected='apple',dx=.012,dy=-.002,offset=-.09),dict(command=pickup.BOTTLE,expected='bottle',dx=-.013,dy=.003,offset=.09)]
 if mode!='test':return [dict(command=pickup.BOTTLE if mode=='bottle' else cmd,expected='bottle' if mode=='bottle' else None,dx=0.,dy=0.,offset=offset)]
 rng=random.Random(19001231)
 plan=[]
 for obj,s in [('apple',pickup.APPLE),('apple','take a apple from the table'),('bottle',pickup.BOTTLE),('bottle','take a bottle from the table')]:
  for slot in [-.09,.09]*2+[(-.09 if s in (pickup.APPLE,pickup.BOTTLE) else .09)]:
   plan.append(dict(command=s,expected=obj,dx=rng.uniform(-.033,.033),dy=rng.uniform(-.005,.005),offset=slot))
 rng.shuffle(plan)
 return plan
def trial(S,record,folder,shots):
 folder.mkdir();m=dict(**record,stage='language',interventions=0,photographed=shots)
 active=False;tic=time.monotonic()
 try:
  seq,reply,toks,stop=S.bot.generate(record['command'])
  m.update(output=seq,raw=reply,tokens=toks,stop=int(stop),parser_s=time.monotonic()-tic)
  S.note('Qwen 7B  /  '+reply.replace('\n',' ')[:190])
  obj=pickup.meaning(seq)
  if len(seq)!=3 or (record['expected'] and obj!=record['expected']):raise ValueError('Expected a pick request for the specified target.')
  i=['apple','bottle'].index(obj)
  dest=np.array(S.tables['table1' if not i else 'table2'])+[record['offset'],.16]
  m.update(index=i,object=obj,destination=dest.tolist(),stage='navigation')
  S.reset(i,record['dx'],record['dy']);active=True
  m.update(initial_base=S.st['base'].tolist(),initial_joints=S.st['q'].tolist())
  S.note('Place on opposite table  |  world goal (%.3f, %.3f) m'%tuple(dest))
  if shots:
   S.view.path([[0,0],[0,0]])
   viewport.shot(S,folder,'model',[0.,0.,.45],[.88,-.84,.31])
   viewport.shot(S,folder,'model_rviz')
   viewport.shot(S,folder,'scene',[0.,7.5,0.],[1.,-9.5,21.5])
   viewport.shot(S,folder,'stations',[-2.25,3.80,.2],[-1.15,-5.4,8.7])
  pickup.view(S,i)
  rgb,z,q=pickup.observe(S,obj,folder,m);m['stage']='vision'
  try:p=pickup.camera.locate(rgb,z,m['boxes'],obj,np.array(m['wrist']))
  except ValueError as e:
   S.preview.decision(rgb,m,error=e);raise
  m['pred']=p.tolist()
  S.preview.decision(rgb,m,p)
  if shots:
   viewport.snap(folder/'decision_gazebo.png',whole=True)
   viewport.snap(folder/'decision_rviz.png',rv=True,whole=True)
  m['stage']='grasp';pickup.lift(S,obj,p,q,m)
  m['stage']='transit';transport(S,m,folder,shots)
 except ValueError as ex:
  m['error']=str(ex);S.note(str(ex))
 if active:
  a=np.fromfile(S.tmp/'raw',np.float64).reshape(-1,68)
  assert len(a)==S.st['tick'] and np.all(np.diff(a[:,0])==1)
  packed=np.rint(a*1e7).astype(np.int64).T
  np.savez_compressed(folder/'trace.npz',samples=packed)
  m['result']=validate(packed.T/1e7,m)
 else:m['result']=dict(ok=False,phase=m['stage'])
 m['display']=S.preview.summary()
 m['wall_s']=time.monotonic()-tic
 (folder/'trial.json').write_text(json.dumps(m,ensure_ascii=False,indent=2,allow_nan=False))
 r=m['result'];S.note(f"{r['phase']}  |  carried {r.get('carry_distance_m',0):.2f} m    place {r.get('placement_mm',0):.2f} mm    home {r.get('return_mm',0):.2f} mm")
 return m
def action(S,mode,cmd):
 start(S);S.check()
 p=tasks(mode,cmd,S.offset);folder=BASE/(time.strftime('%Y%m%d_%H%M%S')+'_'+mode)
 folder.mkdir(parents=True)
 src=sources()
 for f in ['delivery.py','delivery_ui.py','haul.py','viewport.py','delivery_motion.cc','live_vision.py','vision_panel.cc','delivery.rviz']:
  src['live_mmanc/'+f]=sha(DIR/f)
 (folder/'design.json').write_text(json.dumps(dict(mode=mode,plan=p,sources=src,world=S.world_hash,model=S.bot.meta,python=sys.executable),ensure_ascii=False,indent=2))
 done=0;seen=set()
 for k,v in enumerate(p,1):
  S.check();S.note(f"{k:02} / {len(p):02}   "+v['command'])
  photo=mode!='test' or v['expected'] not in seen
  seen.add(v['expected']);m=trial(S,v,folder/('%03d'%k),photo)
  done+=int(m['result']['ok']);S.note(f'{folder.name}   |   Full cycles passed: {done}/{k}')
  time.sleep(.6)
 (folder/'COMPLETE').write_text(str(len(p)))
