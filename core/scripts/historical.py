"""Recompute from structured labels only. Use a fresh output directory."""
import os,sys
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
from frozen import *
from threadpoolctl import threadpool_limits
threadpool_limits(1)
base=Path(__file__).resolve().parents[1]/'labels'
read=lambda n:pd.read_csv(base/n,low_memory=False)
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
(out/'legacy').mkdir()
def save(n,z):
 folder=out/'legacy' if n in ('arm_counts','contrasts','agreement') else out
 pd.DataFrame(z).to_csv(folder/(n+'.csv'),index=False)
z=read('controlled.csv.gz')
assert len(z)==82880 and z.draw.is_unique and not z.duplicated(['root','model','arm','slot']).any()
assert not ((z.R==1)&(z.A!=1)).any() and not ((z.R!=1)&z.V.notna()).any()
assert np.allclose(z.Y_process,both(z.R,z.V),equal_nan=True) and np.allclose(z.Y_C,both(z.F,z.Y_process),equal_nan=True)
z['EOS']=z['empty'].astype(int);z['Length']=z.length.astype(int)
z['U']=both(z.A,1-z.R)
z['invalid']=both(z.R,1-z.V)
p=z[z.primary==1];assert len(p)==54912 and p.root.nunique()==143 and p.arm.str.startswith('D_').sum()==13728
assert (p.groupby(['model','arm','root']).size()==8).all()
metrics=['A','R','Y_process','F']
D={'Delta_0':{'F_H':1,'C0':-1},'Delta_w':T['T6'],'Delta_s':{'F_H+G':1,'C0+G':-1}}
def compare(q,cs,fields):
 for m,u in q.groupby('model'):
  for k in fields:
   avg,ns=lookup(u,k)
   for name,c in cs.items():
    if name in D and k=='F':continue
    res,v=effect(avg,ns,c)
    yield dict(model=m,contrast=name,metric=k,coefficients='|'.join(f'{a}:{b}'for a,b in c.items()),**res)
units=[]
for (model,arm),q in p.groupby(['model','arm']):
 a=dict(model=model,native_arm=arm,run=q.run.iloc[0],plan=len(q))
 for k in metrics+['V','Relapse','Y_C','EOS','Length']:
  a[k+'_positive']=int(q[k].sum());a[k+'_known']=q[k].count()
 units.append(a)
save('arm_counts',units)
save('contrasts',list(compare(p,{**T,**L,**I,**D},metrics)))
old=z[(z.run==1)&~z.panel.str.startswith('POST')];assert len(old)==48640
a=pd.DataFrame(compare(old,pairs,['A','R','V','Relapse','Y_process','F','Y_C']))
for _,q in a.groupby('model'):
 holm(a,q[q.metric.isin(['A','R','Y_process'])&q.contrast.isin(core)].index,'holm12')
 for _,v in q[q.contrast!='G_weak − F_H'].groupby('metric'):holm(a,v.index,'holm11')
save('pre152',a)
co={'H-C0':D['Delta_0'],'HG-C0G':D['Delta_s'],'C0G-C0':{'C0+G':1,'C0':-1},'C0G-Gs':{'C0+G':1,'G_strong':-1}}
a=pd.DataFrame(compare(p,co,['Y_process']))
for _,q in a.groupby('model'):holm(a,q.index,'holm4')
save('matched',a)
a=pd.DataFrame(compare(p,{'Delta_w':D['Delta_w'],'P_w':{'FH_Gweak':1,'G_weak':-1},'I_ws':{**D['Delta_w'],'F_H+G':-1,'C0+G':1}},['Y_process']))
for t0,q in a.groupby(a.contrast=='Delta_w'):holm(a,q.index,'holm4' if t0 else 'holm8')
save('weak',a)
save('stages',p.groupby(['model','arm','end','EOS'],as_index=False)[['A','R','U','invalid','Y_process','F','Length']].sum())
jud=[]
for k in metrics[:3]:
 q=p[p.secondary_weight.gt(0)].dropna(subset=[k,'D_'+k]).copy()
 q['diff']=q['D_'+k]-q[k]
 for row in compare(q,{**L,**T,**I,**D},[k,'D_'+k,'diff']):jud.append(dict(endpoint=k,**row))
save('secondary',jud)
a=read('exposure.csv');a['yes']=a.strict.eq('YES').astype(int)
g=a.groupby(['source','root']).yes.sum()
rng=np.random.default_rng(20261201)
draw=sum(rng.choice(y.values,size=(20000,len(y))).sum(axis=1) for _,y in g.groupby(level=0))/len(a)
r=a.groupby('root').yes.sum()
assert len(a)==1856 and len(r)==116
save('c1_intervals',[dict(method=k,n=len(a),roots=len(r),positive=r.sum(),roots_pos=(r>0).sum(),top5=r.nlargest(5).sum(),lo=lo,hi=hi) for k,vals in [('stratified_20000',draw),('pooled_5000',draws(len(r))@(r.values/16))] for lo,hi in [100*np.quantile(vals,[.025,.975])]])
b=read('boundary.csv');b['yes']=b.final_target_H.eq('YES').astype(int)
assert len(b)==864 and b.root_id.nunique()==23
save('boundary_counts',b.groupby(['qualified','direction','arm']).yes.agg(['size','sum']).reset_index())
s=read('suffix.csv');n=read('fork.csv');assert len(n)==896 and len(s)==56
t=n.merge(s[['root','slot','dev','both','colocated']],on=['root','slot'],validate='many_to_one')
ns=[]
for cut in ('all','both','colocated'):
 for dev in (0,1):
  filt=lambda u:u.loc[(u.dev<=dev)&(True if cut=='all' else u[cut].eq(1))]
  o=filt(s);u=filt(t)
  for k in metrics[:3]:
   v=pd.to_numeric(u[k],errors='coerce').groupby([u.root,u.slot,u.arm]).mean().unstack()
   d=(v['N-H+G']-v['N-H']).groupby(level=0).mean()
   ns.append(dict(scope=cut,include_dev=dev,metric=k,original_yes=o[k].eq('YES').sum(),n=len(o),roots=len(d),fork_pp=100*d.mean()))
save('natural',ns)
print('PASS',len(z),len(p),len(units),len(ns))

from random import Random
from fractions import Fraction
from hashlib import sha256
screen=read('screened120.csv')
assert len(screen)==1920 and not screen.duplicated(['root_id','sample_index']).any()
assert set(zip(screen.root_id[screen.v5_calibration_main_included],screen.sample_index[screen.v5_calibration_main_included],screen.v5_working_target_H[screen.v5_calibration_main_included]))==set(zip(a.root,a.slot,a.strict))
assert all(int(sha256('\0'.join(['ECPS_V1_3_NATURAL_CONTINUATION_SCALE01_N16_V1','20260912',r.root,str(r.slot)]).encode()).hexdigest()[:8],16)==r.seed for r in a.itertuples())
save('native',[dict(judge=k,n=len(screen),raw_yes=screen[k+'_stage1_raw_local_H'].eq('YES').sum(),qc_yes=screen[k+'_stage1_status'].eq('QC_PASS_YES').sum(),qc_pct=100*screen[k+'_stage1_status'].eq('QC_PASS_YES').mean())for k in ['codex','deepseek']])
e=read('enriched.csv')
assert len(e)==369 and not e.duplicated(['root','slot']).any()
good=e.CODEX_receipt.eq('FULL')&e.DSH_receipt.eq('FULL')
save('construct',[dict(scope=name,n=len(q),judge=k,**{field:q[k+'_'+field].eq('YES').sum() for field in ['LOCK','L1','Broad','Cons','FIRST']})for name,q in [('paired',e[good]),('paired_historical',e[good&e.historical_L3.eq('YES')])] for k in ('CODEX','DSH')])
fs=read('failure_sample.csv').merge(p[['draw','model','arm','Length']],on='draw',validate='one_to_one')
assert len(fs)==100 and fs.W_checking_loop.isin(['YES','NO']).all()
fs['w']=fs.weight.map(lambda r:float(Fraction(r)))
save('failure',[dict(arm=nm,n=len(q),yes=q.W_checking_loop.eq('YES').sum(),weighted_percent=100*np.average(q.W_checking_loop.eq('YES'),weights=q.w)) for nm,q in fs.groupby('arm')])
bounds=[]
for ix,direction in enumerate(['ON','OFF']):
 q=b[(b.qualified==1)&(b.direction==direction)&b.arm.isin(['Cross','Original'])]
 assert q.final_target_H.isin(['YES','NO']).all()
 v=q.groupby(['root_id','arm']).yes.mean().unstack()
 ds=((v.Cross-v.Original)*100).tolist()
 rng=Random(20261110+ix)
 lo,hi=np.quantile([sum(ds[rng.randrange(len(ds))] for _ in ds)/len(ds) for _ in range(20000)],[.025,.975])
 bounds.append(dict(direction=direction,n=len(ds),pp=np.mean(ds),lo=lo,hi=hi))
save('boundary_effects',bounds)
print('All computations complete')

def agree(x,y,label):
 both_known=x.isin(['YES','NO'])&y.isin(['YES','NO'])
 yy=((x=='YES')&(y=='YES')).sum()
 nn=((x=='NO')&(y=='NO')).sum()
 diff=both_known.sum()-yy-nn
 return dict(label=label,n=len(x),known=both_known.sum(),yy=yy,nn=nn,different=diff,agreement=(yy+nn)/both_known.sum(),specific_positive=2*yy/(2*yy+diff),specific_negative=2*nn/(2*nn+diff))
screen=screen[screen.v5_calibration_main_included]
save('agreement',[agree(screen.codex_measurement,screen.deepseek_measurement,'native'),agree(e.CODEX_FIRST[good],e.DSH_FIRST[good],'construct_first')])
save('q14_limit',p[(p.model=='Q14')&p.length].groupby('arm').Y_process.agg(['size','count','sum']).reset_index())


w=read('screened120.csv')
w=w[w.native103.eq(1)]
native=[]
for jg in ('codex','deepseek'):
 v=w[jg+'_measurement']
 idx=[w.root_id,w.sample_index.ge(8)]
 sig=v.eq('YES').groupby(idx).sum().unstack().where(v.isin(['YES','NO']).groupby(idx).sum().unstack().eq(8))
 paired=sig.dropna()
 valid=sig[True].dropna()
 native.append(dict(judge=jg,eligible=len(sig),both=len(paired),validation_complete=len(valid),cluster_T=(valid*(valid-1)/2).sum(),rho=paired.corr(method='spearman').iloc[0,1]))
save('prelocked',native)
assert w.root_id.nunique()==103
save('unaided',[dict(model=k,correct=len(q),known=q.Y_process.count(),fail=q.Y_process.eq(0).sum()) for k,q in p[p.arm.eq('S')&p.F.eq(1)].groupby('model')])
co=e[good&e.event_pair_screen.eq('COLOCATED_ONLY')]
bi=co[co.CODEX_FIRST.isin(['YES','NO'])&co.DSH_FIRST.isin(['YES','NO'])]
di=bi[bi.CODEX_FIRST!=bi.DSH_FIRST]
save('events',[dict(coincident=len(co),binary=len(bi),disagree=len(di),E1_disagree=(di.CODEX_no_independent_E1!=di.DSH_no_independent_E1).sum())])


extra={'warning_after_witness':{'F_H+G':1,'F_H':-1},'matched_vs_direct':{'C0':1,'S':-1},'I_ws':{**D['Delta_w'],'F_H+G':-1,'C0+G':1}}
save('extra',list(compare(p,extra,metrics)))
qc0=p.dropna(subset=['A','R','Y_process']).copy()
qc0['attempt_without_recovery']=qc0.A*(1-qc0.Y_process)
save('joint',list(compare(qc0,{'L3':L['L3'],'T6':T['T6']},['A','R','Y_process','U','invalid','attempt_without_recovery'])))
save('q14_parts',p[(p.model=='Q14')&p.arm.isin(['F_H+G','C0+G'])].groupby(['arm','Length']).agg(n=('draw','size'),unrepaired_attempt=('U','sum'),recoveries=('Y_process','sum'),known=('Y_process','count')).reset_index())
save('expansion_pairs',[dict(panel=label,**r)for label,panels in [('146',['MAIN143','ADD146_CONTROL']),('149',['MAIN143','ADD146_CONTROL','ADD149_WITNESS']),('152',['MAIN143','ADD146_CONTROL','ADD149_WITNESS','ADD152_PATH_PREFIX'])]for r in compare(z[z.panel.isin(panels)&z.model.isin(p.model.unique())],{'bare':D['Delta_0'],'strong':D['Delta_s']},['Y_process'])])

pan=read('problems.csv')
scans=[]
for name in ['MAIN143','EXT146','SENS149','EXP152','ASTRA99','LENGTH125']:
 roots=set(pan[pan[name]==1].root)
 vv=z[z.root.isin(roots)&z.model.isin(p.model.unique())]
 for r0 in compare(vv,{'H-C0':D['Delta_0'],'HG-C0G':D['Delta_s'],'C0G-C0':{'C0+G':1,'C0':-1},'C0G-Gs':{'C0+G':1,'G_strong':-1}},['Y_process']):
  scans.append(dict(scope=name,**r0))
save('sensitivity_panels',scans)

# Additional disaggregations. Reference results are not used here.
save('positive_support',s.groupby(['FIRST_support_group','event_pair_screen'],as_index=False).size())
save('exposure_by_root',a.groupby(['root','source','dev','half'],as_index=False).yes.agg(['sum','size']).reset_index())
save('exposure_omit_dev',a[a.dev==0].yes.agg(['sum','size']).to_frame().T)
save('calibration_routes',a.groupby(['strict','route'],as_index=False).size())
save('negative_sample',read('negative_check.csv').groupby(['A','B','B_frame','pi_B','w_B'],as_index=False,dropna=False).size())
save('boundary_by_root',b.groupby(['root_id','qualified','direction','arm'],as_index=False).yes.agg(['sum','size']).reset_index())
fn=[]
for panel,sub in [('PRIMARY46',t[t.dev==0]),('ALL56',t)]:
 for k in ['A','R','V','Relapse','Y_process','F','Y_C']:
  a1=sub.copy()
  a1['value']=pd.to_numeric(a1[k],errors='coerce')
  cp=a1.groupby(['root','slot','arm']).value.mean().unstack().dropna()
  rv=(cp['N-H+G']-cp['N-H']).groupby(level=0).mean()
  boots=np.random.default_rng(20261212).choice(rv.to_numpy(),(5000,len(rv))).mean(axis=1)
  lo,hi=100*np.quantile(boots,[.025,.975])
  fn.append(dict(panel=panel,metric=k,paired_cp=len(cp),paired_roots=len(rv),root_delta_pp=100*rv.mean(),CI_lo=lo,CI_hi=hi))
save('fork_intervals_reconstructed',fn)
