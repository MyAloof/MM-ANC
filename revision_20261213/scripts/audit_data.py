from pathlib import Path
import pandas as pd,numpy as np,json,hashlib,itertools
from scipy.stats import chi2,binomtest
R=Path(__file__).resolve().parents[2]; O=R/'revision_20261213/data'
raw=O/'raw' if (O/'raw').is_dir() else R/'scripts/ablation_exp/results'
sources={}
for f in ['chassis_multiscenario_stats.csv','academic_algorithm_benchmark.csv']:
    p=raw/f
    sources[f]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows':len(pd.read_csv(p))}
nav=pd.read_csv(raw/'chassis_multiscenario_stats.csv')
records=[]; audited=[]
for (sc,al),g in nav.groupby(['Scenario','Algorithm'],sort=False):
    g=g.copy(); e=g.Error_m*100;t=g.Time_s
    qe=np.quantile(e,[.25,.75]);qt=np.quantile(t,[.25,.75])
    er=e<qe[0]-1.5*(qe[1]-qe[0]);tm=t>qt[1]+1.5*(qt[1]-qt[0])
    g['uniform_one_sided_retained']=~(er|tm)
    # Reconstruct Table 2's existing sets; the manuscript's universal rule
    # does not reproduce its table. Preserve and disclose the special A1 rule.
    if (sc,al)!=('S2_NearObstacle','Ours_PID'):
        er=(e<qe[0]-1.5*(qe[1]-qe[0]))|(e>qe[1]+1.5*(qe[1]-qe[0]))
        tm=pd.Series(False,index=g.index)
    g['Error_cm']=e;g['error_outlier']=er;g['time_outlier']=tm;g['retained']=~(er|tm)
    z=e[g.retained]
    records.append(dict(scenario=sc,algorithm=al,n=len(z),mean_cm=z.mean(),sd_cm=z.std(),median_cm=z.median(),removed=g.loc[~g.retained,'Iteration'].tolist(),error_outliers=g.loc[er,'Iteration'].tolist(),time_outliers=g.loc[tm,'Iteration'].tolist(),all_n=len(e),all_mean_cm=e.mean(),all_sd_cm=e.std()))
    audited.append(g)
pd.concat(audited).to_csv(O/'navigation_audit.csv',index=False)
p=pd.read_csv(raw/'academic_algorithm_benchmark.csv')
algs=['RRTConnect','PRM','FMT']
assert len(p)==150 and not p.duplicated(['Algorithm','Iteration_ID']).any()
for _,g in p.groupby('Iteration_ID'):
    assert len(g)==3 and len(g[['Target_X','Target_Y','Target_Z']].drop_duplicates())==1
m=p.pivot(index='Iteration_ID',columns='Algorithm',values='Is_Success')[algs].astype(int)
N=m.to_numpy(); T=N.sum(0); C=N.sum(1); k=3; total=N.sum()
den=k*total-(C*C).sum(); Q=(k-1)*(k*(T*T).sum()-total**2)/den
pair=[]
for a,b in itertools.combinations(algs,2):
    n10=int(((m[a]==1)&(m[b]==0)).sum());n01=int(((m[a]==0)&(m[b]==1)).sum())
    pair.append(dict(a=a,b=b,n10=n10,n01=n01,p=binomtest(n10,n10+n01,.5).pvalue if n10+n01 else 1.0))
prior=0
for rank,v in enumerate(sorted(pair,key=lambda z:z['p'])):
    prior=max(prior,min(1,(3-rank)*v['p']));v['p_holm']=prior
# Exact within-coordinate label permutation test (6 discordant rows => 3^6).
mixed=N[(C>0)&(C<3)]; qs=[]
perms=[sorted(set(itertools.permutations(row))) for row in mixed]
common=N[(C==0)|(C==3)].sum(0)
for arr in itertools.product(*perms):
    tx=common+np.array(arr).sum(0)
    qs.append((k-1)*(k*(tx*tx).sum()-total**2)/den)
exact=float(np.mean(np.array(qs)>=Q-1e-10))
m=m.join(p[p.Algorithm==algs[0]].set_index('Iteration_ID')[['Target_X','Target_Y','Target_Z']])
m['n_success']=C;m.to_csv(O/'planner_paired_matrix.csv')
p=p.merge(m[['n_success']],left_on='Iteration_ID',right_index=True)
p['failure_class']=np.where(p.Is_Success,'success',np.where(p.n_success==0,'shared_unsuccessful','discordant_unsuccessful'))
p.to_csv(O/'planner_audit.csv',index=False)
result={'sources':sources,'navigation':records,'planner':{'success_counts':T.tolist(),'Q':Q,'p_chi2':float(chi2.sf(Q,2)),'p_exact':exact,'permutations':len(qs),'pairwise':pair,'all_failure':int(sum(C==0)),'all_success':int(sum(C==3)),'mixed_coordinates':m[(C>0)&(C<3)].reset_index().to_dict('records'),'outcome_limit':'Boolean service outcome does not encode timeout or failure stage. Planner labels are as logged; the current caller sets a ROS parameter but the server does not explicitly setPlannerId.'}}
(O/'historical_audit.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(result,indent=2,ensure_ascii=False))
