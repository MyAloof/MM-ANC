import world
import numpy as np
original=world.box
def modified(i,c,size,yaw=0):
    if i!=5:return original(i,c,size,yaw)
    cols=[]
    for sign in (1,-1):
        a=sign*.22
        local_y=.004*(np.cos(a)-1)-.014*sign*np.sin(a)
        local_z=.004*np.sin(a)+.014*sign*np.cos(a)
        center=np.array(c)+[-np.sin(yaw)*local_y,np.cos(yaw)*local_y,local_z]
        shape=original('pad'+str(sign),center,[size[0],size[1],.028],yaw)
        cols.append(shape.replace(f' 0 0 {yaw}</pose>',f' {a} 0 {yaw}</pose>'))
    return ''.join(cols)
