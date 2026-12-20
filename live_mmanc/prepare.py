"""Visible dependency setup for MM-ANC. No models are run here."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import subprocess,sys,hashlib,time,ast,os,requests,threading,queue,shutil,traceback
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
HOME=Path.home()/'.local/share/mm-anc-live'
HOME.mkdir(parents=True,exist_ok=True)
assert 'miniconda3/envs/pytorch/' in sys.executable and 'microsoft' in os.uname().release.lower()
r=tk.Tk()
r.title('MM-ANC | Simulation setup')
r.geometry('860x476+140+90')
r.configure(bg='#101f32')
r.option_add('*Font','{Noto Sans CJK SC} 11')
def label(t,fg='#e6f2fa',size=12):
 w=tk.Label(r,text=t,fg=fg,bg='#101f32',font=('Noto Sans CJK SC',size),anchor='w');w.pack(fill='x',padx=28,pady=4);return w
label('MM-ANC    /    移动操作机器人  ·  仿真环境准备',size=19)
label('WSL Ubuntu    ·    Miniconda pytorch    ·    Gazebo 11    ·    PyTorch CUDA',fg='#8cbcd5')
status=label('正在检查本机模型与依赖…',fg='#78e0ce')
progress=ttk.Progressbar(r,maximum=100)
progress.pack(fill='x',padx=28,pady=7)
log=tk.Text(r,height=10,bg='#0c1727',fg='#deedf8',font=('DejaVu Sans Mono',10),relief='flat',padx=8,pady=9,wrap='word')
log.pack(fill='both',expand=True,padx=28,pady=8)
btn=tk.Button(r,text='停止准备',command=r.destroy,bg='#97e5d5',activebackground='#c7f8ed',relief='flat')
btn.pack(pady=10)
events=queue.Queue()
def say(s):events.put(('log',s))
def show(s,p=0):events.put(('status',(s,p)))
def pump():
 while not events.empty():
  e,s=events.get()
  if e=='log':log.insert('end',s+'\n');log.see('end')
  elif e=='status':status.configure(text=s[0]);progress['value']=min(s[1],100)
  elif e=='done':btn.configure(text='关闭窗口')
 r.after(100,pump)
def sha(f):
 h=hashlib.sha256()
 with f.open('rb') as inp:
  for b in iter(lambda:inp.read(1024*1024*4),b''):h.update(b)
 return h.hexdigest()
def fetch(name,h):
 f=HOME/name
 if f.is_file() and sha(f)==h:say('Verified '+name);return
 kind='-GGUF' if name.endswith('.gguf') else ''
 url='https://www.modelscope.cn/models/Qwen/Qwen2.5-7B-Instruct'+kind+'/resolve/master/'+name
 tmp=f.with_suffix(f.suffix+'.part')
 for a in range(5):
  show('下载并校验  '+name)
  try:
   offset=tmp.stat().st_size if tmp.exists() else 0
   with requests.get(url,stream=True,headers={'Range':f'bytes={offset}-'} if offset else {},timeout=(12,40)) as resp:
    if resp.status_code==416:tmp.unlink(missing_ok=True);continue
    resp.raise_for_status()
    if resp.status_code!=206:offset=0
    total=int(resp.headers.get('Content-Length','0'))+offset
    say(f'{name}   /   HTTP {resp.status_code}   /   {total/1048576:.1f} MiB')
    start=last=time.monotonic()
    with tmp.open('ab' if offset else 'wb') as out:
     for b in resp.iter_content(1024*512):
      out.write(b);now=time.monotonic()
      if now-last>.25:
       show(f'{name[:24]}    {out.tell()/1048576:.0f} MiB   ·   {(out.tell()-offset)/(now-start)/1048576:.1f} MiB/s',100*out.tell()/max(total,1))
       last=now
   show('SHA-256 逐文件核验  '+name,100)
   if sha(tmp)==h:
    tmp.replace(f);say('SHA-256 OK  '+name);return
   say('Hash mismatch, rejected '+name);tmp.unlink()
  except Exception as ex:say(type(ex).__name__+'  '+str(ex).split('?')[0][:140]);time.sleep(1+a)
 raise RuntimeError('Download failed: '+name)
def work():
 try:
  say('Runtime  '+sys.executable)
  for item in ast.parse((BASE/'revision_20261213/scripts/local_qwen.py').read_text()).body:
   if isinstance(item,ast.Assign) and getattr(item.targets[0],'id','')=='FILES':files=ast.literal_eval(item.value)
  for name,h in files.items():fetch(name,h)
  dest=HOME/'python'
  if not (dest/'READY').exists():
   show('正在准备仿真渲染与本地推理依赖…',75)
   with subprocess.Popen([sys.executable,'-m','pip','install','--no-cache-dir','--disable-pip-version-check','--no-deps','--target',str(dest),'gguf==0.19.0','tokenizers==0.23.3'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc:
    for line in proc.stdout:say(line.strip()[:110])
    assert proc.wait()==0
   (dest/'READY').write_text('pytorch')
  show('模型已校验，准备完成。请等待可视化控制台打开。',100)
  say('Setup complete. Local inference only. No robot motion during setup.')
  events.put(('done',None))
 except Exception as e:
  say('Setup error: '+str(e).split('?')[0][:130]);show('准备暂停，请查看进度记录。')
  events.put(('done',None))
r.after(300,lambda:threading.Thread(target=work,daemon=True).start())
pump();r.mainloop()
