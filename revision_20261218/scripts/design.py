"""Emit the complete study schedule including controls, without running the robot."""
import numpy as np,json
rng=np.random.default_rng(2026121809)
def row(id,scene,offset=(0.,0.,0.),open=False):
    return dict(id=id,scene=list(scene),offset=list(offset),open=open)
main=[row('M%02d'%(i+1),a) for i,a in enumerate(rng.uniform([.69,-.045,-.10],[.75,.045,.10],(50,3)))]
ctrl=[row('O'+m['id'][1:],m['scene'],open=True) for m in main[:10]]
sens=[row('J'+m['id'][1:],m['scene'],rng.uniform(-.005,.005,3)) for m in main[:20]]
print(json.dumps(main+ctrl+sens,indent=2))
