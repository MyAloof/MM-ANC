"""Freeze image selection independently of model outputs using known proxy colors."""
from pathlib import Path
from collections import Counter
import json,hashlib,sys
from PIL import Image,ImageDraw
import numpy as np
R=Path(__file__).resolve().parents[1];D=R/'data';frames={};excluded=[]
preview='--preview' in sys.argv
if not preview:assert (D/'execution_summary.json').exists() and (D/'stress_summary.json').exists()
for subset,prefix in [('stress50','S'),('execution_c2','C')]:
 for f in sorted((D/subset).glob('[0-9][0-9].json')):
  record=json.loads(f.read_text());pic=f.with_suffix('.png')
  if 'rgb_time' not in record:
   assert not pic.exists();excluded.append([prefix+f.stem,'no observation scheduled or reached']);continue
  assert record['rgb_time']==record['depth_time'] and pic.exists()
  kind='apple' if prefix=='S' else record['expected'][1]['target']
  rgb=np.asarray(Image.open(pic)).astype(int);r,g,b=rgb.transpose(2,0,1)
  masks={'apple':(r>=40)&(r>2*g)&(r>2*b),'bottle':(b>=40)&(b>2*r)&(b>2*g),'cup':(r>=40)&(g>=24)&(r>2*b)&(g>2*b)&(g>r*.5)}
  ys,xs=np.where(masks[kind]);key=prefix+f.stem
  if len(xs)<200:excluded.append([key,'fewer than 200 target-color pixels']);continue
  frames[key]=dict(file=str(pic.relative_to(D)),label=kind,sha256=hashlib.sha256(pic.read_bytes()).hexdigest(),box=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)],mask_pixels=len(xs))
print('eligible:',len(frames),Counter(v['label'] for v in frames.values()),'excluded:',excluded)
if not frames:sys.exit()
# QA contact sheet in scratch only; archived images remain unmodified.
(R/'scratch').mkdir(exist_ok=True)
for k in range(0,len(frames),25):
 board=Image.new('RGB',(1000,5*168),'white');draw=ImageDraw.Draw(board)
 for i,(name,v) in enumerate(list(frames.items())[k:k+25]):
  x=i%5*200;y=i//5*168;img=Image.open(D/v['file']).convert('RGB');ImageDraw.Draw(img).rectangle(v['box'],outline='#00ff90',width=3);board.paste(img.resize((200,150)),(x,y));draw.text((x+2,y+150),f"{name} | {v['label']} | {v['mask_pixels']}",fill='black')
 board.save(R/'scratch'/f'frames{k//25+1}.png')
if not preview:
 assert len(frames)+len(excluded)==110
 (D/'frame_index.json').write_text(json.dumps(dict(frames=frames,excluded=excluded),indent=2))
