"""Read-only study checks. Run from a clone with exact (unconverted) bytes."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf8'))
def rows(f):
 with f.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def verify(d):
 for line in (d/'SHA256SUMS').read_text().splitlines():
  h,name=line.split('  ',1)
  assert digest(d/name)==h,name
def sources(d):
 for k,h in read(d/'design.json')['sources'].items():
  choices=[d/'snapshot'/k,HERE/'inputs'/k,ROOT/k]
  src=next(p for p in choices if p.exists())
  assert digest(src)==h,k
def historical():
 nav=rows(ROOT/'revision_20261213/data/raw/chassis_multiscenario_stats.csv')
 t=rows(HERE/'Table_S1.csv')
 assert len(nav)==180 and len(t)==18
 for r in t:
  x=[v for v in nav if v['Scenario'].startswith(r['scene']) and v['Algorithm']==r['algorithm'] and v['Iteration'] not in r['excluded'].split()]
  import statistics
  assert len(x)==int(r['n'])
  e=[math.hypot(float(z['Final_X'])-float(z['Target_X']),float(z['Final_Y'])-float(z['Target_Y']))*100 for z in x]
  assert abs(statistics.mean(e)-float(r['mean_cm']))<1e-9 and abs(statistics.stdev(e)-float(r['sd_cm']))<1e-9
  assert abs(statistics.mean(float(z['Time_s']) for z in x)-float(r['mean_s']))<1e-9
  if r['algorithm']=='Ours_PID' and r['mask']=='all':assert min(e)>.3 and max(e)<=1
 a=rows(ROOT/'revision_20261218/data/trials.csv')
 b=rows(ROOT/'revision_20261218/data/pad_trials.csv')
 assert len(a)==80 and len(b)==110
 assert all(r['grade']=='Secure' and r['from_lift']=='Marginal' for r in a if r['id'][0] in 'MJ')
 layouts=lambda c:{(r['x_m'],r['y_m'],r['yaw_rad']):r['from_lift'] for r in b if r['id'].startswith(c)}
 faceted,flat=layouts('G'),layouts('V')
 assert len(faceted)==50 and faceted.keys()==flat.keys()
 assert set(faceted.values())=={'Secure'} and set(flat.values())=={'Fail'}
 print('180 historical endpoints, all 18 summaries, 80 acquisition and 110 ramped tests checked')
def delivery():
 batches=sorted((ROOT/'live_mmanc/delivery_runs').glob('20261219_*_test'))
 a,b=batches
 for d in batches:
  verify(d);sources(d)
  s=rows(d/'audit.csv')
  assert len(s)==20 and sum(int(r['rows']) for r in s)==1573952
  assert [int(r['trial']) for r in s if r['success']!='True']==[12]
 plan=read(a/'design.json')['plan'];cmd={x['command'] for x in plan}
 assert plan==read(b/'design.json')['plan'] and len(cmd)==4
 for name,count in [('depth.npz',20),('wrist.png',20),('trace.npz',19)]:
  assert sum(digest(a/f'{k:03}'/name)==digest(b/f'{k:03}'/name) for k in range(1,21))==count
 pair=rows(ROOT/'revision_20261213/data/paired_trials.csv')
 assert len(pair)==120
 for cond,n in [('C1L',54),('C2',57)]:
  g=[r for r in pair if r['condition']==cond]
  assert len(g)==60 and sum(r['correct']=='True' for r in g)==n and sum(r['completed']=='True' for r in g)==6
  x=[r for r in g if r['command'] in cmd]
  assert len(x)==12 and set(r['id'] for r in x)=={'ID08','ID10','HO01','HO05'}
  assert all(r['stage']=='no_target_pose' and r['correct']=='True' for r in x)
 print('Parser overlap and both complete 20-layout batches checked')
def new_data():
 for name,n in [('pairs',40),('nav',96)]:
  d=HERE/name
  verify(d);sources(d)
  a=rows(d/'audit.csv');plan=read(d/'design.json')['plan']
  assert len(a)==len(plan)==n
  for i,(p,r) in enumerate(zip(plan,a),1):
   m=read(d/f'{i:03}'/'trial.json')
   assert int(r['trial'])==i and all(m[k]==v for k,v in p.items())
   if name=='pairs':
    assert r['case']==p['case'] and r['condition']==p['condition'] and (r['success']=='True')==m['result']['ok']
   else:
    assert r['block']==p['block'] and r['control']==p['control'] and abs(float(r['world_mm'])-m['error_mm'])<1e-7
  print(name,n,'rows',Counter((r['condition'],r['phase']) if name=='pairs' else (r['control'],r['reason']) for r in a))
 c=read(HERE/'nav/continuation.json')
 assert c['after']==88 and c['design']==digest(HERE/'nav/design.json')
 assert digest(HERE/'resume_nav.py')==c['source']
 assert hashlib.sha256((HERE/'matched_nav.py').read_bytes()+(HERE/'nav/continuation_dispatcher.txt').read_bytes()).hexdigest()==c['loaded_source']
 noise=rows(HERE/'Table_S4.csv')
 assert len(noise)==31*len(read(HERE/'noise_design.json')['sources'])
if __name__=='__main__':
 historical();delivery();new_data()
