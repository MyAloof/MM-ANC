"""Verify both randomized lanes and the paired contact comparison."""
import sys
from audit import *
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('output',type=Path)
p.add_argument('--replay',action='store_true');p.add_argument('--preview',action='store_true')
args=p.parse_args()
rerun=None
if args.replay:
    from camera import classifier
    rerun=classifier()
def source(lane):
    if (args.source/f'lane{lane}').is_dir():return args.source/f'lane{lane}'
    return zipfile.Path(args.source/f'lane{lane}.zip')
raw=[source(i) for i in range(2)]
for i in (0,1):
    c=load(raw[i]/f'lane{i}.json')
    assert c['lane']==i and c['protocol']==sha(D/'PROTOCOL.md')
    for f,h in c['inputs'].items():
        if args.replay or f.startswith(D.name+'/'):assert sha(D.parent/f)==h,f
design=load(D/'pads_design.json')
assert len({e['id'] for e in design})==len(design)==110
rows=[];match={}
for d in design:
    k=d['id'];i=int(k[1:]);lane=raw[i%2]
    assert d['open']==(k[0]=='N') and d['v_pad']==(k[0]!='V')
    assert d['scene']==match.setdefault(i,d['scene'])
    if args.preview and not (lane/(k+'.json')).is_file():continue
    r=measure(d,lane,rerun)
    r['pad']='faceted' if d['v_pad'] else 'flat'
    rows.append(r)
for p in 'GVN':
    a=[r for r in rows if r['id'][0]==p]
    print(p,len(a),Counter(r['grade'] for r in a),Counter(r['reason'] for r in a),Counter(r['from_lift'] for r in a))
if args.preview:sys.exit()
assert len(rows)==110 and len(match)==50
# Reuse the summary function by mapping G to primary, V to comparator, N to open.
s=summarize([dict(r,id={'G':'M','V':'J','N':'O'}[r['id'][0]]+r['id'][1:]) for r in rows])
stats={k:s[v] for k,v in zip('GVN','MJO')}
for key in 'VN':stats[key]['paired_with_G']=stats[key].pop('paired_with_M')
for key in 'GVN':
    sel=[r for r in rows if r['id'][0]==key]
    stats[key]['rate_above_0.351']=sum(r['max_gripper_rate']>.351 for r in sel)
print(stats['V']['paired_with_G'])
args.output.mkdir(exist_ok=True,parents=True)
with (args.output/'pad_trials.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(args.output/'pad_summary.json').write_text(json.dumps(stats,indent=2)+'\n')
