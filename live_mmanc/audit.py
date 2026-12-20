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
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def wilson(k,n):
 z=1.95996398454;p=k/n
 v=z*math.sqrt(n*p*(1-p)+z*z/4)
 return [round(100*(k+z*z/2+i*v)/(n+z*z),3) for i in (-1,1)]
def read(f):return json.loads(f.read_text())
def grade(folder,plan,detector):
 import wrist_rgbd as camera
 m=read(folder/'trial.json')
 assert all(m[k]==v for k,v in plan.items())
 r=m['result']
 ans=dict(trial=int(folder.name),expected=plan['expected'],instruction=m['command'],grade=r['grade'],phase=r['phase'],success=r['ok'],wall_s=m['wall_s'],model_s=m['parser_s'])
 assert not m['interventions']
 assert m['output']==json.loads(m['raw'].replace('```json','').replace('```','').strip())
 if not (folder/'trace.npz').exists():
  assert not r['ok'] and m['stage']=='language'
  return ans
 target=m['object'];idx=['apple','bottle'].index(target)
 assert target==plan['expected'] and [v['action'] for v in m['output']]==['NAVIGATE','DETECT','PICK']
 assert all(v['target'].lower().strip()==target for v in m['output'][1:])
 assert m['index']==idx
 a=np.load(folder/'trace.npz')['samples'].T*1.e-7
 assert a.shape==(r['rows'],68) and np.all(np.isfinite(a))
 assert np.allclose(a[:,0],np.arange(1,len(a)+1),rtol=0,atol=1e-6)
 assert np.max(np.abs(np.diff(a[:,51])-.002))<1e-6 and abs(a[0,51]-.002)<1e-6
 phases=np.rint(a[:,1]).astype(int)
 assert (np.diff(phases)>=0).all() and list(np.unique(phases))==list(range(phases[-1]+1))
 assert np.all(np.rint(a[:,52])==idx) and np.max(abs(a[:,37:45]))<=.350001
 assert np.linalg.norm(a[1099,2:4])<.0005
 loc=np.array([[.73,2.90],[-5.22,6.23]][idx])+[m['dx'],m['dy']]
 assert np.linalg.norm(a[1099,9:11]-loc)<.0001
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
  if 'pred' in m:
   ac=a[phases==2][-1]
   assert np.max(abs(ac[16:23]-m['wrist']))<.000005 and abs(ac[51]-m['stamp'])<.281
   p=camera.locate(rgb,z,boxes,target,np.array(m['wrist']))
   assert np.linalg.norm(p-m['pred'])<.00001
   err=1000*np.linalg.norm(p-ac[9:12])
   assert abs(err-r['pose_error_mm'])<.011
   ans.update(pose_error_mm=err,confidence=max(b[1] for b in boxes if b[0]==target))
 if not np.any(phases==8):
  assert not r['ok']
  return ans
 hold=a[phases==8];lift=a[phases>=7]
 assert len(hold)==2501 and abs(hold[-1,51]-hold[0,51]-5.)<1.e-6
 rise=1000*(lift[:,11]-a[1099,11]);hits=np.nonzero(rise>=50.)[0]
 bilateral=int(np.count_nonzero(np.min(hold[:,45:47],axis=1)>.5))
 unsupported=not np.any(hold[:,47:49]>.5)
 other=1000*float(np.linalg.norm(a[1100:,53:56]-a[1099,53:56],axis=1).max())
 inv=np.transpose(R.from_quat(lift[:,19:23]).as_matrix(),(0,2,1))
 delta=(inv@(lift[:,9:12]-lift[:,16:19])[:,:,None]).squeeze(-1)
 trans=1000*float(np.max(np.linalg.norm(delta-delta[0],axis=1)))
 rot=inv@R.from_quat(lift[:,12:16]).as_matrix()
 angle=math.degrees(math.acos(float(np.clip(((rot@rot[0].T).trace(axis1=1,axis2=2).min()-1)/2,-1,1))))
 ok=bool(not collision and ans.get('pose_error_mm',1.e6)<=10 and len(hits) and np.min(rise[hits[0]:])>=50 and bilateral==2501 and unsupported and other<=5)
 ans['retained']=ok
 if 'max_measured_rad_s' in r:
  assert abs(peak-r['max_measured_rad_s'])<.000001
  ok=ok and not len(excess)
 secure=ok and trans<=10 and angle<=10
 assert ok==r['ok'] and secure==(r['grade']=='Secure')
 assert abs(trans-r['drift_mm'])<.001 and abs(angle-r['turn_deg'])<.002
 assert abs(min(rise[-2501:])-r['min_hold_mm'])<.001 and bilateral==r['bilateral']
 ans.update(min_height_mm=float(min(rise[-2501:])),bilateral=bilateral,other_motion_mm=other,translation_mm=trans,rotation_deg=angle,hold_s=5.)
 return ans

def verify(batch,log):
 cfg=read(batch/'design.json')
 assert cfg['mode']=='test' and len(cfg['plan'])==20
 assert int((batch/'COMPLETE').read_text())==20
 assert len({(r['dx'],r['dy']) for r in cfg['plan']})==20
 for f,h in cfg['sources'].items():
  source=HERE.parent/f
  if f in ('live_mmanc/navigate.py','live_mmanc/driver.py') and (batch/source.name).exists():source=batch/source.name
  assert digest(source)==h,f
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
  k=sum(int(r.get('retained',False)) for r in group);s=sum(r['grade']=='Secure' for r in group)
  strict=sum(r['grade']=='Secure' and r.get('rates_within_limit',False) for r in group)
  stats=dict(strict_wilson95_pct=wilson(strict,n),trials=n,retained=k,secure=s,percent=100*k/n,strict_success=strict,wilson95_pct=wilson(k,n),
   secure_wilson95_pct=wilson(s,n),frames_reproduced=sum(bool(r.get('detector_reproduced')) for r in group))
  for key in ('rows','pose_error_mm','nav_error_mm','dock_error_mm','translation_mm','rotation_deg','min_height_mm','confidence','drive_m','wall_s','model_s','sim_s','bilateral','max_arm_measured','max_jaw_measured','overspeed_steps'):
   v=[r[key] for r in group if key in r]
   if v:stats[key]=dict(low=min(v),median=float(np.median(v)),high=max(v))
  return stats
 result={k:summary(k) for k in ('apple','bottle','all')}
 result['all']['total_ticks']=sum(r.get('rows',0) for r in rows)
 result['all']['forbidden_contacts']=sum(r.get('contacts_forbidden',0) for r in rows)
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
 log(f"Audit complete  |  {k['retained']}/20 retained  |  {k['strict_success']}/20 secure + speed check  |  {k['total_ticks']} ticks")
def main():
 if sys.argv[1:]==['--all']:
  batches=[b for b in sorted((HERE/'runs').glob('*_test')) if (b/'COMPLETE').exists()]
 else:
  batches=[Path(sys.argv[1]).resolve()] if len(sys.argv)>1 else [sorted((HERE/'runs').glob('*_test'))[-1]]
 assert batches and all(b.parent==HERE/'runs' for b in batches)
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
if __name__=='__main__':main()
