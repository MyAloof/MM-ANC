"""Read a completed trace. World object state is used solely for post-run scoring."""
import numpy as np
from scipy.spatial.transform import Rotation
def drift(a):
    r=Rotation.from_quat(a[:,19:23])
    pos=r.inv().apply(a[:,9:12]-a[:,16:19])
    rot=r.inv()*Rotation.from_quat(a[:,12:16])
    return [float(np.max(np.linalg.norm(pos-pos[0],axis=1))*1000),float(np.degrees((rot[0].inv()*rot).magnitude()).max())]
def assess(a,meta):
    assert np.isfinite(a).all() and np.array_equal(a[:,0],np.arange(1,len(a)+1))
    assert np.allclose(a[:,51],a[:,0]*.002,atol=1e-7) and np.all(np.diff(a[:,1])>=0)
    assert np.all(a[:,52]==meta['index'])
    assert np.max(np.abs(a[:,37:45]))<=.350001
    initial=a[a[:,1]==0][-1]
    rise=(a[:,11]-initial[11])*1000
    result={'phase':meta['stage'],'ok':False,'grade':'Fail','rows':len(a),'sim_s':float(a[-1,51]),'peak_mm':float(rise[a[:,1]>0].max(initial=0)),
            'wall_contact':int(a[:,49].sum()),'other_contact':int(a[:,67].sum()),'max_jaw_rad_s':float(abs(np.diff(a[:,32:34],axis=0)).max()*500)}
    def fail(why):result.update(phase=why);return result
    if meta.get('diagnostics','').strip():return fail('solver')
    collision=result['wall_contact'] or result['other_contact']
    if collision and meta['stage']!='hold_end':return fail('collision')
    if meta.get('pred') is not None:
        at=a[a[:,1]==2][-1]
        error=np.linalg.norm(at[9:12]-meta['pred'])
        result['pose_error_mm']=float(error*1000)
        if error>.01:return fail('wrong_pose')
    if meta['stage'] in ('navigation_complete','detection_complete'):result.update(ok=True,grade='N/A');return result
    if meta['stage']!='hold_end':return result
    h=a[a[:,1]==8];u=a[a[:,1]>=7]
    assert len(h)==2501 and abs(h[-1,51]-h[0,51]-5)<1e-6
    d,t=drift(u);hd,ht=drift(h)
    result.update(min_hold_mm=float(rise[-2501:].min()),drift_mm=d,turn_deg=t,hold_drift_mm=hd,hold_turn_deg=ht,
                  bilateral=int(np.all(h[:,45:47]>0,axis=1).sum()),support=int(np.any(h[:,47:49]>0,axis=1).sum()),
                  other_motion_mm=max(float(np.max(np.linalg.norm(a[1100:,k:k+3]-initial[k:k+3],axis=1))*1000) for k in [53]))
    ups=rise[a[:,1]>=7];lift=np.flatnonzero(ups>=50)
    if collision:return fail('collision')
    if not len(lift):return fail('no_lift')
    if result['min_hold_mm']<50 or np.min(ups[lift[0]:])<50:return fail('drop')
    if result['bilateral']!=2501 or result['support'] or result['other_motion_mm']>5:return fail('contact_check')
    result.update(ok=True,grade='Secure' if d<=10 and t<=10 else 'Marginal',phase='retained')
    return result
