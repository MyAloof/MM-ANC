"""Replay the frozen corpus; never overwrite the archived baseline run."""
from pathlib import Path
import argparse,json,csv,time,random,statistics,hashlib
import torch
from parser_baseline import parse
R=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('--output',type=Path,default=R/'data/replay');args=a.parse_args()
args.output.mkdir(parents=True,exist_ok=True)
dest=args.output/'parse_trials.csv'
if dest.exists():raise SystemExit('Output exists; choose a new --output directory.')
corpus=json.loads((R/'data/coordination_instructions.json').read_text(encoding='utf-8'))
queue=[(r,k) for r in corpus for k in range(1,4)];random.Random(20261213).shuffle(queue)
rows=[]
for order,(r,k) in enumerate(queue,1):
    t=time.perf_counter_ns();out=parse(r['instruction']);dt=(time.perf_counter_ns()-t)/1e9
    rows.append({'order':order,'id':r['id'],'split':r['split'],'rep':k,'instruction':r['instruction'],'output':json.dumps(out,ensure_ascii=False),'sequence_correct':out==r['expected'],'parse_latency_s':dt,'execution_status':'not_run'})
with dest.open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'pytorch':torch.__version__,'baseline_sha256':hashlib.sha256((R/'scripts/parser_baseline.py').read_bytes()).hexdigest(),'scope':'new replay, not the archived measurement','calls':len(rows),'sequence_correct':sum(x['sequence_correct'] for x in rows)}
(args.output/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(summary)
