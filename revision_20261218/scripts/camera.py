"""Synthetic, calibrated overhead RGB-D sensor. No dynamics run in TinyRenderer."""
import numpy as np
import pybullet as pb
from scipy.optimize import least_squares
import ast
from world import ROOT,WEIGHTS
from scipy.spatial.transform import Rotation
W,H=640,480
EYE=np.array([.72,0.,.82])
FOV=55
F=.5*H/np.tan(np.radians(.5*FOV))
NEAR,FAR=.035,1.25
def render(center,support,height=.38):
    if not pb.isConnected():pb.connect(pb.DIRECT)
    pb.resetSimulation()
    def add(c,col,shape,**kwargs):
        v=pb.createVisualShape(shape,rgbaColor=col,specularColor=[.1]*3,**kwargs)
        pb.createMultiBody(baseVisualShapeIndex=v,basePosition=c)
    add([.72,0.,-.01],[.31,.37,.40,1],pb.GEOM_BOX,halfExtents=[2,2,.01])
    add([*support,height/2],[.63,.57,.47,1],pb.GEOM_BOX,halfExtents=[.08,.08,height/2])
    i,j=np.mgrid[0:33,0:64]
    theta=i*np.pi/32
    phi=j*np.pi/32
    n=np.stack([np.sin(theta)*np.cos(phi),np.sin(theta)*np.sin(phi),np.cos(theta)],axis=2).reshape(-1,3)
    a=(i*64+j)[:-1].flatten();b=a-a%64+(a+1)%64
    faces=np.stack([a,a+64,b,b,a+64,b+64],axis=1).flatten()
    add(center,[.95,.02,.02,1],pb.GEOM_MESH,vertices=.04*n,indices=faces,normals=n)
    view=pb.computeViewMatrix(EYE,EYE-[0,0,1],[0,1,0])
    proj=pb.computeProjectionMatrixFOV(FOV,W/H,NEAR,FAR)
    _,_,rgba,buf,_=pb.getCameraImage(W,H,view,proj,renderer=pb.ER_TINY_RENDERER,
        lightDirection=[.4,-.6,1.],shadow=1,flags=pb.ER_NO_SEGMENTATION_MASK)
    depth=FAR*NEAR/(FAR-(FAR-NEAR)*buf)
    return rgba[:,:,:3].copy(),depth
def classifier():
    from ultralytics import YOLO
    import torch,sys
    assert 'miniconda3/envs/pytorch/' in sys.executable and torch.cuda.is_available()
    m=YOLO(str(WEIGHTS)).to(0)
    w=ast.parse((ROOT/'src/yolo_detection/scripts/yolo_detector.py').read_text(encoding='utf-8-sig'))
    labels=next(ast.literal_eval(x.value) for x in w.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='YOLO_NAME_MAP')
    def candidates(rgb):
        bgr=rgb[:,:,::-1].copy()
        boxes=m.predict(bgr,conf=.10,device=0,verbose=False,imgsz=640)[0].boxes
        out=[]
        for b in boxes:
            n=m.names[int(b.cls.item())].lower()
            out.append([n,labels.get(n,n),float(b.conf.item()),list(map(int,b.xyxy[0].tolist()))])
        return out
    candidates(np.zeros((H,W,3),np.uint8))
    return candidates
def localize(rgb,depth,boxes,base):
    # The control policy receives an RGB-D observation and chassis odometry only.
    r,g,b=rgb.astype(int).transpose(2,0,1)
    for name,mapped,conf,(x0,y0,x1,y1) in boxes:
        if mapped!='apple':continue
        valid=(r>60)&(r>2*g)&(r>2*b)&(depth>NEAR)&(depth<FAR)
        y,x=np.where(valid[y0:y1,x0:x1])
        if len(x)<200:continue
        x=x[::8]+x0;y=y[::8]+y0
        d=depth[y,x]
        pts=EYE+np.stack([(x-W*.5)*d/F,(H*.5-1-y)*d/F,-d],1)
        init=np.median(pts,axis=0);init[2]-=.03
        fit=least_squares(lambda a:np.linalg.norm(pts-a,axis=1)-.04,init,loss='soft_l1',f_scale=.001)
        if np.median(abs(fit.fun))>.002:continue
        yaw=Rotation.from_quat(base[3:]).as_euler('xyz')[2]
        return Rotation.from_euler('z',-yaw).apply(fit.x-[base[0],base[1],0])
    return None
