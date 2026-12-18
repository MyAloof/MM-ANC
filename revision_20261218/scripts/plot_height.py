"""Figure 8. A peak above the threshold is insufficient to establish retention.
Single time-series panel, full ramped pad study. All trajectories contribute
to the median and pointwise range. Display ends below the support baseline.
"""
from pathlib import Path
from zipfile import Path as ZPath
from io import BytesIO
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
D=Path(__file__).resolve().parents[1]
O=D/'figures';O.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['DejaVu Sans'],'font.size':10,
    'axes.labelsize':10,'xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':10,
    'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,
    'axes.spines.right':False,'axes.linewidth':.8})
files=[ZPath(D/'data'/f'lane{i}.zip') for i in range(2)]
fig,ax=plt.subplots(figsize=(5.48,2.88))
fig.subplots_adjust(left=.139,bottom=.204,right=.973,top=.82)
ax.axvspan(3.5,8.5,color='#edf3f5',lw=0)
ax.axhline(50,color='#6A6F75',lw=1,ls=(0,(3,3)))
ax.text(8.34,54,'50 mm threshold',color='#454A51',ha='right')
ax.text(6,75,'5 s hold',ha='center',color='#254657')
handles=[]
for key,n,title,color,ls in [('G',50,'Faceted','#006B78','-'),('V',50,'Flat','#BA4A16','--'),('N',10,'Open','#484F5B',':')]:
    traces=[]
    for j in range(1,n+1):
        f=files[j%2]/f'{key}{j:02d}.npz'
        a=np.load(BytesIO(f.read_bytes()))['samples'].T/1e7
        b=a[a[:,1]>=6]
        assert len(b)==4251 and b[1750,1]==7
        traces.append(1000*(b[:,11]-a[1099,11]))
    arr=np.array(traces)
    t=np.arange(arr.shape[1])*.002
    # Every 10 ms for display, 2 ms for scoring. The y-axis cuts off below −5 mm.
    s=slice(None,None,5)
    ax.fill_between(t[s],arr.min(0)[s],arr.max(0)[s],facecolor=color,alpha=.18,edgecolor='none')
    h,=ax.plot(t[s],np.median(arr,axis=0)[s],color=color,ls=ls,lw=1.9,label=f'{title} ({n})')
    handles.append(h)
ax.set(xlabel='Time from lift onset (s)',ylabel='Ball-center rise (mm)',xlim=(0,8.5),ylim=(-5,108),
       xticks=[0,1,2,3.5,5,6,7,8.5],yticks=[0,25,50,75,100])
ax.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,1.005),ncol=3,frameon=False,
          borderaxespad=0,columnspacing=1.1,handlelength=1.7,handletextpad=.45)
fig.canvas.draw()
fig.savefig(O/'figure8.pdf', format='pdf')
fig.savefig(O/'figure8.svg', format='svg')
plt.close(fig)
