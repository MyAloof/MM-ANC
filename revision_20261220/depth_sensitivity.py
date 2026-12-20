"""Post hoc simulated sensor-noise sensitivity. Does not actuate the arm or change scores."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'live_mmanc'))
import json,csv
import numpy as np
from PIL import Image
def run(root,interface):
 import wrist_rgbd as camera
 sources={}
 for f in sorted(root.glob('*/trial.json')):
  m=json.loads(f.read_text())
  if 'boxes' in m:sources.setdefault(m['case'],f.parent.name)
 doc=dict(sources=sources,seed=20032026,sd_mm=[0,.5,1.5,3.],draws=10,
          rule='First actual decision frame per case, with paired Gaussian fields across scales within a draw. Include original refusals. Acceptance and 3D center error <=10 mm vs synchronized simulated target. No motion or changes to the primary outcomes.')
 plan=HERE/'noise_design.json'
 if plan.exists():assert json.loads(plan.read_text())==doc
 else:plan.write_text(json.dumps(doc,indent=2))
 rng=np.random.default_rng(doc['seed']);rows=[]
 for name,index in sorted(sources.items()):
  f=root/index;m=json.loads((f/'trial.json').read_text())
  rgb=np.asarray(Image.open(f/'wrist.png').convert('RGB'))
  depth=np.load(f/'depth.npz')['depth'];arm=np.array(m['wrist'])
  tr=np.load(f/'trace.npz')['samples']
  pos=tr[9:12,np.flatnonzero(tr[1]==2*10**7)[-1]]*1e-7
  interface.note('Depth replay  |  '+name+'   '+m['expected']+'  |  recorded frames only')
  for j in range(doc['draws']):
   interface.check()
   noise=rng.standard_normal(size=depth.shape)
   for sd in doc['sd_mm']:
    if sd==0 and j:continue
    z=depth if sd==0 else (depth+noise*sd/1000).astype(depth.dtype)
    try:
     pred=camera.locate(rgb,z,m['boxes'],m['expected'],arm)
     err=float(np.linalg.norm(pred-pos)*1000);reason='accepted'
    except ValueError as ex:err=None;reason=str(ex)
    if sd==0:assert (err is not None)==('pred' in m)
    rows.append(dict(case=name,trial=index,object=m['expected'],sd_mm=sd,draw=j+1,decision=reason,error_mm=err,usable=int(err is not None and err<=10)))
 with (HERE/'Table_S4.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 for sd in doc['sd_mm']:
  v=[r['usable'] for r in rows if r['sd_mm']==sd]
  interface.note(f'Depth residual test  |  SD {sd} mm   usable {sum(v)}/{len(v)}')
if __name__=='__main__':
 class Console:
  note=staticmethod(print)
  check=staticmethod(lambda:None)
 run(HERE/'pairs',Console)
