"""Native X11 capture of the Gazebo and RViz rendering areas on WSLg."""
import ctypes as c,subprocess,time,re,math,json
from PIL import Image
from project import Rot
x=c.CDLL('libX11.so.6');P=c.c_void_p;I=c.c_int;U=c.c_ulong
x.XOpenDisplay.restype=P
class XImage(c.Structure):
 _fields_=[('width',I),('height',I),('offset',I),('fmt',I),('data',P),('byteorder',I),('unit',I),('bits',I),('pad',I),('depth',I),('stride',I),('bpp',I)]
x.XGetImage.restype=c.POINTER(XImage);x.XGetImage.argtypes=[P,U,I,I,I,I,U,I]
def snap(path,rv=False,whole=False):
 lines=subprocess.check_output(['xwininfo','-root','-tree'],text=True).splitlines()
 mark=' - RViz"' if rv else '"Gazebo"'
 ids=[int(v.split()[0],16) for v in lines if mark in v]
 if len(ids)!=1:raise ValueError('No unique 3D window')
 d=P(x.XOpenDisplay(None));im=None
 try:
  coords=(16,59,848,694) if rv else (270,71,676,633)
  if whole:coords=(0,0,880,780) if rv else (0,0,966,780)
  a,b,w,h=coords
  im=x.XGetImage(d,ids[0],a,b,w,h,0xffffffff,2)
  if not im:raise ValueError('No visible 3D view')
  v=im.contents
  assert v.bpp==32
  Image.frombytes('RGB',(w,h),c.string_at(v.data,h*v.stride),'raw','BGRX',v.stride).save(path)
 finally:
  if im:x.XDestroyImage(im)
  x.XCloseDisplay(d)
def look(center,delta):
 px,py,pz=[float(x+y) for x,y in zip(center,delta)]
 dx,dy,dz=delta
 a,b,c,d=Rot.from_euler('xyz',[0,math.atan2(dz,math.hypot(dx,dy)),math.atan2(-dy,-dx)]).as_quat()
 msg='camera { name: "user_camera" pose { position { x: %s y: %s z: %s } orientation { x: %s y: %s z: %s w: %s } } }'%(px,py,pz,a,b,c,d)
 subprocess.run(['gz','topic','-p','/gazebo/map_1_world/gui','-m',msg],timeout=7,check=True)
def shot(S,folder,key,center=None,delta=None):
 S.check()
 if center is not None:look(center,delta)
 time.sleep(.50)
 snap(folder/(key+'.png'),center is None)
 rec=dict(label=key,tick=S.st['tick'],view='RViz' if center is None else 'Gazebo',focus=None if center is None else list(center),offset=delta)
 with (folder/'views.jsonl').open('a') as f:f.write(json.dumps(rec)+'\n')

