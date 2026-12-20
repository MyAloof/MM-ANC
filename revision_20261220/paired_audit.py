"""Replay the wrist frames and independently score physical outcomes in the paired batch."""
import sys,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'live_mmanc'))
import numpy as np
import csv,json,math
from collections import Counter
from scipy.stats import binomtest
from delivery_audit import grade,read,wilson,digest
def compare(rows,key):
 pairs=[{r['condition']:int(r[key]) for r in rows[i:i+2]} for i in range(0,len(rows),2)]
 q=sum(x['qwen'] for x in pairs);r=sum(x['rule'] for x in pairs)
 a=sum(x['qwen']>x['rule'] for x in pairs);b=sum(x['qwen']<x['rule'] for x in pairs)
 return dict(n=len(pairs),qwen=q,rule=r,qwen_only=a,rule_only=b,both=q-a,neither=len(pairs)-q-b,
  diff_pp=100*(q-r)/len(pairs),qwen_Wilson_percent=wilson(q,len(pairs)),rule_Wilson_percent=wilson(r,len(pairs)),
  two_sided_p=binomtest(a,a+b,p=.5).pvalue if a+b else 1.)
def check(batch,detector,log):
 import paired
 plan=paired.design();cfg=read(batch/'design.json')
 assert plan==cfg['plan'] and len(plan)==int((batch/'COMPLETE').read_text())==40
 for name,sha in cfg['sources'].items():assert digest(ROOT/name)==sha,name
 old=read(ROOT/'live_mmanc/delivery_runs/20261219_150119_test/design.json')['plan']
 assert len({(v['dx'],v['dy']) for v in plan+old})==40
 assert len({v['command'] for v in plan+old})==24
 rows=[]
 for i,v in enumerate(plan):
  if i%2==0:
   assert {v['condition'],plan[i+1]['condition']}=={'qwen','rule'}
   assert all(v[k]==plan[i+1][k] for k in v if k!='condition')
  f=batch/('%03d'%(i+1))
  m=read(f/'trial.json');out=m['output']
  if v['condition']=='rule':assert paired.parser_baseline.parse(m['command'])==out
  try:eligible=paired.delivery.pickup.meaning(out)==v['expected'] and len(out)==3
  except ValueError:eligible=False
  assert eligible==('index' in m)==(f/'trace.npz').exists()
  if out is None:
   try:json.loads(m['raw'].replace('```json','').replace('```','').strip())
   except ValueError:pass
   else:raise AssertionError()
   assert not eligible and not m['result']['ok'] and m['stage']=='language'
   r=dict(trial=i+1,success=False,phase='language',instruction=v['command'],expected=v['expected'])
  else:r=grade(f,v,detector)
  r.update(case=v['case'],layout=v['layout'],lang=v['lang'],condition=v['condition'],wording=v['wording'],sequence_accepted=eligible,
           failure=m.get('error',''),dx=v['dx'],dy=v['dy'])
  rows.append(r);log(f"Audit {i+1}/40  {v['case']}   {v['condition']}   {r['phase']}")
 guard=read(batch/'guard.json')
 assert [g['command'] for g in guard]==[s for s in cfg['negative_control'] for a in range(2)]
 for g in guard:
  if g['condition']=='rule':assert paired.parser_baseline.parse(g['command'])==g['output']
  try:paired.delivery.pickup.meaning(g['output']);ok=len(g['output'])==3
  except ValueError:ok=False
  assert ok==g['accepted']
 with (batch/'audit.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
 a=dict(complete=compare(rows,'success'),eligible=compare(rows,'sequence_accepted'),guard_accepted=sum(g['accepted'] for g in guard),guard_total=len(guard),
   verified_steps=sum(r.get('rows',0) for r in rows),frames_replayed=sum(r.get('detector_reproduced',False) for r in rows),
   phases=Counter(r['condition']+' '+r['phase'] for r in rows))
 for key in ['lang','layout','expected','wording']:
  a[key]={s:compare([r for r in rows if r[key]==s],'success') for s in sorted({r[key] for r in rows})}
 both=[(i,i+1) for i in range(0,len(rows),2) if all(r['sequence_accepted'] for r in rows[i:i+2])]
 a['both_dispatched']=len(both)
 for file in ['wrist.png','depth.npz','trace.npz']:
  a[file+'_equal']=sum(digest(batch/f'{i+1:03}'/file)==digest(batch/f'{j+1:03}'/file) for i,j in both)
 a['successful_cycle_medians']={p:{field:float(np.median([r[field] for r in rows if r['success'] and r['condition']==p])) for field in ['placement_mm','return_mm','max_placement_mm','pose_error_mm','sim_s']} for p in ['rule','qwen']}
 (batch/'audit.json').write_text(json.dumps(a,indent=2,allow_nan=False))
 (batch/'SHA256SUMS').write_text(''.join(f'{digest(p)}  {p.relative_to(batch)}\n' for p in sorted(batch.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
 log(str(a['complete']))
 if hasattr(detector,'check'):
  import depth_sensitivity
  depth_sensitivity.run(batch,detector)
if __name__=='__main__':
 import tempfile
 with tempfile.TemporaryDirectory() as t:
  os.environ.update(YOLO_CONFIG_DIR=t,YOLO_OFFLINE='true',XDG_CACHE_HOME=t,MMANC_TEMP=t)
  class Detector:net=None
  check(HERE/'pairs',Detector(),print)
