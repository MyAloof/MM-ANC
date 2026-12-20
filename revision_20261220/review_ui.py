"""Visible WSLg session. Closing a 3D application stops the experiment."""
import sys,os,shlex,tempfile,threading,queue,time,socket,signal,select,traceback,importlib,json,subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk
assert 'miniconda3/envs/pytorch/' in sys.executable and 'microsoft' in os.uname().release.lower()
os.environ["DISABLE_ROS1_EOL_WARNINGS"]="1"
runtime=Path.home()/'.local/share/mm-anc-live'
sys.path.insert(0,str(runtime/'python'))
cleanup=tempfile.TemporaryDirectory(prefix='mmanc-delivery-')
tmp=Path(cleanup.name)
os.environ.update(MMANC_TEMP=str(tmp),ROS_MASTER_URI='http://127.0.0.1:11327',ROS_HOSTNAME='127.0.0.1',ROS_LOG_DIR=str(tmp/'ros'),
 GAZEBO_MASTER_URI='http://127.0.0.1:11537',GAZEBO_IP='127.0.0.1',GAZEBO_MODEL_DATABASE_URI='',LIBGL_ALWAYS_SOFTWARE='1',
 OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',LP_NUM_THREADS='4',QWEN_DIR=str(runtime),YOLO_CONFIG_DIR=str(tmp),TRITON_CACHE_DIR=str(tmp/'triton'),
 TOKENIZERS_PARALLELISM='false',YOLO_OFFLINE='true',XDG_CACHE_HOME=str(tmp/'cache'),TMPDIR=str(tmp))
os.chdir(tmp)
STUDY=Path(__file__).resolve().parent
sys.path.insert(0,str(STUDY.parent/'live_mmanc'))
from project import *
from rosview import View,rospy
import delivery as driver
q=queue.Queue();end=threading.Event();stop=threading.Event()
def info(s):
 print(s,flush=True);q.put(str(s))
class Station:
 def __init__(self):
  self.processes={};self.view=None;self.idx=0;self.folder=None;self.tmp=tmp;self.net=None;self.bot=None
  self.note=info;self.pace=.00055;self.ready=False;self.last_window_check=0;self.preview=None
 def run(self,key,args):
  log=open(tmp/(key+'.log'),'w')
  env=dict(os.environ)
  if key!='core':
   env['HOME']=str(tmp)
  self.processes[key]=subprocess.Popen(args,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  log.close()
 def check(self):
  if end.is_set() or stop.is_set():raise InterruptedError()
  if self.ready and time.monotonic()>self.last_window_check+.8:
   def displayed():
    lines=self.windows().splitlines()
    ids=[z.split()[0] for z in lines if any(t in z for t in ['"Gazebo"', ' - RViz"', '"MM-ANC | 3D control"'])]
    return len(ids)==3 and all('IsViewable' in subprocess.getoutput('xwininfo -id '+hex(int(n,16))) for n in ids)
   if not displayed():
    info('Paused  |  restore both 3D windows and the control panel to continue.')
    while not displayed():
     if end.is_set() or stop.is_set():raise InterruptedError()
     time.sleep(.3)
   self.last_window_check=time.monotonic()
  for key,p in self.processes.items():
   if p.poll() is not None:
    raise RuntimeError(key+' stopped. '+(tmp/(key+'.log')).read_text(errors='replace')[-470:])
 def wait(self,f,seconds):
  limit=time.monotonic()+seconds
  while not f():
   self.check()
   if time.monotonic()>limit:raise TimeoutError(str(f))
   time.sleep(.08)
 def open(self):
  info('Reading map_1, scene_objects and the nav_demo robot Xacro…')
  path,raw,self.tables,self.parts=build(tmp)
  self.world_hash=sha(path)
  info('Compiling Gazebo 11 joint controller  |  WSL + Miniconda pytorch')
  f=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','gazebo'],text=True))
  p=subprocess.run(['g++','-O2','-fPIC','-shared',str(DIR/'delivery_motion.cc'),*f,'-o',str(tmp/'motion.so')],capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stderr[:1200])
  info('Compiling native Gazebo vision panel')
  qt=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','Qt5Widgets'],text=True))
  p=subprocess.run(['g++','-O1','-fPIC','-shared',str(DIR/'vision_panel.cc'),*f,*qt,'-o',str(tmp/'vision.so')],capture_output=True,text=True)
  if p.returncode:raise RuntimeError(p.stderr[:1500])
  self.check()
  def opened(port):
   # A TCP probe can interrupt the Gazebo master handshake. Inspect listeners passively.
   return any(row.split()[3]=='0A' and int(row.split()[1].split(':')[-1],16)==port
              for name in ('tcp','tcp6') for row in Path('/proc/net',name).read_text().splitlines()[1:])
  if opened(11327) or opened(11537):raise RuntimeError('Another MM-ANC session is already open.')
  self.run('core',['roscore','-p','11327'])
  self.wait(lambda:opened(11327),25)
  self.view=View(raw,self.parts)
  from live_vision import Preview
  self.preview=Preview(self)
  (tmp/'project.rviz').write_bytes((DIR/'delivery.rviz').read_bytes())
  self.run('rviz',['rviz','-d',str(tmp/'project.rviz')])
  info('Opening RViz + Gazebo  |  map_1.world  /  original wrist RGB-D')
  for name in ['commands','states']:os.mkfifo(tmp/name)
  self.inp=os.open(tmp/'commands',os.O_RDWR)
  self.out=os.fdopen(os.open(tmp/'states',os.O_RDWR),'r')
  self.run('physics',['gzserver','--verbose','-u','-s','libgazebo_ros_api_plugin.so',str(path)])
  self.wait(lambda:opened(11537),30)
  self.read(65)
  self.run('gazebo',['gzclient','--verbose','--gui-client-plugin',str(tmp/'vision.so')])
  self.wait(lambda:self.view.frames>15,12)
  self.wait(lambda:all(n in self.windows() for n in ['"Gazebo"',' - RViz"']),75)
  self.step(0,1100)
  time.sleep(.7)
  from desktop import layout
  layout()
  self.check()
  info('Connecting the YOLOv8n wrist view to Gazebo and RViz')
  self.preview.feed(0,True)
  self.ready=True
  info('Ready  |  Gazebo + RViz  |  local Qwen 7B  |  wrist camera '+str(list(self.view.cam)))
 def windows(self):return subprocess.check_output(['xwininfo','-root','-tree'],text=True)
 def read(self,seconds=9):
  deadline=time.monotonic()+seconds
  while not select.select([self.out],[],[],.2)[0]:
   self.check()
   if time.monotonic()>deadline:raise TimeoutError('Gazebo step did not return')
  line=self.out.readline()
  if not line.startswith('STATE '):raise RuntimeError('missing state')
  v=np.fromstring(line[6:],sep=' ')
  if len(v)!=37 or not np.isfinite(v).all():raise RuntimeError('invalid joint state')
  self.st=dict(tick=int(v[0]),base=v[1:8],objects=v[8:22].reshape(2,7),wrist=v[22:29],q=v[29:37])
  self.view.state=self.st
 def reset(self,i,x,y):
  self.idx=i;self.check();self.view.cam.clear();self.preview.reset()
  os.write(self.inp,f'-1 0 {i} {x} {y}\n'.encode());self.read();self.step(0,1100)
 def step(self,phase,n,vel=(0.,0.,0.),q=(0.,)*6,grip=.69):
  while n>0:
   self.check()
   block=min(n,80);n-=block
   t0=time.monotonic();before=self.st['tick']
   os.write(self.inp,(f'{block} {phase} {self.idx} '+fmt([*vel,*q,grip])+'\n').encode())
   self.read()
   if self.ready and time.monotonic()>=getattr(self,'next_view',0):
    self.preview.feed(phase);self.next_view=time.monotonic()+.13
   delay=block*self.pace-(time.monotonic()-t0)
   if delay>0:time.sleep(delay)
   if self.st['tick']!=before+block:raise RuntimeError('World stepped outside the controller. Leave Gazebo in step mode.')
 def shutdown(self):
  if self.view:self.view.close()
  for k,p in reversed(list(self.processes.items())):
   if p.poll() is None:os.killpg(p.pid,signal.SIGINT)
  for k,p in reversed(list(self.processes.items())):
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:
    os.killpg(p.pid,signal.SIGKILL);p.wait()
S=Station()
r=tk.Tk();r.title('MM-ANC | 3D control');r.geometry('1470x142+92+847')
r.configure(bg='#101f33');r.resizable(False,False)
tk.Label(r,text='MM-ANC   ·   3D',bg='#101f33',fg='#8de5ce',font=('DejaVu Sans',13,'bold')).place(x=12,y=10,width=175,height=35)
entry=tk.Entry(r,font=('Noto Sans CJK SC',13));entry.place(x=183,y=11,width=302,height=35);entry.insert(0,'去桌子那里帮我拿一个苹果')
tk.Label(r,text='对桌 X / mm',bg='#101f33',fg='#8de5ce',font=('Noto Sans CJK SC',11)).place(x=489,y=10,width=100,height=36)
offset=tk.Spinbox(r,from_=-130,to=130,increment=10,font=('DejaVu Sans',13))
offset.delete(0,'end');offset.insert(0,'-90');offset.place(x=589,y=11,width=76,height=35)
buttons=[]
def btn(x,w,title,call):
 a=tk.Button(r,text=title,font=('Noto Sans CJK SC',11),fg='#0b1727',bg='#9ee4da',relief='flat',command=call)
 a.place(x=x,y=10,width=w,height=36);return a
log=tk.Text(r,bg='#101f33',fg='#e0ecfd',font=('DejaVu Sans Mono',11),bd=0,highlightthickness=0)
log.place(x=21,y=56,width=1420,height=83)
busy=False;ready=False
def work(mode,cmd):
 try:
  S.pace=.00085 if mode in ('manual','bottle') else .00016
  if mode=='start':S.open()
  elif mode in ('pairs','audit'):
   import paired
   importlib.reload(paired);paired.action(S,mode)
  elif mode in ('pilot','nav'):
   import matched_nav
   importlib.reload(matched_nav);matched_nav.action(S,mode)
  else:
   import wrist_rgbd
   importlib.reload(wrist_rgbd);importlib.reload(driver)
   driver.action(S,mode,cmd)
 except InterruptedError:info('Stopped. Incomplete attempts are kept separate.')
 except Exception:
  s=traceback.format_exc();print(s,flush=True);info(s[-550:])
 finally:q.put(None)
def begin(mode):
 global busy
 if busy:return
 try:
  S.offset=float(offset.get())/1000.
  if not -.13<=S.offset<=.13:raise ValueError
 except ValueError:info('Enter destination X from -130 to +130 mm.');return
 busy=True;stop.clear()
 for b in buttons:b.config(state='disabled')
 threading.Thread(target=work,args=(mode,entry.get().strip()),daemon=False).start()
for x,w,label,kind in [(669,120,'配对复核','audit'),(801,128,'导航预试','pilot'),(941,135,'配对 × 40','pairs'),(1089,135,'导航验证','nav')]:
 buttons.append(btn(x,w,label,lambda mode=kind:begin(mode)))
btn(1237,97,'停止',stop.set);btn(1346,108,'退出',end.set)
def pump():
 global busy
 while not q.empty():
  v=q.get()
  if v is None:
   busy=False
   if S.ready:
    for b in buttons:b.config(state='normal')
  else:log.insert('end',v+'\n');log.see('end')
 if S.ready and any(p.poll() is not None for p in S.processes.values()):end.set()
 if end.is_set() and not busy:r.destroy();return
 r.after(90,pump)
r.protocol('WM_DELETE_WINDOW',end.set);r.after(100,lambda:begin('start'));pump()
try:r.mainloop()
finally:S.shutdown();cleanup.cleanup()

