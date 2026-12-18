"""Secondary replay of all compatible outputs from the earlier 120 runs."""
import csv,hashlib,json,sys,zipfile
from pathlib import Path
import numpy as np
from audit import measure,sha,load,D
A=D.parent/'revision_20261213'/'data'
def design():
    raw=A if (A/'paired120').is_dir() else zipfile.Path(A/'paired120.zip')
    source=raw/'paired120'
    hashes=load(A/'evidence_manifest.json')['new_series_sha256']
    rng=np.random.default_rng(2026121811)
    poses={};rows=[]
    for i in range(1,121):
        name=f'{i:03}.json'
        f=source/name
        assert sha(f)==hashes['data/paired120/'+name]
        s=load(f)
        if s['expected'][-1]!={'action':'PICK','target':'apple'}:continue
        key=(s['id'],s['rep'])
        if key not in poses:poses[key]=list(rng.uniform([.69,-.045,-.1],[.75,.045,.1]))
        # Exact-sequence gate as used in 2A. Only one action list is implemented by this fixture.
        gate=[{'action':'NAVIGATE','target':'桌子'},{'action':'DETECT','target':'apple'},{'action':'PICK','target':'apple'}]
        assert s['expected']==gate
        rows.append(dict(id='R'+name[:3],condition=s['condition'],command_id=s['id'],rep=s['rep'],
                         scene=poses[key],offset=[0.,0.,0.],open=False,dispatch=s['output']==gate,source_sha256=sha(f)))
    assert len(poses)==15 and len(rows)==30
    return rows
def main():
    mode=sys.argv[1]
    entries=design()
    if mode=='plan':
        print(json.dumps(entries,indent=2));return
    assert entries==load(D/'replay_design.json')
    dest=Path(sys.argv[2])
    if mode=='run':
        from run import trial,classifier
        dest.mkdir(parents=True,exist_ok=False)
        exe=Path(sys.argv[3]).resolve()
        cfg=load(Path(sys.argv[4])/'config.json')
        for f,h in cfg['inputs'].items():assert sha(D.parent/f)==h
        assert sha(exe)==cfg['exe']
        cfg.update(bridge=sha(Path(__file__)),replay=sha(D/'replay_design.json'),note=sha(D/'REPLAY.md'))
        (dest/'config.json').write_text(json.dumps(cfg,indent=2))
        net=classifier()
        for e in entries:
            path=dest/e['id']
            if e['dispatch']:trial(str(exe),net,e,path)
            else:path.with_suffix('.json').write_text(json.dumps(dict(**e,stage='sequence_rejected'),indent=2))
        return
    assert mode=='check'
    raw=dest if dest.is_dir() else zipfile.Path(dest)
    cfg=load(raw/'config.json')
    assert cfg['bridge']==sha(Path(__file__)) and cfg['replay']==sha(D/'replay_design.json') and cfg['note']==sha(D/'REPLAY.md')
    model=None
    if '--replay' in sys.argv:
        from camera import classifier
        model=classifier()
    writer=csv.writer(sys.stdout)
    writer.writerow(['id','condition','command_id','rep','dispatch','grade','from_lift','reason','min_hold_mm','hold_deg','lift_deg'])
    for e in entries:
        if not e['dispatch']:
            assert load(raw/(e['id']+'.json'))==dict(**e,stage='sequence_rejected')
            r=dict(grade='Fail',from_lift='Fail',reason='sequence_rejected')
        else:r=measure(e,raw,model)
        writer.writerow([e[k] for k in ('id','condition','command_id','rep','dispatch')]+[r.get(k) for k in ('grade','from_lift','reason','min_hold_mm','hold_deg','lift_deg')])
if __name__=='__main__':main()
