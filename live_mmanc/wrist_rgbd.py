"""Acquisition from the original Gazebo wrist camera via ROS image topics."""
import time
from project import *
from PIL import Image
def sample(S,q,folder):
 cam=S.view.cam
 for _ in range(12):
  S.step(2,140,q=q);time.sleep(.16)
  if 'z' not in cam or 'rgb' not in cam:continue
  a,d=cam['rgb'],cam['z']
  if abs(a.header.stamp.to_sec()-d.header.stamp.to_sec())>.001 or abs(a.header.stamp.to_sec()-.002*S.st['tick'])>.28:continue
  assert a.encoding in ('rgb8','bgr8') and d.encoding=='32FC1',(a.encoding,d.encoding)
  rgb=np.frombuffer(a.data,np.uint8).reshape(a.height,a.width,3).copy()
  if a.encoding=='bgr8':rgb=rgb[:,:,::-1].copy()
  z=np.frombuffer(d.data,'<f4').reshape(d.height,d.width).copy()
  Image.fromarray(rgb).save(folder/'wrist.png');np.savez_compressed(folder/'depth.npz',depth=z)
  return rgb,z,a.header.stamp.to_sec()
 raise RuntimeError('No recent, synchronized wrist RGB-D pair')
def yolo(S,rgb,weights):
 import torch
 from ultralytics import YOLO
 torch.set_num_threads(2)
 if S.net is None or S.weights!=str(weights):
  S.net=YOLO(str(weights)).to(0);S.weights=str(weights)
 b=S.net.predict(rgb[:,:,::-1].copy(),imgsz=480,conf=.10,iou=.5,device=0,verbose=False)[0].boxes
 return [[S.net.names[int(t.cls.item())],float(t.conf.item()),t.xyxy[0].tolist()] for t in b]

import ast
from scipy.optimize import least_squares
def proposal(boxes,obj):
 tree=ast.parse((SRC/'yolo_detection/scripts/yolo_detector.py').read_text(encoding='utf-8-sig'))
 mapping=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='YOLO_NAME_MAP')
 for n,p,b in boxes:
  if p>=.25 and mapping.get(n,n)==obj and n in ('apple','sports ball','bottle','orange'):return b
def locate(rgb,depth,boxes,obj,wrist):
 rect=proposal(boxes,obj)
 if rect is None:raise ValueError('YOLO: no valid proposal for '+obj)
 x0,y0,x1,y1=map(round,rect)
 y,x=np.mgrid[max(y0-2,0):min(y1+3,480),max(x0-2,0):min(x1+3,640)]
 R,G,B=rgb[y,x].astype(float).transpose(2,0,1)
 color=((R>60)&(R>G*2.5)&(R>B*2.5)) if obj=='apple' else ((B>50)&(B>R*2.2)&(B>G*1.3))
 ok=color&np.isfinite(depth[y,x])&(depth[y,x]>.05)&(depth[y,x]<1.0)
 if int(ok.sum())<300:raise ValueError('Insufficient color and depth support')
 x=x[ok];y=y[ok];d=depth[y,x];f=320/math.tan(1.047/2)
 # Gazebo +X forward, +Y left and +Z up. Transform is the camera_joint in the Xacro.
 r=Rot.from_quat(wrist[3:]);o=wrist[:3]+r.apply([0,0,.09]);r=r*Rot.from_euler('y',.26)
 cloud=o+r.apply(np.stack([d,(319.5-x)*d/f,(239.5-y)*d/f],axis=1))
 if obj=='apple':
  points=cloud[::4];radius=.040
 else:
  points=cloud[(cloud[:,2]>.515)&(cloud[:,2]<.685),:2][::5];radius=.035
 if len(points)<90:raise ValueError('No object surface')
 fit=least_squares(lambda v:np.linalg.norm(points-v,axis=1)-radius,np.mean(points,axis=0),loss='soft_l1',f_scale=.001)
 if np.median(abs(fit.fun))>.0015:raise ValueError('Depth fit rejected')
 p=fit.x if obj=='apple' else np.r_[fit.x,np.percentile(cloud[:,2],99)-.10]
 if abs(p[2]-(.54 if obj=='apple' else .60))>.006:raise ValueError('Height out of range')
 return p
