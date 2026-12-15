"""New single-target RGB benchmark. COCO weights only; no fitting, no network downloads."""
from pathlib import Path
import hashlib,json,sys,ast
from collections import Counter
import numpy as np,torch,torchvision,ultralytics
from torchvision.models import detection as det
from PIL import Image
from ultralytics import YOLO
R=Path(__file__).resolve().parents[1];D=R/'data';P=R.parent/'src/yolo_detection';H=Path(torch.hub.get_dir())/'checkpoints'
assert 'miniconda3/envs/pytorch/' in sys.executable and torch.cuda.is_available()
frames=json.loads((D/'frame_index.json').read_text())['frames'];assert frames
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=ast.parse((P/'scripts/yolo_detector.py').read_text());mapper=next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='YOLO_NAME_MAP')
images={}
for i,v in frames.items():
 f=D/v['file'];assert sha(f)==v['sha256'];images[i]=np.array(Image.open(f).convert('RGB'))
def iou(a,b):
 x,y,z,w=a;u,v,s,t=b;inter=max(0,min(z,s)-max(x,u))*max(0,min(w,t)-max(y,v));return inter/((z-x)*(w-y)+(s-u)*(t-v)-inter)
def score(i,boxes):
 out=[]
 for label,conf,box in boxes:
  if conf<.1:continue
  out.append(dict(label=label,mapped=mapper.get(label,label),confidence=conf,box=box,iou=iou(box,frames[i]['box'])))
 valid=[x for x in out if x['iou']>=.5]
 return dict(predictions=out,localized=bool(valid),raw_correct=any(x['label']==frames[i]['label'] for x in valid),mapped_correct=any(x['mapped']==frames[i]['label'] for x in valid))
summary={};details={}
def save(name,path,records):
 summary[name]={'file':path.name,'sha256':sha(path),'n':len(records),**{k:sum(v[k] for v in records.values()) for k in ('localized','raw_correct','mapped_correct')}}
 summary[name]['by_class']={}
 for k in ['apple','bottle','cup']:
  selected=[v for i,v in records.items() if frames[i]['label']==k]
  summary[name]['by_class'][k]={'n':len(selected),**{j:sum(v[j] for v in selected) for j in ('localized','raw_correct','mapped_correct')}}
 details[name]=records;print(name,summary[name])
with torch.inference_mode():
 for v in 'nsm':
  path=P/f'yolov8{v}.pt';assert path.exists();net=YOLO(str(path));net.to(0);records={}
  for i,im in images.items():
   res=net.predict(im[:,:,::-1].copy(),conf=.1,device=0,imgsz=640,verbose=False,augment=False)[0]
   records[i]=score(i,[(net.names[int(c)],p,[a,b,x,y]) for a,b,x,y,p,c in res.boxes.data.cpu().tolist()])
  save('YOLOv8'+v,path,records);del net;torch.cuda.empty_cache()
 for name,fn,w in [('SSD300 VGG16',det.ssd300_vgg16,det.SSD300_VGG16_Weights.DEFAULT),('Faster R-CNN MobileNetV3 Large FPN',det.fasterrcnn_mobilenet_v3_large_fpn,det.FasterRCNN_MobileNet_V3_Large_FPN_Weights.DEFAULT)]:
  path=H/Path(w.url).name;assert path.exists();net=fn(weights=w).cuda().eval();records={}
  for i,im in images.items():
   pred=net([torch.from_numpy(im).permute(2,0,1).float().cuda()/255])[0]
   records[i]=score(i,[(w.meta['categories'][c],p,b) for c,p,b in zip(*[pred[k].cpu().tolist() for k in ['labels','scores','boxes']])])
  save(name,path,records);del net;torch.cuda.empty_cache()
meta=dict(torch=torch.__version__,torchvision=torchvision.__version__,ultralytics=ultralytics.__version__,training=0,validation=0,test=len(frames),fine_tuning_epochs=0,lr=None,augmentation=False,confidence=.1,IoU=.5,classes='COCO; apple, bottle, cup geometry proxies',input='RGB; YOLO ndarray converted to BGR per predictor convention',models=summary)
(D/'detector_summary.json').write_text(json.dumps(meta,indent=2));(D/'detector_predictions.json').write_text(json.dumps(details,indent=1))

