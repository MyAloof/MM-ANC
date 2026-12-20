"""Tile the two native Linux 3D windows on the WSLg desktop."""
import ctypes as c,subprocess,time,re
def layout():
 lib=c.CDLL('libX11.so.6')
 P=c.c_void_p;U=c.c_ulong;I=c.c_int
 lib.XOpenDisplay.restype=P;d=P(lib.XOpenDisplay(None))
 if not d:return
 root=U(lib.XDefaultRootWindow(d))
 def atom(s):return lib.XInternAtom(d,s.encode(),0)
 class Client(c.Structure):
  _fields_=[("type",I),("serial",U),("send",I),("display",P),("window",U),("msg",U),("fmt",I),("data",U*5),("extra",U*20)]
 tree=subprocess.check_output(['xwininfo','-root','-tree'],text=True)
 for title,x,y,w,h in [('Gazebo',14,33,966,780),('project.rviz - RViz',1000,33,880,780),('MM-ANC | 3D control',97,866,1470,142)]:
  if 'rviz' in title and 'project.rviz* - RViz' in tree:title='project.rviz* - RViz'
  ws=[int(l.split()[0],16) for l in tree.splitlines() if ('"'+title+'"') in l]
  if len(ws)!=1:continue
  a=U(ws[0])
  ev=Client(33,0,1,d,a.value,atom('_NET_WM_STATE'),32)
  ev.data[1]=atom('_NET_WM_STATE_MAXIMIZED_VERT');ev.data[2]=atom('_NET_WM_STATE_MAXIMIZED_HORZ');ev.data[3]=1
  lib.XSendEvent(d,root,0,0x180000,c.byref(ev))
  lib.XFlush(d);time.sleep(.20)
  lib.XMoveResizeWindow(d,a,x,y,w,h);lib.XRaiseWindow(d,a);lib.XFlush(d)
 lib.XSync(d,0);lib.XCloseDisplay(d)
if __name__=='__main__':layout()
