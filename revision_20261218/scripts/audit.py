"""Re-score the entire locked design without trusting service flags. WSL pytorch."""
import argparse,json,csv,io,hashlib,zipfile
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.stats import binomtest
from PIL import Image
D=Path(__file__).resolve().parents[1]
def load(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def wilson(x,n):
    z=1.959963984540054;p=x/n
    mid=(p+z*z/(2*n))/(1+z*z/n)
    h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [mid-h,mid+h]
def deviations(v):
    wrist=R.from_quat(v[:,19:23])
    # Translation is in the moving wrist frame. A constant TCP offset cancels.
    delta=wrist.inv().apply(v[:,9:12]-v[:,16:19])
    rel=wrist.inv()*R.from_quat(v[:,12:16])
    return float(np.linalg.norm(delta-delta[0],axis=1).max()*1000),float(np.degrees((rel[0].inv()*rel).magnitude()).max())
def measure(d,raw,rerun):
    f=raw/d['id']
    file=lambda ext:raw/(d['id']+ext)
    meta=load(file('.json'))
    assert all(meta[k]==v for k,v in d.items())
    a=np.load(io.BytesIO(file('.npz').read_bytes()))['samples'].T/1e7
    assert np.isfinite(a).all() and a.shape==(meta['rows'],52)
    assert np.array_equal(a[:,0],np.arange(1,len(a)+1)) and np.max(abs(a[:,51]-a[:,0]*.002))<1e-7
    assert np.min(np.diff(a[:,1]))>=0 and np.max(abs(a[:,37:45]))<=.350001
    for k in [5,12,19]:assert abs(np.linalg.norm(a[:,k:k+4],axis=1)-1).max()<1e-6
    initial=a[a[:,1]==0][-1]
    x,y,yaw=d['scene']
    assert np.linalg.norm(initial[9:12]-[x,y,.42])<.001
    assert abs(R.from_quat(initial[5:9]).as_euler('xyz')[2]-yaw)<.00001
    arr=a[a[:,1]==2][-1]
    angle=float(np.degrees(R.from_quat(arr[5:9]).as_euler('xyz')[2]))
    err=float(np.linalg.norm(arr[2:4]-[.32,0])*100)
    assert abs(angle-meta['heading_deg'])<.0001 and abs(err-meta['error_cm'])<.0002
    lift=(a[:,11]-initial[11])*1000
    first=meta.get('boxes',[])
    row=dict(id=d['id'],x_m=x,y_m=y,yaw_rad=yaw,abs_heading_deg=abs(angle),heading_deg=angle,
        error_cm=err,top_label=first[0][0] if first else '',top_conf=first[0][2] if first else None,
        usable_pose='pred' in meta,pose_error_mm=None,stage=meta['stage'],solver_messages=bool(meta['diagnostics']),
        samples=len(a),sim_s=a[-1,51],max_lift_mm=float(lift[1100:].max()),min_hold_mm=None,
        bilateral_steps=0,supported_steps=0,hold_drift_mm=None,hold_deg=None,lift_drift_mm=None,lift_deg=None,
        max_penetration_mm=float(a[:,50].max()*1e3),table_contacts=int(a[:,49].sum()),
        max_arm_rate=float(np.abs(np.diff(a[:,26:32],axis=0)).max()*500),
        max_gripper_rate=float(np.abs(np.diff(a[:,32:34],axis=0)).max()*500),
        grade='Fail',from_lift='Fail',reason=meta['stage'])
    if 'boxes' in meta:
        assert err<1.5002 and abs(angle)<np.degrees(.06)+.0001
        rgb=np.array(Image.open(io.BytesIO(file('.png').read_bytes())))
        depth=np.load(io.BytesIO(file('.depth.npz').read_bytes()))['z']
        assert rgb.shape==(480,640,3) and depth.shape==(480,640) and np.isfinite(depth).all()
        if rerun:
            from camera import localize
            boxes=rerun(rgb)
            assert len(boxes)==len(first)
            for b,c in zip(boxes,first):
                assert b[:2]==c[:2] and abs(b[2]-c[2])<1e-4 and max(abs(np.subtract(b[3],c[3])))<=1
            pred=localize(rgb,depth,boxes,meta['arrival'])
            if pred is None:assert 'pred' not in meta
            else:assert np.linalg.norm(pred+np.array(d['offset'])-meta['pred'])<1e-5
    if 'pred' in meta:
        assert any(b[1]=='apple' and b[2]>=.10 for b in first)
        target=R.from_euler('z',np.deg2rad(angle)).apply(meta['pred'])+[arr[2],arr[3],0.]
        row['pose_error_mm']=float(1000*np.linalg.norm(target-arr[9:12]))
    if meta['stage']!='hold_end':
        assert not np.any(a[:,1]>=3)
        return row
    assert 'pred' in meta and np.array_equal(np.unique(a[:,1]),np.arange(8))
    h=a[a[:,1]==7]
    assert len(h)==2501 and abs(h[-1,-1]-h[0,-1]-5)<1e-6
    close=a[a[:,1]==5]; assert len(close)==(1134 if "v_pad" in d else 1050)
    if d['open']:assert min(a[a[:,1]>=5,32:34].ravel())>.68
    else:assert close[:,43:45].min()<-.1
    full=a[a[:,1]>=6]
    hd,ha=deviations(h);ld,la=deviations(full)
    both=int(np.sum(np.all(h[:,45:47]>0,axis=1)))
    support=int(np.sum(np.any(h[:,47:49]>0,axis=1)))
    up=lift[a[:,1]>=6];above=np.flatnonzero(up>=50)
    row.update(min_hold_mm=float(lift[-len(h):].min()),bilateral_steps=both,supported_steps=support,
               hold_drift_mm=hd,hold_deg=ha,lift_drift_mm=ld,lift_deg=la)
    if meta['diagnostics']:row['reason']='solver'
    elif not len(above):row['reason']='no_lift'
    elif row['min_hold_mm']<50 or up[above[0]:].min()<50:row['reason']='drop'
    elif support or both!=len(h):row['reason']='contact_check'
    else:
        row.update(grade='Secure' if hd<=10 and ha<=10 else 'Marginal',
                   from_lift='Secure' if ld<=10 and la<=10 else 'Marginal',reason='retained')
    return row
def summarize(rows):
    results={}
    for prefix in 'MOJ':
        a=[r for r in rows if r['id'][0]==prefix]
        if not a:continue
        n=len(a);x=sum(r['grade']!='Fail' for r in a)
        d=dict(n=n,retained=x,wilson=wilson(x,n),sample_count=sum(r['samples'] for r in a),
               warnings=sum(int(r['solver_messages']) for r in a))
        for k in ('grade','from_lift','stage','reason','top_label'):
            d[k]=dict(Counter(r[k] for r in a))
        for k in ('abs_heading_deg','error_cm','pose_error_mm','min_hold_mm','max_lift_mm','hold_drift_mm','hold_deg','lift_drift_mm','lift_deg','bilateral_steps','supported_steps','table_contacts','max_penetration_mm','max_arm_rate','max_gripper_rate','sim_s'):
            v=np.array([r[k] for r in a if r[k] is not None])
            if len(v):d[k]=dict(n=len(v),mean=float(v.mean()),sd=float(v.std(ddof=1)) if len(v)>1 else None,min=float(v.min()),max=float(v.max()))
        results[prefix]=d
    byid={r['id']:r for r in rows}
    for prefix in 'OJ':
        b=[r for r in rows if r['id'].startswith(prefix)]
        if not b:continue
        u=v=0
        for r in b:
            m=byid['M'+r['id'][1:]]
            assert all(m[k]==r[k] for k in ('x_m','y_m','yaw_rad'))
            diff=int(m['grade']!='Fail')-int(r['grade']!='Fail')
            u+=diff==1;v+=diff==-1
        results[prefix]['paired_with_M']={'main_only':u,'control_only':v,'p':float(binomtest(u,u+v,.5).pvalue) if u+v else 1.0}
    return results
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--replay',action='store_true');p.add_argument('--preview',action='store_true')
    args=p.parse_args()
    raw=args.source if args.source.is_dir() else zipfile.Path(args.source)
    cfg=load(raw/'config.json')
    assert sha(D/'PROTOCOL.md')==cfg['protocol'] and sha(D/'design.json')==cfg['design']
    rerun=None
    if args.replay:
        from camera import classifier
        rerun=classifier()
    for f,h in cfg['inputs'].items():
        if args.replay or f.startswith(D.name+'/'):assert sha(D.parent/f)==h,f
    design=load(D/'design.json')
    assert len(set(r['id'] for r in design))==len(design)==80
    rows=[]
    for d in design:
        if args.preview and not (raw/(d['id']+'.json')).is_file():break
        rows.append(measure(d,raw,rerun))
    stats=summarize(rows)
    for prefix,s in stats.items():print(prefix,s['n'],s['grade'],s['from_lift'],s['reason'],s['warnings'],s['wilson'])
    if not args.preview:
        assert len(rows)==80
        args.output.mkdir(parents=True,exist_ok=True)
        with (args.output/'trials.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        (args.output/'summary.json').write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__':main()
