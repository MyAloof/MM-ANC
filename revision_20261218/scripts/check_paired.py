"""Second check of the paired study, independent of its summary CSV."""
from pathlib import Path
from collections import Counter
from scipy.stats import wilcoxon,binomtest
import numpy as np
import json,hashlib,zipfile,statistics
D=Path(__file__).resolve().parents[2]/'revision_20261213'
root=D/'data'
pack=zipfile.Path(root/'paired120.zip') if not (root/'paired120').is_dir() else root
paired=pack/'paired120'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
spec={i['id']:i for i in read(root/'coordination_instructions.json')}
expected=read(root/'evidence_manifest.json')
for f,h in expected['raw_data_sha256'].items():assert sha(root/'raw'/f)==h
for f,h in expected['new_series_sha256'].items():
    path=D/f if (D/f).is_file() else paired/Path(f).name
    assert sha(path)==h,f
rows=[read(paired/('%03d.json'%i)) for i in range(1,121)]
cond=['C1L','C2']
assert Counter((r['id'],r['condition'],r['rep']) for r in rows)==Counter((k,c,n) for k in spec for c in cond for n in [1,2,3])
assert Counter(r['condition'] for r in rows[::2])=={'C1L':30,'C2':30}
for a,b in zip(rows[::2],rows[1::2]):
    assert (a['id'],a['rep'])==(b['id'],b['rep']) and a['condition']!=b['condition']
for r in rows:
    command=spec[r['id']]
    assert r['expected']==command['expected'] and r['command']==command['instruction']
    assert r['interventions']==0 and r['reset_attempt']==1
    if r['condition']=='C1L':assert json.loads(r['raw'].replace('```json','').replace('```',''))==r['output']
    r['exact']=r['expected']==r['output']
    r['last']=r['expected'][-1]['action']
    assert r['success']==(r['stage']=='navigation_complete' and r['last']=='NAVIGATE')
    assert r['exact']==(r['stage']!='parse_error')
    assert 'trace' not in r
    r['elapsed']=r['end'][1]-r['start'][1]
    assert 0<r['parser_s']<=r['elapsed']
def agg(c,k):
    return np.array([statistics.median(r[k] for r in rows if r['condition']==c and r['id']==i) for i in spec])
report={}
for c in cond:
    subset=[r for r in rows if r['condition']==c]
    report[c]={}
    for act in ['NAVIGATE','DETECT','PICK','all']:
        s=[r for r in subset if r['last']==act or act=='all']
        report[c][act]=dict(n=len(s),exact=sum(r['exact'] for r in s),completed=sum(r['success'] for r in s),
            stages=dict(Counter(r['stage'] for r in s)),interventions=sum(r['interventions'] for r in s))
for k in ['exact','success']:
    a,b=[agg(c,k).astype(bool) for c in cond]
    x,y=int(sum(a&~b)),int(sum(~a&b))
    report[k]=dict(C1L_only=x,C2_only=y,p=float(binomtest(x,x+y).pvalue) if x+y else 1.0)
delta=agg('C1L','elapsed')-agg('C2','elapsed')
assert len(set(abs(delta)))==20 and all(delta)
w=wilcoxon(delta,method='exact')
report.update(W=float(w.statistic),p=float(w.pvalue),median_delta_s=float(np.median(delta)))
print(json.dumps(report,indent=2))
