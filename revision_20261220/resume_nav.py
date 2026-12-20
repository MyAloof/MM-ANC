"""Resume a protocol at a boundary before any reset for the next trial.
Invoked from the same visible review_ui through a temporary import in matched_nav.
The optimizer and trial functions are unchanged. Only the dispatcher is extended.
"""
def resume(S):
 import matched_nav as m
 import json,subprocess
 from pathlib import Path
 d=m.HERE/'nav'
 spec=json.loads((d/'design.json').read_text())
 assert spec['world']==S.world_hash
 assert (spec['seed'],spec['plan'])==m.schedule(False)
 assert not (d/'COMPLETE').exists()
 script=Path(m.__file__);extension=(m.HERE/'resume_nav.py')
 raw=script.read_bytes()
 import hashlib
 assert hashlib.sha256(raw.split(b'# continuation dispatcher')[0]).hexdigest()==spec['sources']['revision_20261220/matched_nav.py']
 for k,h in spec['sources'].items():
  if k!='revision_20261220/matched_nav.py':assert m.sha(m.ROOT/k)==h
 n=len(list(d.glob('*/trial.json')))
 assert n>=88 and n<96
 for j in range(1,n+1):
  folder=d/f'{j:03}';a=json.loads((folder/'trial.json').read_text())
  assert all(a[k]==v for k,v in spec['plan'][j-1].items()) and (folder/'states.npz').is_file()
 assert not (d/f'{n+1:03}').exists()
 with m.bridge(S) as (p,look):
  assert spec['lookahead']==look
  info=dict(after=n,reason='Gazebo camera topic timeout before reset for 089. No in-progress trial, skipped start or replacement.',source=m.sha(extension),loaded_source=m.sha(script),design=m.sha(d/'design.json'),world=S.world_hash)
  for j,v in enumerate(spec['plan'][n:],n+1):
   S.check();S.note(f"Resumed   {j}/96   {v['block']}  {v['control']}")
   if (j-1)%4==0:
    try:m.viewport.look([v['goal'][0]/2,v['goal'][1]/2,.25],[1.25,-1.65,3.8])
    except subprocess.TimeoutExpired:
     S.check();S.note('Camera adjustment timed out, retaining current 3D view')
     info.setdefault('camera_timeout',[]).append(j)
   (d/'continuation.json').write_text(json.dumps(info,indent=2))
   m.run(S,p,v,d/f'{j:03}')
  (d/'COMPLETE').write_text('96')
  S.note('Completed 96 starts  |  nav')
