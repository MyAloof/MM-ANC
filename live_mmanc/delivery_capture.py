"""Capture just the three WSLg simulator windows during the first two new trials."""
import ctypes as c,subprocess,time,re,sys,os,tempfile,tkinter as tk
from pathlib import Path
import numpy as np
DIR=Path(__file__).resolve().parent
assert 'miniconda3/envs/pytorch/' in sys.executable and 'microsoft' in os.uname().release.lower()
x=c.CDLL('libX11.so.6');P=c.c_void_p;I=c.c_int;U=c.c_ulong
x.XOpenDisplay.restype=P
d=P(x.XOpenDisplay(None));assert d
class XImage(c.Structure):
 _fields_=[('width',I),('height',I),('offset',I),('fmt',I),('data',P),('byteorder',I),('unit',I),('bits',I),('pad',I),('depth',I),('stride',I),('bpp',I)]
x.XGetImage.restype=c.POINTER(XImage)
x.XGetImage.argtypes=[P,U,I,I,I,I,U,I]
def targets():
 tree=subprocess.check_output(['xwininfo','-root','-tree'],text=True)
 ids=[]
 for titles,w,h in [(('Gazebo',),966,780),(('project.rviz* - RViz','project.rviz - RViz'),880,780),(('MM-ANC | 3D control',),1470,142)]:
  hits=[l for l in tree.splitlines() if any('"'+n+'"' in l for n in titles) and f'{w}x{h}+' in l]
  if len(hits)!=1:raise RuntimeError('Window unavailable or resized')
  wd=int(hits[0].split()[0],16)
  desc=subprocess.check_output(['xwininfo','-id',hex(wd)],text=True)
  if 'IsViewable' not in desc:raise RuntimeError('Restore all 3 windows')
  ids.append((wd,w,h))
 return ids
def grab(dest,window):
 wd,w,h=window
 im=x.XGetImage(d,wd,0,0,w,h,0xffffffff,2)
 if not im:raise RuntimeError('Window not visible')
 try:
  info=im.contents
  assert info.bpp==32 and info.stride==4*w
  buf=(c.c_uint8*(w*h*4)).from_address(info.data)
  dest[:]=np.ctypeslib.as_array(buf).reshape(h,w,4)
 finally:x.XDestroyImage(im)
r=tk.Tk();r.title('MM-ANC | Capture');r.geometry('296x128+1594+848')
r.configure(bg='#101f33');r.resizable(False,False)
tk.Label(r,text='Gazebo + RViz + MM-ANC',bg='#101f33',fg='#deefff',font=('DejaVu Sans',12,'bold')).pack(pady=8)
status=tk.Label(r,bg='#101f33',fg='#8cedd1',font=('DejaVu Sans',11));status.pack()
stopped=False
def stop():
 global stopped
 stopped=True
btn=tk.Button(r,text='Cancel',command=stop,relief='flat',width=16,bg='#97ddd2',font=('DejaVu Sans',11));btn.pack(pady=9)
r.protocol('WM_DELETE_WINDOW',stop)
def say(s):status.config(text=s);r.update()
def record():
 initial=set((DIR/'delivery_runs').glob('*_test'))
 ids=targets()
 say('Armed for next validation')
 start=time.monotonic()
 while not stopped and time.monotonic()-start<240:
  batch=sorted(set((DIR/'delivery_runs').glob('*_test'))-initial)
  if len(batch)==1:break
  time.sleep(.12);r.update()
 else:return
 folder=batch[0];dest=folder/'Delivery_Gazebo_RViz_001-002.mp4'
 if dest.exists():raise FileExistsError(dest)
 with tempfile.TemporaryDirectory(prefix='mmanc-capture-') as tmp:
  out=Path(tmp)/'live.mp4'
  proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','bgr0','-video_size','1846x922','-framerate','15',
    '-use_wallclock_as_timestamps','1','-i','pipe:0','-an','-vcodec','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-vsync','cfr','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
  frame=np.zeros((922,1846,4),np.uint8);frame[:,:,0:3]=[51,31,16]
  t0=time.monotonic();frames=0;last=0;done=None
  try:
   while not stopped and time.monotonic()-t0<480:
    now=time.monotonic()
    if now-last>.75:
     if ids!=targets():raise RuntimeError('Window changed')
     say('REC    %.1f s    |    %d frames'%(now-t0,frames));last=now
    grab(frame[:780,:966],ids[0]);grab(frame[:780,966:],ids[1]);grab(frame[780:,188:1658],ids[2])
    proc.stdin.write(frame.data);frames+=1
    if (folder/'002/trial.json').exists():
     if done is None:done=now
     if now-done>.53:break
    r.update()
    time.sleep(max(0,now+1/15-time.monotonic()))
  finally:
   proc.stdin.close();code=proc.wait(timeout=15)
  if done is not None and code==0 and not stopped:
   import shutil
   shutil.copyfile(out,dest);print('Captured',dest,frames,time.monotonic()-t0,flush=True);say('Saved 001 + 002  |  no audio')
  else:say('Recording cancelled')
try:record()
except Exception as ex:
 import traceback
 traceback.print_exc();say(str(ex)[:32])
finally:x.XCloseDisplay(d)
btn.configure(text='Close',command=r.destroy);r.protocol('WM_DELETE_WINDOW',r.destroy);r.mainloop()
