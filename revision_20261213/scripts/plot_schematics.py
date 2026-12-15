"""Source-supported implementation diagrams and analytical controller curve.
These panels contain no experimental or synthetic outcome data.
"""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
R=Path(__file__).resolve().parents[1]
(R/'scratch').mkdir(exist_ok=True)
(R/'figures').mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['DejaVu Sans'],'font.size':10,'pdf.fonttype':42,'svg.fonttype':'none'})
def save(fig,name):
    fig.savefig(R/'figures'/f'{name}.pdf');fig.savefig(R/'figures'/f'{name}.svg');fig.savefig(R/'scratch'/f'{name}.png',dpi=300);plt.close(fig)
def box(ax,x,y,w,h,label,color='#E7EEF3'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.03,rounding_size=0.06',fc=color,ec='#536570',lw=.9))
    ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=10)
def arrow(ax,a,b):ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->','color':'#536570','lw':1.1})
fig,ax=plt.subplots(figsize=(7.1,3.7));fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.98);ax.set(xlim=(0,10),ylim=(0,5.4));ax.axis('off')
ax.text(0,5.1,'Coordination',fontweight='bold');box(ax,2,4.45,3,.65,'Hosted qwen-plus\nJSON task list');box(ax,6,4.45,3,.65,'Task dispatcher');arrow(ax,(5,4.77),(6,4.77))
ax.text(0,3.25,'ROS interfaces',fontweight='bold');box(ax,2,2.75,7,.65,'Topics · Services · TF · Trajectory actions');arrow(ax,(7.5,4.45),(7.5,3.4))
ax.text(0,1.5,'Execution',fontweight='bold')
for x,lab in [(2,'Navigation\nMap / global plan\nTEB / terminal loop'),(4.5,'Perception\nYOLOv8 / RGB-D\nTarget projection'),(7,'Manipulation\nMoveIt / controllers\nPickup service')]:
    box(ax,x,.25,2.15,1.5,lab);arrow(ax,(x+1.075,2.75),(x+1.075,1.75))
save(fig,'figure1_corrected')

distance=np.linspace(0,.30,601);gain=np.where(distance>=.2,.8,.4+2*distance);velocity=np.minimum(gain*distance,.15)
sat=(-.4+np.sqrt(.4**2+4*2*.15))/(2*2)
fig,ax=plt.subplots(figsize=(7.1,3.3));fig.subplots_adjust(left=.11,right=.89,bottom=.20,top=.90)
b=ax.twinx();ax.plot(distance*1000,gain,color='#355F80',lw=1.8,label='Scheduled gain');b.plot(distance*1000,velocity,color='#A56438',ls='--',lw=1.8,label='Commanded speed')
ax.set(xlim=(0,300),ylim=(.3,.95),xlabel='Distance to target (mm)',ylabel='Proportional gain (1/s)');b.set(ylim=(0,.23),ylabel='Commanded speed (m/s)')
ax.axvline(200,color='#777777',ls=':',lw=1);ax.axvline(sat*1000,color='#A56438',ls=':',lw=1)
ax.text(220,.85,'Gain schedule',color='#355F80');ax.text(211,.42,'Gain switch\n200 mm',fontsize=10)
b.annotate(f'Speed cap begins\nat {sat*1000:.1f} mm',xy=(sat*1000,.15),xytext=(32,.19),arrowprops={'arrowstyle':'->','color':'#A56438'},color='#A56438',fontsize=10)
ax.grid(axis='y',alpha=.15);save(fig,'figure2_corrected')

fig,ax=plt.subplots(figsize=(7.1,1.8));fig.subplots_adjust(left=.02,right=.98,bottom=.05,top=.95);ax.set(xlim=(0,10),ylim=(0,2));ax.axis('off')
for x,lab in [(0.05,'RGB + depth\nCamera intrinsics'),(2.6,'YOLO bounding box\nPixel centroid'),(5.15,'Positive finite\nROI median depth\nBack-projection'),(7.7,'TF camera → base\nTarget point')]:
    box(ax,x,.4,2.2,1.15,lab)
for x in [2.25,4.8,7.35]:arrow(ax,(x,.975),(x+.35,.975))
save(fig,'figure3_corrected')

fig,ax=plt.subplots(figsize=(7.1,2.8));fig.subplots_adjust(left=.02,right=.98,bottom=.03,top=.97);ax.set(xlim=(0,10),ylim=(0,3.5));ax.axis('off')
for x,lab in [(0.1,'Operator instruction'),(3.65,'Prompt + qwen-plus'),(7.2,'JSON action list')]:box(ax,x,2.35,2.7,.7,lab)
arrow(ax,(2.8,2.7),(3.65,2.7));arrow(ax,(6.35,2.7),(7.2,2.7))
box(ax,3.65,.45,2.7,1.0,'Dispatcher\nNAVIGATE → DETECT\n→ PICK as requested')
box(ax,7.2,.45,2.7,1.0,'ROS execution\nService/action status')
arrow(ax,(8.55,2.35),(5,1.45));arrow(ax,(6.35,.95),(7.2,.95))
ax.text(.1,.8,'Conceptual data flow;\nno measured cloud latency.',fontsize=10)
save(fig,'figure4_corrected')
print('Saved corrected implementation schematics and analytical controller curve.')
