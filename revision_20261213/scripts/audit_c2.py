"""Aggregate only written C2 execution records, checking the frozen parse archive."""
import csv,json,statistics as st,sys,hashlib
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[1];D=R/'data';run=D/'execution_c2'
read=lambda p:json.loads(p.read_text())
config=read(run/'config.json');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/'scripts/execute_c2.py')==config['script'] and sha(D/'coordination_parse_trials.csv')==config['source']
assert sha(R/'scripts/parser_baseline.py')==config['parser']
trials=list(csv.DictReader((D/'coordination_parse_trials.csv').open()));rows=[]
for f in sorted(run.glob('[0-9][0-9].json')):
 d=read(f);original=trials[int(f.stem)-1];assert d['id']==original['id'] and d['rep']==int(original['rep']) and int(f.stem)==len(rows)+1
 assert d['expected']==json.loads(original['expected']) and d['output']==json.loads(original['output'])
 assert (d['stage']=='parse_error')==(d['expected']!=d['output']) and d['stage']!='review_trajectory'
 if d['success']:
  assert d['stage'] in ('navigation_complete','detection_complete') and d['nav_status']==3
  if len(d['expected'])>1:assert d['pose_error_m']<=.10
 if 'pred' in d:assert d['rgb_time']==d['depth_time'] and f.with_suffix('.png').exists()
 if 'trace' in d:assert max(r[4] for r in d['trace'])-d['target_before'][2]<.05
 rows.append(dict(order=int(f.stem),id=d['id'],rep=d['rep'],split=d['split'],reset_attempt=d['reset_attempt'],task=d['expected'][-1]['action'],correct_sequence=d['expected']==d['output'],nav_status=d.get('nav_status'),stage=d['stage'],success=d['success'],wall_s=d['end'][1]-d['start'][1],sim_s=d['end'][0]-d['start'][0],parse_s=d['parser_s'],interventions=d['interventions'],yaw_deg=d.get('yaw_deg'),position_error_m=d.get('pose_error_m')))
summary={}
for key in ['in_distribution','external_adapted_english','all']:
 group=[r for r in rows if r['split']==key or key=='all']
 if len(group)<2:continue
 w=[g['wall_s'] for g in group];summary[key]=dict(n=len(group),completed=sum(g['success'] for g in group),correct=sum(g['correct_sequence'] for g in group),interventions=sum(g['interventions'] for g in group),wall_mean=st.mean(w),wall_sd=st.stdev(w),wall_median=st.median(w),sim_mean=st.mean(g['sim_s'] for g in group),stage=dict(Counter(g['stage'] for g in group)),tasks=dict(Counter(g['task'] for g in group)),invalid_resets=sum(g['reset_attempt']-1 for g in group))
print(json.dumps(summary,indent=2))
if '--preview' in sys.argv:sys.exit()
assert len(rows)==60 and not list(run.glob('*.invalid')) and len(set((r['id'],r['rep']) for r in rows))==60
assert summary['all']['invalid_resets']==(len((run/'resets.ndjson').read_text().splitlines()) if (run/'resets.ndjson').exists() else 0)
(D/'execution_summary.json').write_text(json.dumps(summary,indent=2))
with (D/'execution_trials.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
