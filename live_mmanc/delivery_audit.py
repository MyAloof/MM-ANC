"""Read-only of raw trials. Recompute grades, replay detector on logged wrist RGB-D.
The verifier is separate from the live scorer, and writes only the audit files.
"""
from pathlib import Path
import time,sys,os,hashlib,csv,math,json,tempfile,traceback,threading,queue,tkinter as tk
import numpy as np
from scipy.spatial.transform import Rotation as R
from PIL import Image
assert 'miniconda3/envs/pytorch/' in sys.executable and 'microsoft' in os.uname().release.lower()
HERE=Path(__file__).resolve().parent
def digest(f):
 h=hashlib.sha256()
 with Path(f).open('rb') as s:
  for chunk in iter(lambda:s.read(2**20),b''):h.update(chunk)
 return h.hexdigest()
def relative_motion(rows):
 inv=R.from_quat(rows[:,19:23]).as_matrix().transpose(0,2,1)
 delta=(inv@(rows[:,9:12]-rows[:,16:19])[:,:,None]).squeeze(-1)
 rot=inv@R.from_quat(rows[:,12:16]).as_matrix()
 angle=np.rad2deg(np.arccos(np.clip(((rot@rot[0].T).trace(axis1=1,axis2=2)-1)/2,-1,1)))
 return 1000*float(np.max(np.linalg.norm(delta-delta[0],axis=1))),float(max(angle))
def direction(q):
 x,y,z,w=q
 return math.atan2(2*(w*z+x*y),w*w+x*x-y*y-z*z)
def wilson(k,n):
 z=1.95996398454;p=k/n
 v=z*math.sqrt(n*p*(1-p)+z*z/4)
 return [round(100*(k+z*z/2+i*v)/(n+z*z),3) for i in (-1,1)]
def read(f):return json.loads(f.read_text())
def apple_fit(rgb,depth,rect,wrist):
 # The radial objective is rigid-transform invariant. The nonlinear solver
 # can still converge to different solutions; report both without regrading.
 from scipy.optimize import least_squares
 left,top,right,bottom=np.rint(rect).astype(int)
 v,u=np.mgrid[max(top-2,0):min(bottom+3,480),max(left-2,0):min(right+3,640)]
 red,green,blue=rgb[v,u].astype(float).transpose(2,0,1)
 z=depth[v,u]
 valid=(red>60)&(red>2.5*green)&(red>2.5*blue)&np.isfinite(z)&(z>.05)&(z<1.)
 d=z[valid].astype(float);x=u[valid];y=v[valid]
 if len(d)<360:return {}
 f=320/math.tan(1.047/2)
 cloud=np.column_stack((d,(319.5-x)*d/f,(239.5-y)*d/f))[::4]
 fit=least_squares(lambda center:np.linalg.norm(cloud-center,axis=1)-.04,cloud.mean(axis=0),loss='soft_l1',f_scale=.001)
 rw=R.from_quat(wrist[3:]);origin=wrist[:3]+rw.apply([0,0,.09])
 world=origin+(rw*R.from_euler('y',.26)).apply(cloud)
 original=least_squares(lambda center:np.linalg.norm(world-center,axis=1)-.04,world.mean(axis=0),loss='soft_l1',f_scale=.001)
 return dict(valid_red_depth=len(d),apple_radial_median_mm=float(np.median(np.abs(original.fun))*1000),
             posthoc_camera_residual_mm=float(np.median(np.abs(fit.fun))*1000))

def grade(folder,plan,detector):
 import wrist_rgbd as camera
 m=read(folder/'trial.json')
 assert all(m[k]==v for k,v in plan.items())
 r=m['result']
 ans=dict(trial=int(folder.name),expected=plan['expected'],instruction=m['command'],offset_mm=plan['offset']*1000,grade=r.get('grade','Fail'),phase=r['phase'],success=r['ok'],wall_s=m['wall_s'],model_s=m['parser_s'])
 assert not m['interventions']
 if 'output' in m:assert m['output']==json.loads(m['raw'].replace('```json','').replace('```','').strip())
 if not (folder/'trace.npz').exists():
  assert not r['ok'] and m['stage']=='language'
  return ans
 target=m['object'];idx=['apple','bottle'].index(target)
 assert target==plan['expected'] and [v['action'] for v in m['output']]==['NAVIGATE','DETECT','PICK']
 assert all(v['target'].lower().strip()==target for v in m['output'][1:])
 assert m['index']==idx
 station=m['output'][0]['target'].strip().lower()
 assert station in ('table','桌子',*(['水瓶桌','bottle table'] if idx else ['苹果桌','apple table']))
 goal=np.array([[-5.22,6.38],[.73,3.05]][idx])+[plan['offset'],.16]
 assert math.dist(goal,m['destination'])<1e-8
 ans.update(goal_x=goal[0],goal_y=goal[1])
 a=np.load(folder/'trace.npz')['samples'].T*1.e-7
 assert a.shape==(r.get('ticks',len(a)),68) and np.all(np.isfinite(a))
 assert np.allclose(a[:,0],np.arange(1,len(a)+1),rtol=0,atol=1e-6)
 assert np.max(np.abs(np.diff(a[:,51])-.002))<1e-6 and abs(a[0,51]-.002)<1e-6
 phases=np.rint(a[:,1]).astype(int)
 assert (np.diff(phases)>=0).all() and list(np.unique(phases))==list(range(phases[-1]+1))
 assert np.all(np.rint(a[:,52])==idx) and np.max(abs(a[:,37:45]))<=.350001
 assert len(a[phases==0])==1100 and np.linalg.norm(a[1099,2:4])<.0005
 b=a[1099]
 assert max(abs(b[2:9]-m['initial_base']))<2e-6 and max(abs(b[26:34]-m['initial_joints']))<2e-6
 assert max(abs(b[26:34]-([0.]*6+[.69,.69])))<.01
 loc=np.array([[.73,2.90],[-5.22,6.23]][idx])+[m['dx'],m['dy']]
 assert np.linalg.norm(a[1099,9:11]-loc)<.0001
 resident=np.array([[.73,2.90],[-5.22,6.23]][1-idx])+[m['dx'],m['dy']]
 assert math.dist(b[53:55],resident)<.0001 and b[61-idx]>0 and b[60+idx]==0
 assert np.max(abs(b[[11,55]]-np.array([.54,.60])[[idx,1-idx]]))<.0001
 assert np.allclose(b[2:4],np.zeros(2),atol=1e-4) and abs(direction(b[5:9]))<1e-4
 assert np.max(abs(np.diff(a[:,2:4],axis=0)))<.0015
 rates=np.abs(np.diff(a[:,26:34],axis=0))/.002
 peak=float(np.max(rates))
 # Two encoded angles differ by at most 1e-7 rad of rounding uncertainty.
 excess=np.flatnonzero((rates>.350051).any(axis=1))+1
 ans.update(max_arm_measured=float(np.max(rates[:,:6])),max_jaw_measured=float(np.max(rates[:,6:])),
            overspeed_steps=int(len(excess)),overspeed_phases=','.join(map(str,np.unique(phases[excess]))),rates_within_limit=not len(excess))
 collision=int(np.rint(a[:,[49,67]].sum()))
 ans.update(rows=len(a),contacts_forbidden=collision,sim_s=a[-1,51],dx=m['dx'],dy=m['dy'],drive_m=float(np.linalg.norm(np.diff(a[:,2:4],axis=0),axis=1).sum()))
 if 'arrival' in m:
  arr=a[phases==1][-1]
  err=1000*math.dist(m['route'][-1],arr[2:4])
  assert err<11 and np.max(abs(arr[2:9]-m['arrival']))<.000005
  ans['nav_error_mm']=err
 if 'docked' in m:
  dock=a[phases==3][-1]
  ans['dock_error_mm']=float(1000*math.dist(m['dock'],dock[2:4]))
  assert ans['dock_error_mm']<4 and np.max(abs(dock[2:9]-m['docked']))<.000005
 if 'boxes' in m:
  rgb=np.asarray(Image.open(folder/'wrist.png').convert('RGB'));z=np.load(folder/'depth.npz')['depth']
  assert z.shape==(480,640) and rgb.shape==(480,640,3)
  boxes=camera.yolo(detector,rgb,HERE/'models/wrist.pt')
  assert len(boxes)==len(m['boxes'])
  for u,v in zip(boxes,m['boxes']):
   assert u[0]==v[0] and abs(u[1]-v[1])<.002 and np.max(abs(np.array(u[2])-v[2]))<.1
  ans['detector_reproduced']=True
  rect=camera.proposal(boxes,target)
  if rect is not None:
   ans['confidence']=max(b[1] for b in boxes if b[2]==rect)
   if idx==0:ans.update(apple_fit(rgb,z,rect,np.array(m['wrist'])))
  ac=a[phases==2][-1]
  assert np.max(abs(ac[16:23]-m['wrist']))<.000005 and abs(ac[51]-m['stamp'])<.281
  if 'pred' in m:
   p=camera.locate(rgb,z,boxes,target,np.array(m['wrist']))
   assert np.linalg.norm(p-m['pred'])<.00001
   err=1000*np.linalg.norm(p-ac[9:12])
   if 'pose_error_mm' in r:assert abs(err-r['pose_error_mm'])<.011
   ans.update(pose_error_mm=err,confidence=max(b[1] for b in boxes if b[0]==target))
  elif m['stage']=='vision':
   try:camera.locate(rgb,z,boxes,target,np.array(m['wrist']))
   except ValueError as exc:
    assert str(exc)==m['error']
    ans['reproduced_rejection']=str(exc)
    if idx==0 and str(exc)=='Depth fit rejected':assert ans['apple_radial_median_mm']>1.5
   else:raise AssertionError('Vision rejection not reproduced')
 if 'display' in m:
  preview=m['display']
  assert preview['rviz_subscribers']>0 and preview['preview_frames']>=preview['frames_with_boxes']>=0
  if 'stamp' in m:
   assert preview['decision'].endswith('%.3f s'%m['stamp'])
   assert preview['decision'].startswith('Accepted' if 'pred' in m else 'Rejected')
  ans.update(preview)
  if m['photographed'] and 'pred' in m:
   for panel,width in [('decision_gazebo.png',966),('decision_rviz.png',880)]:
    with Image.open(folder/panel) as im:
     assert im.size==(width,780)
     im.verify()
 if m['stage']!='returned':
  assert not r['ok']
  return ans
 assert phases[-1]==18 and int(np.sum(phases<=8))==r['rows']
 assert np.max(np.linalg.norm(np.diff(a[1099:,9:12],axis=0),axis=1))<.004, 'check object discontinuity'
 hold=a[phases==8];lift=a[(phases>=7)&(phases<=8)]
 assert len(hold)==2501 and abs(hold[-1,51]-hold[0,51]-5.)<1.e-6
 rise=1000*(lift[:,11]-b[11]);hits=np.nonzero(rise>=50.)[0]
 bilateral=int(np.count_nonzero(np.min(hold[:,45:47],axis=1)>.5))
 unsupported=not np.any(hold[:,47:49]>.5)
 other=1000*float(np.linalg.norm(a[1100:,53:56]-b[53:56],axis=1).max())
 trans,angle=relative_motion(lift)
 retained=bool(not np.any(a[phases<=8][:,[49,67]]) and ans.get('pose_error_mm',1.e6)<=10 and len(hits) and np.min(rise[hits[0]:])>=50 and bilateral==2501 and unsupported and 1000*np.linalg.norm(a[phases<=8][1100:,53:56]-b[53:56],axis=1).max()<=5)
 secure=retained and trans<=10 and angle<=10
 assert secure==r['grasp_ok'] and secure==(r['grade']=='Secure')
 assert abs(trans-r['drift_mm'])<.001 and abs(angle-r['turn_deg'])<.002
 assert abs(min(rise[-2501:])-r['min_hold_mm'])<.001 and bilateral==r['bilateral']
 ans.update(min_height_mm=float(min(rise[-2501:])),bilateral=bilateral,retained=retained,secure=secure,hold_s=5.)
 # Check motion, inclination and contacts at full resolution, not just at the photographed poses.
 carried=a[(phases>=9)&(phases<=11)]
 slip,turn=relative_motion(a[(phases>=7)&(phases<=11)])
 after=a[phases>=15];last=a[phases==18]
 assert len(last)==1501 and abs(last[-1,51]-last[0,51]-3.)<1e-6
 axis=R.from_quat(after[:,12:16]).as_matrix()[:,:,2]
 reference=R.from_quat(b[12:16]).as_matrix()[:,2]
 tilt=np.rad2deg(np.arccos(np.clip((axis*reference).sum(axis=1),-1,1))).max()
 dx,dy=(after[:,9:11]-goal).T
 place=np.hypot(dx,dy)*1000
 y=direction(last[-1,5:9])-direction(b[5:9])
 metrics=dict(carry_distance_m=np.sum(np.hypot(*np.diff(carried[:,2:4],axis=0).T)),
  carry_rise_mm=1000*(carried[:,11].min()-b[11]),
  carry_contact_loss=int(np.sum(carried[:,45:47].min(axis=1)<.5)),carry_support=int(np.sum(carried[:,47:49])),
  slip_mm=slip,rotation_deg=turn,placement_mm=place[-1],max_placement_mm=place.max(),height_error_mm=1000*np.max(abs(after[:,11]-b[11])),
  tilt_deg=tilt,no_table_steps=int(np.sum(after[:,60+idx]<.5)),post_finger_contacts=int(np.sum(after[:,45:47])),other_shift_mm=other,
  return_mm=1000*math.dist(last[-1,2:4],b[2:4]),return_yaw_deg=abs(math.degrees(math.remainder(y,2*math.pi))),
  joint_error_rad=np.max(abs(last[-1,26:34]-b[26:34])),release_motion_mm=1000*np.linalg.norm(last[:,9:12]-last[0,9:12],axis=1).max())
 for name,value in metrics.items():
  assert abs(value-r[name])<1e-5,(folder.name,name,value,r[name])
 ans.update(metrics)
 ans.update(carry_ticks=len(carried),table_ticks=len(after),post_other_contacts=int(np.sum(after[:,48])),
  post_wrong_table=int(after[:,61-idx].sum()),object_jumps_mm=1000*np.linalg.norm(np.diff(a[1099:,9:12],axis=0),axis=1).max(),
  placed_x=after[-1,9],placed_y=after[-1,10],placed_z=after[-1,11],carry_clear=not np.any(carried[:,47:49]),
  shots=0,post_s=after[-1,51]-after[0,51])
 checks=dict(grasp=secure,speed=not len(excess),obstacles=not collision and other<=5,
  carry=metrics['carry_distance_m']>6 and metrics['carry_rise_mm']>=50 and metrics['carry_contact_loss']==0 and metrics['carry_support']==0 and slip<=10 and turn<=10,
  placement=place.max()<=20 and metrics['height_error_mm']<=3 and not metrics['no_table_steps'] and not metrics['post_finger_contacts'] and metrics['release_motion_mm']<=2 and (idx==0 or tilt<=5),
  home=metrics['return_mm']<=10 and metrics['return_yaw_deg']<=1 and metrics['joint_error_rad']<=.01)
 assert checks==r['checks'] and all(checks.values())==r['ok']
 assert r['phase']==next((k for k,v in checks.items() if not v),'returned')
 ans['success']=all(checks.values())
 if ans['success']:assert not ans['post_wrong_table'] and not ans['post_other_contacts']
 if m['photographed']:
  seen=set()
  for rec in (folder/'views.jsonl').read_text().splitlines():
   item=json.loads(rec);label=item['label'];key=label.split('_')[0]
   assert label not in seen and 1<=item['tick']<=len(a)
   seen.add(label)
   assert phases[item['tick']-1]==dict(model=0,scene=0,stations=0,grip=8,navigation=10,release=13,place=16,home=18)[key]
   with Image.open(folder/(label+'.png')) as im:
    assert im.size==((848,694) if item['view']=='RViz' else (676,633))
    im.verify()
  ans['shots']=len(seen)
  assert {'scene','model','navigation_carry','navigation_rviz','grip_oblique','grip_overhead','place_top','place_close','home'}<=seen
 return ans

def verify(batch,log):
 cfg=read(batch/'design.json')
 assert cfg['mode']=='test' and len(cfg['plan'])==20
 assert int((batch/'COMPLETE').read_text())==20
 assert len({(r['dx'],r['dy']) for r in cfg['plan']})==20
 assert all(abs(p['dx'])<=.033 and abs(p['dy'])<=.005 for p in cfg['plan'])
 assert '/miniconda3/envs/pytorch/' in cfg['python']
 assert cfg['model']['decoding']=='greedy' and cfg['model']['quantization']=='Q4_0'
 for f,h in cfg['sources'].items():
  source=HERE.parent/f
  if (batch/'snapshot'/f).exists():source=batch/'snapshot'/f
  assert digest(source)==h,f
 assert len(list(batch.glob('*/trial.json')))==20
 from collections import Counter
 assert set(Counter((r['expected'],r['offset']) for r in cfg['plan']).values())=={5}
 assert sorted(Counter(r['command'] for r in cfg['plan']).values())==[5]*4
 for name,h in cfg['model']['files'].items():assert digest(Path.home()/'.local/share/mm-anc-live'/name)==h
 hashes={}
 for f in sorted(batch.rglob('*')):
  if f.is_file() and not f.name.startswith('audit') and f.name!='SHA256SUMS':hashes[str(f.relative_to(batch))]=digest(f)
 log('Source files, model and plan verified. Replaying YOLOv8n against the saved frames.')
 class Detector:net=None
 d=Detector();rows=[]
 for i,plan in enumerate(cfg['plan'],1):
  folder=batch/f'{i:03}'
  row=grade(folder,plan,d);rows.append(row)
  log(f"{i:02}/20   {row['expected']:<7}   {row['grade']:<9}   {row['phase']:<14}   ticks {row.get('rows',0)}")
 assert all(digest(batch/name)==h for name,h in hashes.items())
 def summary(obj):
  group=[r for r in rows if obj=='all' or r['expected']==obj];n=len(group)
  k=sum(r['success'] for r in group)
  stats=dict(trials=n,passed=k,percent=100*k/n,wilson95_pct=wilson(k,n),
   frames_reproduced=sum(bool(r.get('detector_reproduced')) for r in group),
   rejected=[(r['trial'],r['phase'],r.get('reproduced_rejection')) for r in group if not r['success']])
  for key in ('rows','pose_error_mm','nav_error_mm','dock_error_mm','min_height_mm','confidence','drive_m','wall_s','model_s','sim_s','bilateral','max_arm_measured','max_jaw_measured','overspeed_steps','carry_ticks','carry_distance_m','carry_rise_mm','carry_contact_loss','carry_support','slip_mm','rotation_deg','placement_mm','max_placement_mm','height_error_mm','tilt_deg','no_table_steps','post_finger_contacts','other_shift_mm','return_mm','return_yaw_deg','joint_error_rad','release_motion_mm','object_jumps_mm','post_s'):
   v=[r[key] for r in group if r['success'] and key in r]
   if v:stats[key]=dict(low=min(v),median=float(np.median(v)),high=max(v))
  return stats
 result={k:summary(k) for k in ('apple','bottle','all')}
 result['all']['total_ticks']=sum(r.get('rows',0) for r in rows)
 result['all']['forbidden_contacts']=sum(r.get('contacts_forbidden',0) for r in rows)
 result['display_frames']=sum(r.get('preview_frames',0) for r in rows)
 result['frames_with_boxes']=sum(r.get('frames_with_boxes',0) for r in rows)
 result['metric_subset']='Ranges and medians refer to completed cycles. Percentages use every scheduled command.'
 result['ordered_input_digest']=hashes['design.json']
 result['verifier_sha256']=digest(__file__)
 result['scope']='Project two-table scene, simulation only. Repeated language templates. No physical trials.'
 (batch/'audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
 with (batch/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
  w.writeheader();w.writerows(rows)
 for name in ['audit.json','audit.csv']:hashes[name]=digest(batch/name)
 (batch/'SHA256SUMS').write_text(''.join(h+'  '+f+'\n' for f,h in sorted(hashes.items())))
 k=result['all']
 log(f"Audit complete  |  {k['passed']}/20 complete  |  {k['frames_reproduced']}/20 YOLO replays  |  {k['total_ticks']} ticks")
def main():
 if sys.argv[1:]==['--all']:
  batches=[b for b in sorted((HERE/'delivery_runs').glob('*_test')) if (b/'COMPLETE').exists()]
 else:
  batches=[Path(sys.argv[1]).resolve()] if len(sys.argv)>1 else [sorted((HERE/'delivery_runs').glob('*_test'))[-1]]
 assert batches and all(b.parent==HERE/'delivery_runs' for b in batches)
 batch=batches[-1]
 with tempfile.TemporaryDirectory(prefix='mmanc-audit-') as tmp:
  os.environ.update(TMPDIR=tmp,YOLO_CONFIG_DIR=tmp,YOLO_OFFLINE='true',XDG_CACHE_HOME=tmp,OMP_NUM_THREADS='2',MKL_NUM_THREADS='2')
  os.chdir(tmp)
  r=tk.Tk();r.title('MM-ANC | Results audit');r.geometry('1030x214+225+753')
  r.configure(bg='#0c1d2c');r.resizable(False,False)
  tk.Label(r,text='MM-ANC    /    RAW TRACE AUDIT     •     '+batch.name,bg='#0c1d2c',fg='#92dfd2',font=('DejaVu Sans',14,'bold')).pack(pady=9)
  log=tk.Text(r,bg='#0c1d2c',fg='#e0ecfd',font=('DejaVu Sans Mono',12),bd=0,highlightthickness=0,height=6)
  log.pack(fill='x',padx=22)
  btn=tk.Button(r,text='Close',width=14,command=r.destroy,state='disabled',relief='flat',bg='#8fe6da');btn.pack(pady=8)
  q=queue.Queue()
  def process():
   try:
    for current in batches:
     q.put('Verifying '+current.name)
     verify(current,q.put)
    q.put(f'Validated {len(batches)} complete batch(es). See audit.json and audit.csv in each folder.')
   except Exception:q.put(traceback.format_exc())
   finally:q.put(None)
  def loop():
   while not q.empty():
    v=q.get()
    if v is None:btn.configure(state='normal');r.protocol('WM_DELETE_WINDOW',r.destroy);return
    log.insert('end',v+'\n');log.see('end');print(v,flush=True)
   r.after(60,loop)
  r.protocol('WM_DELETE_WINDOW',lambda:None);r.after(200,lambda:threading.Thread(target=process).start());loop();r.mainloop()
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Run with assertions enabled')
 main()


