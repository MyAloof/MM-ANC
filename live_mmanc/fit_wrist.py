"""Fine-tune the project YOLOv8n from physical Gazebo wrist-camera frames."""
from project import *
import navigate,wrist_rgbd as camera,shutil,time,json,gc
from PIL import Image
def view(S,i):
 x,y=S.tables['table1' if i else 'table2']
 a,b,c,d=Rot.from_euler('xyz',[0,.43,2.46]).as_quat()
 msg='camera { name: "user_camera" pose { position { x: %s y: %s z: 1.025 } orientation { x: %s y: %s z: %s w: %s } } }'%(x+1.03,y-1.12,a,b,c,d)
 subprocess.run(['gz','topic','-p','/gazebo/map_1_world/gui','-m',msg],timeout=6,check=True)
def fit(S):
 if S.bot is not None:raise RuntimeError('Reopen for calibration without the 7B model.')
 import torch
 from ultralytics import YOLO
 import cv2
 temp=S.tmp/('camera_fit_'+str(time.time_ns()));temp.mkdir()
 for k in ['images','labels']:
  for z in ['train','val']:(temp/k/z).mkdir(parents=True)
 rng=np.random.default_rng(20261219)
 samples=[]
 for i in [1,0]:
  S.note('Camera calibration: navigating to '+['apple','bottle'][i]+' for wrist views')
  S.reset(i,0.,0.);view(S,i)
  x,y=S.tables['table1' if i else 'table2']
  route=navigate.plan(S.tables,[x,y-.73]);S.view.path([[0,0]]+route)
  navigate.drive(S,route,1)
  prior=np.zeros(6)
  for j in range(24):
   v=j/23.
   q=np.array([-.108+.216*v,-.46+rng.uniform(-.023,.023),0,-.30,0,.22+.14*i+.049*np.sin(j*1.6)])
   S.step(2,int(np.max(abs(q-prior))/.00067)+145,q=q);prior=q
   rgb,dep,t=camera.sample(S,q,temp)
   R,G,B=rgb.astype(float).transpose(2,0,1)
   mask=((B>50)&(B>R*2.2)&(B>G*1.3)) if i else ((R>60)&(R>G*2.5)&(R>B*2.5))
   mask=mask&np.isfinite(dep)&(dep>.05)&(dep<.9)
   _,_,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8))
   x0,y0,w,h,pixels=map(int,max(stats[1:],key=lambda s:s[-1]))
   if pixels<600:raise ValueError('object out of frame')
   split='val' if j%6==2 else 'train'
   name=f'{i}_{j:02}'
   ann=f'{i} {(x0+w/2)/640:.8f} {(y0+h/2)/480:.8f} {w/640:.8f} {h/480:.8f}\n'
   samples.append(dict(name=name,split=split,joints=q.tolist(),stamp=t,box=[x0,y0,w,h],pixels=pixels))
   for k in range(1 if split=='val' else 4):
    path=f'{name}_{k}'
    img=rgb if not k else cv2.convertScaleAbs(rgb,alpha=rng.uniform(.72,1.17),beta=rng.uniform(-9,8))
    Image.fromarray(img).save(temp/'images'/split/(path+'.png'))
    (temp/'labels'/split/(path+'.txt')).write_text(ann)
   S.note(f'Gazebo  |  {name}  /  {split}  |  RGB-D pixels {pixels}   box {w} x {h}')
 S.net=None;gc.collect();torch.cuda.empty_cache();torch.set_num_threads(2)
 data=temp/'data.yaml';data.write_text(f'path: {temp}\ntrain: images/train\nval: images/val\nnames: [apple, bottle]\n')
 net=YOLO(str(world.WEIGHTS))
 def epoch(ctx):
  S.check();S.note(f"YOLOv8n CUDA    {ctx.epoch+1:02}/18    "+str({k:round(float(v),3) for k,v in ctx.metrics.items() if 'mAP' in k}))
 net.add_callback('on_fit_epoch_end',epoch)
 net.add_callback('on_train_batch_end',lambda ctx:S.check())
 S.note('Training YOLOv8n from src/yolo_detection/yolov8n.pt on actual wrist RGB-D views')
 net.train(data=str(data),epochs=18,device=0,imgsz=480,batch=12,workers=0,amp=False,cache=False,plots=False,
  save=True,project=str(temp/'run'),name='wrist',seed=20261219,optimizer='AdamW',lr0=.001,patience=18,verbose=False,
  pretrained=True,close_mosaic=5,mosaic=.28,hsv_h=.005,hsv_s=.15,hsv_v=.15,scale=.17,translate=.09)
 model=temp/'run/wrist/weights/best.pt'
 dest=DIR/'models';dest.mkdir(exist_ok=True)
 shutil.copyfile(model,dest/'wrist.pt');shutil.copyfile(temp/'run/wrist/results.csv',dest/'wrist_epochs.csv')
 (dest/'wrist_training.json').write_text(json.dumps(dict(source=sha(world.WEIGHTS),weights=sha(model),samples=samples),indent=2))
 del net;gc.collect();torch.cuda.empty_cache();S.note('Saved models/wrist.pt  |  40 training views + 8 development views')

