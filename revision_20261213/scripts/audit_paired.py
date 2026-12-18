"""Recompute outcomes from the individual ROS episodes. Use command-level paired tests."""
import csv,hashlib,json,random,statistics as st
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.stats import rankdata,binomtest
D=Path(__file__).resolve().parents[1]/'data'
folder=D/'paired120'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
config=read(folder/'config.json')
assert config['coordinator']['prompt_sha256']==sha(D/'system_prompt.txt')
assert config['protocol']==sha(D.parent/'PAIRED_PROTOCOL.md')
assert config['source']==sha(D/'coordination_parse_trials.csv')
assert config['parser']==sha(D.parent/'scripts/parser_baseline.py')
assert config['script']==sha(D.parent/'scripts/run_paired.py')
assert config['coordinator']['inference_sha256']==sha(D.parent/'scripts/local_qwen.py')
sources=list(csv.DictReader((D/'coordination_parse_trials.csv').open(encoding='utf-8')))
assert len(sources)==60
first=['C1L','C2']*30
random.Random(20261218).shuffle(first)
rows=[]
def schema(seq):
    return isinstance(seq,list) and len(seq)>0 and all(
        isinstance(x,dict) and set(x)=={'action','target'} and x['action'] in ('NAVIGATE','DETECT','PICK')
        and isinstance(x['target'],str) and x['target'].strip() for x in seq)
for j in range(1,121):
    f=folder/f'{j:03}.json'
    r=read(f)
    c=r['condition']
    i=(j-1)//2
    assert c in ('C1L','C2') and (c==first[i])==(j%2==1)
    a=sources[i]
    assert r['schedule']==j and r['order']==i+1 and a['id']==r['id'] and int(a['rep'])==r['rep']
    assert r['command']==a['instruction'] and r['expected']==json.loads(a['expected']) and r['split']==a['split']
    initial=r['initial']
    assert np.linalg.norm(initial['robot'][:2])<.01 and abs(initial['robot'][2]-.08)<.02
    assert max(map(abs,initial['joints'][:6]))<.08
    h={'apple':.04,'cup':.05,'bottle':.075}[r['expected'][1]['target'] if len(r['expected'])>1 else 'apple']
    assert abs(initial['object_pose'][2]-(.68+h))<.003
    if c=='C1L':
        try:parsed=json.loads(r['raw'].replace('```json','').replace('```','').strip())
        except ValueError:parsed=None
        assert parsed==r['output']
    else:assert r['output']==json.loads(a['output'])
    if 'rgb_time' in r:
        assert r['rgb_time']==r['depth_time'] and f.with_suffix('.png').is_file()
    seq=r['output']
    ok=seq==r['expected']
    assert (r['stage']=='parse_error')==bool(not ok)
    assert r['stage']!='review_trajectory','Adjudicate the complete trace before analysis'
    assert r['success']==(r['stage'] in ('detection_complete','navigation_complete'))
    elapsed=r['end'][1]-r['start'][1]
    assert elapsed>=r['parser_s']>0 and r['interventions']==0
    target_mismatch=bool(schema(seq) and not ok and any(x['target']!=y['target'] for x,y in zip(seq,r['expected']) if x['action']==y['action']))
    rows.append(dict(schedule=j,pair=i+1,id=r['id'],rep=r['rep'],split=r['split'],condition=c,
        schema=schema(seq),correct=ok,target_mismatch=target_mismatch,completed=r['success'],stage=r['stage'],
        parser_s=r['parser_s'],wall_s=elapsed,sim_s=r['end'][0]-r['start'][0],interventions=r['interventions'],
        command=r['command'],response=r.get('raw',json.dumps(seq,ensure_ascii=False)),reset_attempt=r['reset_attempt']))
assert len(set((r['id'],r['rep'],r['condition']) for r in rows))==120
def group(c,prefix):
    sample=[r for r in rows if r['condition']==c and r['id'].startswith(prefix)]
    ids=sorted(set(r['id'] for r in sample))
    def agg(k,func):
        return [func([r[k] for r in sample if r['id']==i]) for i in ids]
    result={k:sum(int(r[k]) for r in sample) for k in ('schema','correct','completed','target_mismatch','interventions')}
    result.update(n=len(sample),stages=dict(Counter(r['stage'] for r in sample)),ids=ids)
    for k in ('completed','correct'):
        result[k+'_votes']=agg(k,sum)
        result[k+'_majority']=sum(x>=2 for x in result[k+'_votes'])
    for k in ('parser_s','wall_s'):
        v=[r[k] for r in sample]
        result[k]=dict(mean=st.mean(v),sd=st.stdev(v),median=st.median(v),medians=agg(k,st.median))
    return result
stats={c:{p or 'all':group(c,p) for p in ('ID','HO','')} for c in ['C1L','C2']}
A,B=[stats[c]['all'] for c in ['C1L','C2']]
assert A['ids']==B['ids'] and len(A['ids'])==20
test={}
for k in ('correct','completed'):
    a,b=[np.asarray(s[k+'_votes'])>=2 for s in [A,B]]
    x,y=int(sum(a&~b)),int(sum(~a&b))
    test[k]=dict(local_only=x,script_only=y,both=int(sum(a&b)),neither=int(sum(~a&~b)),
                 p=float(binomtest(x,x+y,.5).pvalue) if x+y else 1.)
delta=np.array(A['wall_s']['medians'])-np.array(B['wall_s']['medians'])
diff=delta[delta!=0]
rank2=np.rint(2*rankdata(abs(diff))).astype(int)
counts=Counter({0:1})
for rank in rank2:
    counts+=Counter({s+int(rank):n for s,n in counts.items()})
W2=int(min(rank2[diff>0].sum(),rank2[diff<0].sum()))
test['time']=dict(W=W2/2,n=len(diff),median_difference_s=float(np.median(delta)),
                  p=min(1.,2*sum(v for k,v in counts.items() if k<=W2)/2**len(diff)))
stats['tests']=test
stats['invalid_resets']=sum(r['reset_attempt']-1 for r in rows)
stats['images']=len(list(folder.glob('*.png')))
stats['interruptions']=len(list(folder.glob('*.invalid')))
with (D/'paired_trials.csv').open('w',encoding='utf-8',newline='') as fp:
    writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
(D/'paired_summary.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False))
print(json.dumps(test,indent=2))
for c in ['C1L','C2']:
    for p in ['ID','HO']:
        g=stats[c][p]
        print(c,p,g['schema'],g['correct'],g['completed'],g['stages'],g['parser_s']['mean'],g['wall_s']['mean'])
