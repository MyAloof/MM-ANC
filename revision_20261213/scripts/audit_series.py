"""Audit the independent stress series. Run under the same WSL pytorch environment."""
import json,hashlib,sys,csv,statistics as st,math
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Rot
R=Path(__file__).resolve().parents[1];D=R/'data/stress50'
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
cfg=read(D/'config.json');assert sha(R/'scripts/series.py')==cfg['script']
rows=[];visible=[];raw=Counter();mapped=Counter();traces=[];gaps=[];frames={}
for f in sorted(D.glob('[0-9][0-9].json')):
 d=read(f);n=int(d['id']);assert f.stem==d['id'] and n==len(rows)+1
 a=d['initial'];assert np.linalg.norm(a['robot'][:2])<.01 and abs(a['apple'][2]-.72)<.003 and max(map(abs,a['joints'][:6]))<.04
 assert np.linalg.norm(np.subtract(a['apple'][:2],cfg['points'][n-1]))<.003
 t=d['start'];end=d['end'];assert all(x<y for x,y in zip(t,end))
 before=d.get('before_alignment');yaw0=math.degrees(Rot.from_quat(before[3:]).as_euler('xyz')[2]) if before else None
 pic=f.with_suffix('.png');seen=False
 if d['nav_status']==3:
  assert pic.exists() and d['rgb_time']==d['depth_time'] and d['rgb_time']>=d['nav_end'][0]
  rgb=np.asarray(Image.open(pic)).astype(int);r,g,b=rgb.transpose(2,0,1)
  # The only red geometry is the target. Include the shaded part, with a fixed margin above gray.
  mask=(r>=40)&(r>2*g)&(r>2*b);ys,xs=np.where(mask);seen=len(xs)>=200
  if seen:
   visible.append(n);frames[f.stem]={'sha256':sha(pic),'box':[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)],'mask_pixels':len(xs)}
  raw.update([d['boxes'][0][0] if d['boxes'] else 'none']);mapped.update([d['boxes'][0][1] if d['boxes'] else 'none'])
 if 'trace' in d:
  v=np.array(d['trace']);assert v.shape[1]==23 and len(v)>1 and np.all(np.diff(v[:,0])>=0)
  assert d['pred'] is not None and d['phases'] and d['stage']==d['phases'][-1][2]
  assert np.isclose(max(v[:,4])-d['target_before'][2],d['peak_lift'])
  assert d['phases'][0][2]=='home';traces.append(len(v));gaps.append(float(np.diff(v[:,0]).max()))
  lift=v[:,4]-d['target_before'][2]
  if max(lift)<.05:grade='Fail'
  else:
   hold=[h[0] for h in d['phases'] if h[2]=='hold']
   if not hold:grade='Fail'
   else:
    start=int(np.searchsorted(v[:,0],hold[0],side='right'))-1;endhold=int(np.searchsorted(v[:,0],hold[0]+5))
    assert start>=0 and endhold<len(v),'manual check needed: incomplete hold recording'
    segment=v[start:endhold+1];assert np.diff(segment[:,0]).max()<=.2,'sampling gap during hold'
    drift=float(np.max(np.linalg.norm(segment[:,16:19]-segment[0,16:19],axis=1)))
    rot=Rot.from_quat(segment[:,19:23]);turn=float(np.max(np.degrees((rot[0].inv()*rot).magnitude())))
    adjustments=sum(h[2]=='close' for h in d['phases'])>1
    grade='Fail' if min(lift[start:endhold+1])<.05 else ('Marginal' if drift>.01 or turn>10 or adjustments else 'Secure')
 else:
  assert d['stage'] in ['navigation','perception'] and d.get('pred') is None
  grade='Fail'
 rows.append(dict(id=f.stem,reset_attempt=d['reset_attempt'],nav_state=d['nav_status'],before_yaw_deg=yaw0,yaw_deg=d['yaw_deg'],position_error_cm=100*math.hypot(d['arrival'][0]-.32,d['arrival'][1]),visible=seen,first_label=d['boxes'][0][0] if d.get('boxes') else '',mapped_depth_pose=d.get('pred') is not None,stage=d['stage'],grade=grade,peak_lift_m=d.get('peak_lift'),trace_samples=len(d.get('trace',[])),wall_s=end[1]-t[1],sim_s=end[0]-t[0],interventions=d['interventions']))
invalid=(D/'resets.ndjson').read_text().splitlines() if (D/'resets.ndjson').exists() else []
summary=dict(n=len(rows),invalid_resets=len(invalid),stages=dict(Counter(x['stage'] for x in rows)),grades=dict(Counter(x['grade'] for x in rows)),first_raw=dict(raw),first_mapped=dict(mapped),frames=sum(raw.values()),visible=len(visible),poses=len(traces),trace_samples=sum(traces),max_gap=max(gaps,default=None),interventions=sum(x['interventions'] for x in rows))
for k in ['yaw_deg','before_yaw_deg','position_error_cm','wall_s','sim_s','peak_lift_m']:
 vals=[x[k] for x in rows if x[k] is not None and (x['nav_state']==3 or k in ('wall_s','sim_s'))]
 if not vals:continue
 if 'yaw' in k:vals=list(map(abs,vals))
 summary[k]={'n':len(vals),'mean':st.mean(vals),'sd':st.stdev(vals) if len(vals)>1 else None,'median':st.median(vals),'max':max(vals)}
print(json.dumps(summary,indent=2))
if '--preview' in sys.argv:sys.exit()
assert len(rows)==50 and not list(D.glob('*.invalid')) and len(invalid)==sum(x['reset_attempt']-1 for x in rows)
with (R/'data/stress_trials.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for name,obj in [('stress_summary',summary),('visible_frames',frames)]:
 (R/'data'/f'{name}.json').write_text(json.dumps(obj,indent=2))


