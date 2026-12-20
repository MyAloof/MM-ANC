"""Horizontal analytical IK for the project series arm."""
import numpy as np
from world import chain,fk,Rot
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
