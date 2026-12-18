"""Replot measured historical navigation and logged planner outcomes.

Figure contract: Fig. 5 shows terminal-error distributions and the explicit
Table A1 exclusions. Fig. 7 distinguishes marginal counts, successful-attempt
timing, and spatial disagreement. These are quantitative grids, 180/150 rows,
with no fabricated observations. Planner labels are historical log labels.
"""
from pathlib import Path
import sys,os,json,numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
R=Path(__file__).resolve().parents[1];O=R/'figures';O.mkdir(exist_ok=True);Q=R/'scratch/qa';Q.mkdir(exist_ok=True,parents=True)
# Optional external figure QA; the standalone reproduction has no private-path dependency.
if os.environ.get('NATURE_FIGURE_SCRIPTS'):sys.path.insert(0,os.environ['NATURE_FIGURE_SCRIPTS'])
try:
    from audit_panel_alignment import require_matplotlib_panel_alignment
except ImportError:
    def require_matplotlib_panel_alignment(fig,json_out,**kwargs):
        boxes=[a.get_position() for a in fig.axes]
        assert max(b.y0 for b in boxes)-min(b.y0 for b in boxes)<1e-6
        assert max(b.y1 for b in boxes)-min(b.y1 for b in boxes)<1e-6
        assert all(boxes[i].x1<boxes[i+1].x0 for i in range(len(boxes)-1))
        json_out.write_text(json.dumps({'status':'PASS','scope':'aligned axes and nonoverlapping panels; standalone check'}))
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['DejaVu Sans'],'font.size':11,'axes.labelsize':11,'xtick.labelsize':11,'ytick.labelsize':11,'legend.fontsize':10,'pdf.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.8})
colors=['#8b8f97','#b89c78','#447f9a'];red='#bc3f48'
nav=pd.read_csv(R/'data/navigation_audit.csv');p=pd.read_csv(R/'data/planner_audit.csv');audit=json.loads((R/'data/historical_audit.json').read_text())
assert (nav.Error_cm>0).all(), 'Logarithmic axis requires strictly positive observed errors.'
def save(fig,name,multi=False):
    fig.canvas.draw()
    if multi: require_matplotlib_panel_alignment(fig,json_out=Q/f'{name}.alignment.json',tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True)
    fig.savefig(O/f'{name}.pdf');fig.savefig(O/f'{name}.svg')
    fig.savefig(R/'scratch'/f'{name}.png',dpi=450)
    plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(9,4.8),sharey=True)
fig.subplots_adjust(left=.09,right=.98,bottom=.22,top=.85,wspace=.14)
algs=['Baseline_TEB','Ablation_OpenLoop','Ours_PID']
for si,sc in enumerate(['S1_OpenSpace','S2_NearObstacle']):
    ax=axs[si]
    for j,al in enumerate(algs):
        g=nav[(nav.Scenario==sc)&(nav.Algorithm==al)].copy();z=g[g.retained].Error_cm
        bp=ax.boxplot([z],positions=[j],widths=.45,patch_artist=True,showfliers=False,medianprops={'color':'black'},whiskerprops={'color':'#333333'},capprops={'color':'#333333'})
        bp['boxes'][0].set_facecolor(colors[j]);bp['boxes'][0].set_alpha(.35)
        offsets=np.random.default_rng(340+j+si*3).uniform(-.13,.13,len(g))
        if si==1 and j==2:
            offsets[g.Iteration.isin([7,16,24])]=[-.15,0,.15]
        for row,off in zip(g.itertuples(),offsets):
            if row.retained: ax.scatter(j+off,row.Error_cm,s=13,color=colors[j],alpha=.8,zorder=3)
            elif row.time_outlier: ax.scatter(j+off,row.Error_cm,marker='s',s=48,facecolor='none',edgecolor=red,lw=1.3,zorder=5)
            else: ax.scatter(j+off,row.Error_cm,marker='^',s=48,color=red,zorder=5)
        ax.text(j,.96,f'n = {len(z)}',ha='center',va='top',transform=ax.get_xaxis_transform(),fontsize=10)
        ax.annotate(f'{np.median(z):.2f}',(j+.24,np.median(z)),xytext=(2,0),textcoords='offset points',fontsize=9,va='center')
    ax.set_yscale('log');ax.set_ylim(.25,24);ax.set_yticks([.3,.5,1,2,5,10]);ax.set_yticklabels(['0.3','0.5','1','2','5','10'])
    ax.set_xticks([0,1,2],['TEB','Open-loop','P-controller']);ax.set_xlim(-.5,2.65);ax.grid(axis='y',alpha=.18)
    ax.text(0,1.07,f'({chr(97+si)}) '+['Open space','Near obstacle'][si],transform=ax.transAxes,fontweight='bold')
    a=audit['navigation'][si*3];b=audit['navigation'][si*3+2]
    d=(a['mean_cm']-b['mean_cm'])/np.sqrt((a['sd_cm']**2+b['sd_cm']**2)/2)
    ax.text(.5,1.01,f'P-controller vs TEB: d = {d:.2f}',ha='center',transform=ax.transAxes,fontsize=10)
axs[0].set_ylabel('Terminal error (cm; log scale)')
handles=[Line2D([],[],marker='s',ls='',mfc='none',mec=red,label='Task-time exclusion'),Line2D([],[],marker='^',ls='',color=red,label='Error-axis exclusion')]
fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.035),ncol=2,frameon=False)
save(fig,'figure5',True)
algs=['RRTConnect','PRM','FMT'];labels=['RRT-Connect','PRM','FMT']
def failure_panel(ax):
    # Keep recorded x exact, displace only vertically within each category.
    width,height=ax.get_position().size*ax.figure.get_size_inches()*72
    radius=5.7
    for j,a in enumerate(algs):
        g=p[(p.Algorithm==a)&(~p.Is_Success)].copy()
        seen=[]
        for row in g.sort_values(['Target_X','Iteration_ID']).itertuples():
            shared=row.n_success==0
            x=row.Target_X
            for k in [0,1,-1,2,-2,3,-3,4,-4]:
                if all(np.hypot((x-a)*width/.089,(k-b)*radius)>=radius-.01 for a,b in seen):
                    break
            else:raise ValueError('increase plot width')
            off=k*radius*3/height
            assert abs(off)<.45
            seen.append((x,k))
            ax.scatter(x,j+off,s=19,facecolor=colors[j] if shared else 'white',edgecolor=colors[j],lw=1.05,zorder=4)
    ax.axvline(.408,color=red,ls='--',lw=1)
    ax.set_xlim(.355,.444);ax.set_xticks([.36,.38,.40,.42,.44]);ax.set_yticks(range(3),labels);ax.set_ylim(-.5,2.5);ax.set_xlabel('Target X (m)');ax.grid(axis='x',alpha=.18)
fig,ax=plt.subplots(figsize=(6.8,3.4));fig.subplots_adjust(left=.21,right=.98,top=.85,bottom=.29)
failure_panel(ax)
ax.text(0,1.1,'(c) Recorded unsuccessful attempts',transform=ax.transAxes,fontweight='bold')
handles=[Line2D([],[],ls='',marker='o',mfc='#777777',mec='#777777',label='All three unsuccessful'),Line2D([],[],ls='',marker='o',mfc='none',mec='#777777',label='Discordant coordinate')]
fig.legend(handles=handles,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.52,0))
save(fig,'figure7c')
# Full replacement preserves the three-panel meaning while updating panel c.
fig,axs=plt.subplots(1,3,figsize=(10.8,4),gridspec_kw={'width_ratios':[1,1,1]})
fig.subplots_adjust(left=.065,right=.98,top=.85,bottom=.29,wspace=.52)
for j,a in enumerate(algs):
    g=p[p.Algorithm==a];n=int(g.Is_Success.sum());axs[0].bar(j,n/50*100,color=colors[j],width=.6);axs[0].text(j,n/50*100+2,f'{n}/50',ha='center',fontsize=10)
    z=g[g.Is_Success].Planning_Time_s
    axs[1].scatter(np.full(len(z),j)+np.random.default_rng(j).uniform(-.12,.12,len(z)),z,s=13,color=colors[j],alpha=.8)
    axs[1].plot([j-.2,j+.2],[z.median(),z.median()],color='black',lw=1.5)
axs[0].set_ylim(0,80);axs[0].set_ylabel('Logged success (%)')
axs[1].set_ylabel('Planning time (s)');axs[1].set_ylim(bottom=0)
for ax in axs[:2]:ax.set_xticks([0,1,2],['RRT-C','PRM','FMT']);ax.set_xlabel('Logged planner');ax.grid(axis='y',alpha=.15)
axs[0].grid(False)
failure_panel(axs[2]);axs[2].set_yticklabels(['RRT-C','PRM','FMT'])
for ax,label in zip(axs,['(a) Success','(b) Successful attempts','(c) Unsuccessful attempts']):ax.text(0,1.09,label,transform=ax.transAxes,fontweight='bold',fontsize=11)
fig.legend(handles=handles,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.55,.015))
save(fig,'figure7',True)
print('Saved Figure 5, Figure 7(c), and complete Figure 7 as PDF/SVG.')
