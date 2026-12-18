"""Exploratory matched pad study. No alterations to the completed M/O/J sample."""
from pathlib import Path
import sys,json,numpy as np
import world,pads
from ramped import DIR,ROOT,sha,trial,classifier
D=DIR.parent
rng=np.random.default_rng(2026121837)
scenes=rng.uniform([.69,-.045,-.10],[.75,.045,.10],(50,3))
schedule=[]
for i,scene in enumerate(scenes):
    for key in rng.permutation(list('GVN' if i<10 else 'GV')):
        schedule.append(dict(id=key+'%02d'%(i+1),scene=list(scene),offset=[0.,0.,0.],open=bool(key=='N'),v_pad=bool(key!='V')))
if sys.argv[1]=='plan':
    print(json.dumps(schedule,indent=2))
    sys.exit()
assert schedule==json.loads((D/'pads_design.json').read_text())
lane=int(sys.argv[1])
exe=Path(sys.argv[2]).resolve()
out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=False)
cfg=json.loads((Path(sys.argv[4])/'config.json').read_text())
for f,h in cfg['inputs'].items():assert sha(ROOT/f)==h
assert sha(exe)==cfg['exe']
for f in [DIR/'ramped.py',DIR/'pads.py',DIR/'pad_study.py',D/'PADS.md',D/'pads_design.json']:
    cfg['inputs'][str(f.relative_to(ROOT))]=sha(f)
cfg['lane']=lane
(out/f'lane{lane}.json').write_text(json.dumps(cfg,indent=2))
net=classifier()
for e in schedule:
    if int(e['id'][1:])%2!=lane:continue
    world.box=pads.modified if e['v_pad'] else pads.original
    trial(str(exe),net,e,out/e['id'])
