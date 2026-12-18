"""One independent Gazebo process per start. Run from WSL Miniconda pytorch."""
import json,sys,time,subprocess,os,tempfile,hashlib
from pathlib import Path
import numpy as np
from world import world,Rot,fk,chain,fmt,ROOT,URDF,WEIGHTS
from camera import render,classifier,localize
from PIL import Image
DIR=Path(__file__).resolve().parent
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def ik(point):
    # Horizontal approach, using shoulder, elbow and wrist pitch, plus shoulder yaw.
    x,y,z=point
    R=np.hypot(x,y)
    a=np.hypot(.018,.25);b=.18
    g=np.arctan2(.018,.25)
    h=z-.365;d=R-.129
    c=(d*d+h*h-a*a-b*b)/(2*a*b)
    if abs(c)>1:raise ValueError('out of reach')
    angle=np.arccos(c)
    t=np.arctan2(d,h)-np.arctan2(b*np.sin(angle),a+b*c)
    q2=-t-g;q4=g-angle
    q=np.array([-np.arctan2(y,x)+.0002/R,q2,0,q4,0,-np.pi/2-q2-q4])
    p,r=fk(q)
    if np.linalg.norm(p+r.apply([0,.129,0])-point)>.0001:raise ValueError('kinematic residual')
    if not all(lo<qj<hi for qj,(*_,lo,hi) in zip(q,chain)):raise ValueError('joint limit')
    return q
def trajectory(point):
    path=[ik(point+[0.,0.,z]) for z in np.linspace(.10,0,81)]
    if abs(np.diff(path,axis=0)).max()>.0139:raise ValueError('speed limit')
    return path
def heading(b):return float(Rot.from_quat(b[3:]).as_euler('xyz')[2])
def trial(ode,detector,design,out):
    t=time.monotonic()
    x,y,yaw=design['scene']
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp)
        w=temp/'bench.world';w.write_text(world(x,y,yaw))
        data=temp/'raw.bin'
        with subprocess.Popen([ode,str(w),str(data)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,stderr=(temp/'diagnostics').open('w')) as sim:
            def read():
                line=sim.stdout.readline()
                if not line.startswith('STATE '):raise RuntimeError(line)
                a=np.fromstring(line[6:],sep=' ')
                assert a.shape==(23,) and np.isfinite(a).all()
                return a[1:8],a[8:15],a[15:]
            def step(phase,n,vel=(0.,0.,0.),q=(0.,)*6,grip=.69):
                sim.stdin.write(f'{n} {phase} '+fmt([*vel,*q,grip])+'\n');sim.stdin.flush()
                return read()
            try:
                read()
                base,ball,joints=step(0,1100)
                assert abs(ball[2]-.42)<.001 and np.linalg.norm(base[:2])<.001 and max(abs(joints[:6]))<.005
                info=dict(**design,initial=[base.tolist(),ball.tolist(),joints.tolist()],stage='navigation')
                for _ in range(160):
                    dx=.32-base[0];dy=-base[1];dist=np.hypot(dx,dy)
                    if dist<.003:break
                    theta=heading(base);err=np.arctan2(dy,dx)-theta
                    v=min(.15,dist*min(.8,.4+2*dist))
                    wz=np.clip(.8*np.arctan2(np.sin(err),np.cos(err)),-.5,.5)
                    base,_,_=step(1,25,[v*np.cos(theta),v*np.sin(theta),wz])
                base,_,_=step(2,100)
                for _ in range(60):
                    theta=heading(base)
                    if abs(theta)<.02:break
                    base,_,_=step(2,25,[0.,0.,np.clip(-3*theta,-.6,.6)])
                base,ball,_=step(2,175)
                info.update(arrival=base.tolist(),heading_deg=np.degrees(heading(base)),error_cm=float(100*np.hypot(base[0]-.32,base[1])))
                if info['error_cm']<=1.5 and abs(heading(base))<=.06:
                    info['stage']='perception'
                    rgb,depth=render(ball[:3],[x,y])
                    Image.fromarray(rgb).save(out.with_suffix('.png'))
                    np.savez_compressed(out.with_suffix('.depth.npz'),z=depth)
                    boxes=detector(rgb);info['boxes']=boxes
                    pred=localize(rgb,depth,boxes,base)
                    if pred is not None:
                        pred=pred+np.array(design['offset'])
                        info.update(stage='ik',pred=pred.tolist())
                        try:path=trajectory(pred)
                        except ValueError as exc:info['rejected']=str(exc)
                        else:
                            # One pregrasp, vertical descent, one closure, lift and hold.
                            step(3,3100,q=path[0])
                            for q in path[1:]:step(4,20,q=q)
                            step(4,150,q=q)
                            target=.69 if design['open'] else .16
                            step(5,1050,q=q,grip=target)
                            for q in path[-2::-1]:step(6,20,q=q,grip=target)
                            step(6,150,q=q,grip=target)
                            step(7,2501,q=q,grip=target)
                            info.update(stage='hold_end')
                sim.stdin.write('0 0\n');sim.stdin.flush()
                assert sim.wait(timeout=10)==0
            finally:
                if sim.poll() is None:sim.kill()
        info['diagnostics']=(temp/'diagnostics').read_text()
        a=np.fromfile(data).reshape(-1,52)
        assert np.isfinite(a).all()
        # Fixed point, retain every 2 ms step and every contact count.
        np.savez_compressed(out.with_suffix('.npz'),samples=np.rint(a*1e7).astype(np.int64).T)
        info.update(duration_s=float(a[-1,-1]),wall_s=time.monotonic()-t,rows=len(a))
        out.with_suffix('.json').write_text(json.dumps(info,indent=2))
        print(design['id'],info['stage'],info.get('boxes'),info.get('rejected'),info['error_cm'],a[:,11].max(),a[-1,9:12],a[-1,32:34],a[-1,45:51],flush=True)
        return a
if __name__=='__main__':
    exe=Path(sys.argv[1]).resolve()
    manifest=Path(sys.argv[2])
    dest=Path(sys.argv[3]);dest.mkdir(exist_ok=False,parents=True)
    paths=[DIR/f for f in ('run.py','ode.cc','camera.py','world.py')]+[URDF,WEIGHTS,ROOT/'src/yolo_detection/scripts/yolo_detector.py']+sorted((ROOT/'src/xarm_description/meshes').glob('arm_?_link.STL'))
    config=dict(protocol=sha(DIR.parent/'PROTOCOL.md'),inputs={str(f.relative_to(ROOT)):sha(f) for f in paths},exe=sha(exe),design=sha(manifest))
    (dest/'config.json').write_text(json.dumps(config,indent=2))
    model=classifier()
    for row in json.loads(manifest.read_text()):trial(str(exe),model,row,dest/row['id'])
