"""Independent checks of paired starts, state histories, timing and termination."""
from pathlib import Path
import numpy as np
import sys,math,json,hashlib,csv
from collections import Counter
from scipy.spatial.transform import Rotation
from scipy.stats import binomtest
HERE=Path(__file__).resolve().parent
def h(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_text())
def err(a,b):return 1000*math.dist(a,b)
def wrap(a):return math.remainder(a,2*np.pi)
def audit(root):
 spec=read(root/'design.json')
 n=len(spec['plan'])
 for name,sha in spec['sources'].items():assert h(HERE.parent/name)==sha,name
 assert int((root/'COMPLETE').read_text())==len(list(root.glob('*/trial.json')))==n
 assert n==(96 if spec['role']=='nav' else 8)
 records=[];starts={};histories={};handoffs={};start_delta=[]
 for i,r in enumerate(spec['plan']):
  f=root/f'{i+1:03}';m=read(f/'trial.json')
  assert all(m[k]==v for k,v in r.items())
  a=np.load(f/'states.npz')['rows']
  assert a.shape==(10850,17) and np.isfinite(a).all()
  assert np.array_equal(a[:,0],np.arange(1,10851)) and abs(a[:,15]-.002*a[:,0]).max()<1.e-7
  assert np.array_equal(a[:,1],np.repeat([0,1,2],[2350,8000,500]))
  goal=np.array(r['goal']);g=goal[:2];ctrl=r['control'];b=r['block'];t0=2349
  y=Rotation.from_quat(a[:,4:8]).as_euler('xyz')[:,2]
  first=a[t0,2:4];start=[*first,y[t0]]
  assert err(first,[0,0])<1 and abs(y[t0]-r['initial_heading'])<.01
  if b in starts:
   assert max(abs(np.subtract(start,starts[b])))<1e-5
   start_delta.append(err(first,starts[b][:2]))
  starts[b]=start
  stage=ctrl in ['TEB_P','TEB_Open']
  way=(g-.3*np.array([math.cos(goal[2]),math.sin(goal[2])])) if stage else g
  threshold=.003 if ctrl=='TEB003' else .100
  hand=None;stop=None;reason='deadline'
  assert len(m['commands'])==320
  for j,(index,mode,x,z,yaw,v,w) in enumerate(m['commands']):
   old=t0+25*j
   assert index==j and np.allclose([x,z,yaw],a[old,8:11],atol=1e-10,rtol=0)
   assert np.max(abs(a[old+1:old+26,11:14]-[v*math.cos(yaw),v*math.sin(yaw),w]))<1e-6
   assert -.30001<=v<=.50001 and abs(w)<=2.00001
   if stop is not None:assert mode=='hold' and v==w==0;continue
   if hand is None:
    hit=math.dist([x,z],way)<threshold and abs(wrap(goal[2]-yaw))<.15
    if not hit:
     if mode=='hold':
      assert v==w==0 and m['reason']=='planner_failure';reason='planner_failure';stop=j
     else:assert mode=='teb'
     continue
    if not stage:
     assert mode=='hold' and v==w==0;stop=j;reason='tolerance';continue
    hand=j
   if j<hand+10:assert mode=='brake' and v==w==0;continue
   if ctrl=='TEB_Open':
    if j==hand+50:assert mode=='hold' and v==w==0;stop=j;reason='pulse_end'
    else:assert mode=='terminal' and v==.15 and w==0
   else:
    d=math.dist([x,z],g)
    if d<.003:
     assert mode=='hold' and v==w==0;stop=j;reason='deadband'
    else:
     assert mode=='terminal' and abs(v-min(.15,d*min(.8,.4+2*d)))<1.e-9
     assert abs(w-np.clip(.8*wrap(math.atan2(g[1]-z,g[0]-x)-yaw),-.5,.5))<1.e-9
  assert (hand,stop,reason)==(m['handoff_tick'],m['stop_tick'],m['reason'])
  assert abs(a[-500:,11:14]).max()<1e-9
  e=err(g,a[-1,2:4]);assert abs(m['error_mm']-e)<1e-7
  if stage and hand is not None:
   # The common task and start are paired. Each optimizer solves anew.
   point=a[t0+25*hand,2:4];angle=y[t0+25*hand]
   if b in histories:
    old_xy,old_angle,old_hand=histories[b]
    handoffs[b]=dict(world_mm=err(point,old_xy),yaw_deg=abs(math.degrees(wrap(angle-old_angle))),time_s=abs(hand-old_hand)*.05)
   histories[b]=(point,angle,hand)
  xy=1000*np.linalg.norm(a[:,2:4]-a[:,8:10],axis=1)
  yaw=abs(math.degrees(wrap(y[-1]-goal[2])))
  records.append(dict(trial=i+1,block=b,site=r['site'],control=ctrl,start_x=first[0],start_y=first[1],start_yaw=y[t0],
    goal_x=g[0],goal_y=g[1],goal_yaw=goal[2],reason=reason,stop_s=(stop if stop is not None else 320)*.05,
    handoff_s='' if hand is None else hand*.05,handoff_error_mm='' if hand is None else err(a[t0+25*hand,2:4],way),
    at8_mm=err(a[t0+4000,2:4],g),at12_mm=err(a[t0+6000,2:4],g),at16_mm=err(a[t0+8000,2:4],g),world_mm=e,
    odom_mm=err(a[-1,8:10],g),max_disagreement_mm=max(xy),yaw_deg=yaw,within10=int(e<=10),within3=int(e<3),contacts=int(a[:,[14,16]].sum())))
 assert len(starts)==n//4
 controls=['TEB100','TEB003','TEB_Open','TEB_P']
 for b in starts:assert sorted(x['control'] for x in records if x['block']==b)==sorted(controls)
 with (root/'audit.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 def summary(g):
  o=dict(n=len(g),reasons=Counter(r['reason'] for r in g))
  for k in ['within10','within3','contacts']:o[k]=sum(r[k] for r in g)
  for k in ['at8_mm','at12_mm','at16_mm','world_mm','odom_mm','yaw_deg','max_disagreement_mm','stop_s']:
   x=np.array([r[k] for r in g])
   o[k]=dict(mean=x.mean(),sd=x.std(ddof=1) if len(g)>1 else None,median=float(np.median(x)),min=min(x),max=max(x))
  return o
 def contrast(g):
  u=np.asarray(g);k=int((u>0).sum());n=int((u!=0).sum())
  return dict(n=len(g),positive=k,negative=n-k,ties=len(g)-n,mean=u.mean(),median=float(np.median(u)),p=binomtest(k,n).pvalue if n else 1.)
 tab={site:{ctrl:summary([r for r in records if r['control']==ctrl and (site=='Both' or r['site']==site)]) for ctrl in controls} for site in ['Both','Open','Table']}
 get=lambda b,c:next(r['world_mm'] for r in records if r['block']==b and r['control']==c)
 delta={b:get(b,'TEB_P')-get(b,'TEB003') for b in starts}
 tab.update(start_max_mm=max(start_delta),handoff_differences=handoffs,P_minus_tight_mm=contrast(list(delta.values())),matched_length_sensitivity=contrast([(delta['Open'+k]+delta['Table'+k])/2 for k in sorted({b[-2:] for b in starts})]),per_block_mm=delta)
 (root/'audit.json').write_text(json.dumps(tab,indent=2,allow_nan=False))
 (root/'SHA256SUMS').write_text(''.join(f'{h(p)}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
 print('Audited',n,'trials',10850*n,'steps',tab['P_minus_tight_mm'])
 for k,v in tab['Both'].items():print(k,v['reasons'],v['within10'],v['world_mm']['median'],v['yaw_deg']['median'],v['contacts'])
if __name__=='__main__':
 assert 'miniconda3/envs/pytorch/' in sys.executable
 audit(HERE/(sys.argv[1] if len(sys.argv)>1 else 'nav'))
