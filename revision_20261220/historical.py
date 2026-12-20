"""Figure 5 and Table 2. Do all 180 endpoints support the descriptive error contrast?
One quantitative plot uses a common scale, individual errors and group means.
Identical records supply Table 2 and separate post hoc sensitivity estimates.
Python, 180 x 96 mm, editable PDF and SVG. The caption defines the intervals.
"""
from pathlib import Path
import csv,math
import numpy as np
from scipy.stats import shapiro
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
here=Path(__file__).resolve().parent
raw=here.parent/'revision_20261213/data/raw/chassis_multiscenario_stats.csv'
rows=list(csv.DictReader(raw.open(encoding='utf-8-sig')))
assert len(rows)==180
assert all(abs(math.hypot(float(r['Target_X'])-float(r['Final_X']),float(r['Target_Y'])-float(r['Final_Y']))-float(r['Error_m']))<1e-10 for r in rows)
def fence(v):
 l,h=np.quantile(v,[.25,.75])
 return l-1.5*(h-l),h+1.5*(h-l)
result=[];groups=[]
for sc in ['S1','S2']:
 for j,key in enumerate(['Baseline_TEB','Ablation_OpenLoop','Ours_PID']):
  g=[r for r in rows if r['Scenario'].startswith(sc) and r['Algorithm']==key]
  it=np.array([int(r['Iteration']) for r in g])
  assert sorted(it)==list(range(1,31))
  e=np.array([float(r['Error_m'])*100 for r in g])
  t=np.array([float(r['Time_s']) for r in g])
  groups.append(e)
  lo,hi=fence(e)
  uniform=(e>=lo)&(e<=hi)
  special=(e>=lo)&(t<=fence(t)[1]) if sc=='S2' and j==2 else uniform
  for label,m in [('all',it>0),('error_IQR',uniform),('previous',special)]:
   a=e[m];b=t[m];s=a.std(ddof=1);h=1.96*s/np.sqrt(len(a))
   row=dict(scene=sc,algorithm=key,mask=label,n=len(a),excluded=' '.join(map(str,it[~m])),mean_cm=a.mean(),sd_cm=s,lo_cm=a.mean()-h,hi_cm=a.mean()+h,sw_p=shapiro(a).pvalue,mean_s=b.mean(),sd_s=b.std(ddof=1),less3mm=int(np.sum(a<.3)),within10mm=int(np.sum(a<=1)),min_cm=min(a),max_cm=max(a),d_teb='',d_open='')
   if j==2:
    for k,field in enumerate(('d_teb','d_open')):
     ref=next(z for z in result if z['scene']==sc and z['algorithm']==['Baseline_TEB','Ablation_OpenLoop'][k] and z['mask']==label)
     row[field]=(ref['mean_cm']-row['mean_cm'])/np.sqrt((ref['sd_cm']**2+s**2)/2)
   result.append(row)
with (here/'Table_S1.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=result[0]);w.writeheader();w.writerows(result)
mpl.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Helvetica','DejaVu Sans'],'font.size':10,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.right':False,'axes.spines.top':False,'axes.linewidth':.8,'legend.frameon':False,'svg.hashsalt':'MMANC'})
fig,ax=plt.subplots(figsize=(7.08661,3.77953))
fig.subplots_adjust(left=.22,right=.96,bottom=.17,top=.97)
colors=['#52677a','#ad6438','#007773']
labels=['TEB','Open loop','P control']
y=np.array([6.5,5.5,4.5,3,2,1])
from random import Random
rng=Random(54)  # Only displace markers vertically, never modify any observed error.
for j,(g,b) in enumerate(zip(groups,y)):
 color=colors[j%3]
 ax.scatter(g,b+np.array(rng.sample(list(np.linspace(-.225,.225,len(g))),len(g))),s=15,facecolor=color,alpha=.66,lw=.3,edgecolor='white',zorder=3)
 ax.errorbar(g.mean(),b-.335,xerr=1.96*g.std(ddof=1)/np.sqrt(len(g)),color='#122633',fmt='D',ms=4.6,capsize=3,elinewidth=1.35,zorder=5)
ax.axhline(3.69,lw=.85,color='#bac6cc')
ax.axvline(1,lw=.95,color='#446a6b',ls=(0,(3,3)))
ax.set_yticks(y,[labels[i%3] for i in range(6)])
ax.set_ylim(.36,7.0)
ax.set_xlim(0,np.ceil(max(map(max,groups))/2)*2+.24)
ax.set_xticks(np.arange(0,ax.get_xlim()[1],2))
ax.set_xlabel('Terminal odometry error (cm)',labelpad=5)
ax.tick_params(axis='y',length=0,pad=8)
ax.xaxis.grid(color='#e1e7ea',lw=.65);ax.set_axisbelow(True)
for h,s in [(5.5,'S1'),(2,'S2')]:
 ax.text(-.235,h,s,ha='center',va='center',fontweight='bold',transform=ax.get_yaxis_transform())
fig.savefig(here/'Figure_5.svg')
fig.savefig(here/'Figure_5.pdf')
plt.close(fig)
