"""Trace the first stopping phase and check original event windows, independent of motion plans."""
from pathlib import Path
from collections import Counter
import csv, json, re, math
import numpy as np
from scipy.spatial.transform import Rotation

D=Path(__file__).resolve().parents[1]/'data'
events=list(csv.DictReader((D/'controller_events.csv').open()))
rows=[]
for f in sorted((D/'stress50').glob('[0-9][0-9].json')):
    d=json.loads(f.read_text())
    assert f.stem==d['id']
    matches=[v for v in events if v['series']=='stress50' and v['order']==f.stem and 'GOAL_TOLERANCE_VIOLATED' in v['event']]
    phases=[v[2] for v in d.get('phases',[])]
    yaw=math.degrees(Rotation.from_quat(d['arrival'][3:]).as_euler('xyz')[2])
    assert abs(yaw-d['yaw_deg'])<1e-5
    row=dict(trial=f.stem,stage=d['stage'],phases=' > '.join(phases),yaw_deg=yaw,
             tolerance_event_s=None,joint=None,reported_goal_error=None,
             trace_samples=0,min_tcp_center_distance_m=None,peak_lift_m=None,close_sent='close' in phases,grade='Fail')
    if 'trace' in d:
        v=np.array(d['trace'])
        relative=np.linalg.norm(v[:,16:19],axis=1)
        assert np.allclose(relative,np.linalg.norm(v[:,2:5]-v[:,9:12],axis=1))
        row.update(trace_samples=len(v),min_tcp_center_distance_m=float(relative.min()),
                   peak_lift_m=float(v[:,4].max()-d['target_before'][2]))
        assert row['peak_lift_m']<.05 and not row['close_sent']
    else:
        assert d['stage']=='perception' and not phases
    if d['stage'] in ('execution_failure','home_failure'):
        assert len(matches)==1
        m=matches[0]
        t=float(m['sim_time'])
        assert d['start'][0]<=t<=d['end'][0]
        joint,error=re.search(r'(arm_\d_joint) goal error ([-.0-9]+)',m['event']).groups()
        row.update(joint=joint,tolerance_event_s=t,reported_goal_error=float(error))
    else:
        assert not matches
    rows.append(row)
assert len(rows)==50
with (D/'grasp_quality.csv').open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(Counter(r['joint'] for r in rows if r['joint']),Counter(r['phases'] for r in rows))
print('Smallest sampled TCP-to-sphere-center distance in m:', min(r['min_tcp_center_distance_m'] for r in rows if r['trace_samples']))
