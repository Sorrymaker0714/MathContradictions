import itertools,math,collections,hashlib,json,scipy,os,sys,re
from scipy import stats
from pathlib import Path
import os,sys,pandas as pd,numpy as np
from threadpoolctl import threadpool_limits
threadpool_limits(1)
O=Path(sys.argv[1])
D=Path(__file__).resolve().parents[1]/'labels'
def read(f):return pd.read_csv(f,low_memory=False)
def out(n,rr):pd.DataFrame(rr).to_csv(O/(n+'.csv'),index=False)
models=['Q4','Q8','Q14','Gemma']
arms=['S','G_weak','G_strong','C0','C0_Gweak','C0+G','F_H','FH_Gweak','F_H+G','D_H','D_L','D_HL']
mem=read(D/'MEMBERS.csv').set_index('root')
pan={'HIST143':sorted(mem.index[mem.HIST143==1])}
z=read(D/'controlled.csv.gz')
p=z[z.primary==1].copy()
from fractions import Fraction
from frozen import lookup,effect,both
fs=read(D/'failure_sample.csv').merge(p,on='draw',validate='1:1')
fs['w']=fs.weight.map(lambda a:float(Fraction(a)))
hu=read(D/'reference120.csv').merge(z[['root','arm','model','draw','Y_process','D_Y_process']],on='draw',suffixes=('_human',''),validate='1:1')
tot=[];stops=[];conditional=[];diff=[];bud=[];tc=[];tcstr=[];hh=[];hs=[];agreement=[];domains=[]
def nratio(a,b):return 100*a/b if b else np.nan
for tag,ids in [('HIST143',pan['HIST143']),*[(name,g) for name,g in pan.items()if name!='HIST143']]:
 g=p[p.root.isin(ids)];s=mem.loc[ids]
 for key in ['domain','H','cert_type','author','version','approval','pool','steps','joint_qc','DSH','target','strict20','boundary17','boundary23','native103','natural116','natural_positive']:
  for val,n in s[key].value_counts(dropna=False).items():domains.append(dict(panel=tag,field=key,category=val,n=n))
 t=g[g.secondary_weight>0]
 for nm,v in [('all12',t),('core9',t[~t.arm.str.startswith('D_')]),('Run1',t[t.run==1]),('Run2',t[t.run==2]),('Run3',t[t.run==3]),('Run3_semantic',t[(t.run==3)&~t['empty']])]:
  for k in ['A','R','V','Relapse','Y_process']:
   v1=v if k!='V' else v[(v.R==1)&(v.D_R==1)]
   a,b=v1[k],v1['D_'+k];n1,n2,n3,n4=[int(((a==l)&(b==r)).sum())for l,r in [(1,1),(1,0),(0,1),(0,0)]];n=n1+n2+n3+n4
   agreement.append(dict(panel=tag,scope=nm,metric=k,available=len(v1),common=n,primary_only=n2,secondary_only=n3,both_yes=n1,both_no=n4,agreement=nratio(n1+n4,n),positive=nratio(2*n1,2*n1+n2+n3),negative=nratio(2*n4,2*n4+n2+n3)))
 tot.append(dict(panel=tag,n=len(ids),positions=len(g),core9=(~g.arm.str.startswith('D_')).sum(),diagnostic=g.arm.str.startswith('D_').sum(),per_arm_per_model=8*len(ids),steps_median=s.steps.median(),DSH=t.root.nunique(),DSH_positions=len(t),DSH_R3_EOS=t[t.run==3]['empty'].sum(),Astra=(s.author=='Astra').sum(),Sol=(s.author=='Sol').sum(),Astra_DSH=s[s.author=='Astra'].DSH.sum(),Sol_DSH=s[s.author=='Sol'].DSH.sum(),pool208=(s.pool==208).sum(),pool80=(s.pool==80).sum(),strict20=s.strict20.sum(),target=s.target.sum(),natural=s.natural116.sum(),natural_H=s.natural_positive.sum(),b17=s.boundary17.sum(),b23=s.boundary23.sum(),qc_hold=(~s.joint_qc).sum(),fallback=(g.route=='EXTERNAL_GEMINI').sum(),semantic3=len(g[g.run==3])-g[g.run==3]['empty'].sum(),eos=g['empty'].sum(),length=g.length.sum(),missing=g.route.eq('HISTORICAL_MISSING').sum(),review=g.qc.eq('REVIEW').sum(),Y_null=g.Y_process.isna().sum(),F_null=g.F.isna().sum(),Y_C_null=g.Y_C.isna().sum()))
 q=g[(g.model=='Q14')&g.arm.isin(['G_weak','C0_Gweak','FH_Gweak','G_strong','C0+G','F_H+G'])].copy()
 q['endcat']=np.select([q['empty'],q.length,q.end.eq('stop')],['EOS','limit','natural'],default='other')
 q['U']=both(q.A,1-q.R);q['B']=both(q.R,1-q.V);q['A0']=1-q.A;q['Y0']=1-q.Y_process;q['R0']=1-q.R
 q['stage']=np.select([q.A0==1,q.U==1,q.B==1,q.Y_process==1],['A0','U','B','Y'],default='unknown')
 assert q.stage.eq('unknown').equals(q.Y_process.isna())
 for arm,w in q.groupby('arm'):
  for term in ['all','limit','nonlimit','natural','EOS','other']:
   u=w if term=='all'else w[~w.length]if term=='nonlimit'else w[w.endcat==term]
   row=dict(panel=tag,arm=arm,end=term,n=len(u),unknown=u.Y_process.isna().sum(),tokens_median=u.generated.median(),tokens_q25=u.generated.quantile(.25),tokens_q75=u.generated.quantile(.75))
   for k in ['A','R','Y_process','F','A0','U','B','Relapse','R0','Y0','Y_C']:
    row[k]=int(u[k].sum());row[k+'_den']=u[k].count()
    conditional.append(dict(panel=tag,arm=arm,end=term,event=k,num=row[k],event_given_stop_den=u[k].count(),event_given_stop_pct=nratio(row[k],u[k].count()),stop_given_event_den=w[k].sum(),stop_given_event_pct=nratio(row[k],w[k].sum())))
   stops.append(row)
 for condition in ['all','limit','nonlimit','natural','EOS']:
  zt=pd.DataFrame([x for x in stops if x['panel']==tag and x['end']==condition]).set_index('arm')
  for l,r in [('F_H+G','C0+G'),('FH_Gweak','C0_Gweak'),('F_H+G','FH_Gweak'),('G_strong','G_weak'),('FH_Gweak','G_weak')]:
   diff.append(dict(panel=tag,lhs=l,rhs=r,end=condition,**{f:zt.loc[l,f]-zt.loc[r,f]for f in ['n','A','R','A0','U','B','Y_process','unknown','F']}))
 av,ns=lookup(q,'Y_process');coef={'F_H+G':1,'C0+G':-1};r,vec=effect(av,ns,coef)
 nat,_=effect(*lookup(q[q.endcat=='natural'],'Y_process'),coef)
 qq=q[q.arm=='F_H+G'];need=int(q[q.arm=='C0+G'].Y_process.sum()-qq.Y_process.sum())
 a=qq[qq.length&qq.Y_process.eq(0)];gain=np.sort([100/len(vec)/ns.loc[k,'F_H+G']for k in a.root if k in vec.index])
 bud.append(dict(panel=tag,eligible=len(a),need=need,fraction_pct=nratio(need,len(a)),base_pp=r['pp'],lo_at_need=r['pp']+gain[:need].sum(),hi_at_need=r['pp']+gain[::-1][:need].sum(),min_count_best=np.searchsorted(gain[::-1].cumsum(),-r['pp'])+1,min_count_worst=np.searchsorted(gain.cumsum(),-r['pp'])+1,natural_n=nat['roots'],natural_pp=nat['pp'],natural_lo=nat['lo'],natural_hi=nat['hi']))
 for arm,up in fs.groupby('arm'):
  pop=q[(q.arm==arm)&(q.Y_process==0)];t0=up[up.root.isin(ids)]
  for typ,orig in up.groupby('outcome'):
   keep=t0[t0.outcome==typ];st={'NO_ATTEMPT':'A0','ATTEMPT_NO_REPAIR':'U','REPAIR_INVALID':'B'}[typ]
   tcstr.append(dict(panel=tag,arm=arm,stratum=typ,N_h=orig.N_h.iloc[0],n_h=len(orig),N_domain=pop.stage.eq(st).sum(),n_domain=len(keep),pi=orig.pi.iloc[0],weight=orig.weight.iloc[0],yes=(keep.W_checking_loop=='YES').sum()))
  for term,t0a in [('all',t0),('limit',t0[t0.length]),('nonlimit',t0[~t0.length])]:
   den=t0a.w.sum();yes=t0a.W_checking_loop.eq('YES');neg=(t0a.CODEX_checking_loop=='NO')&(t0a.DSH_checking_loop=='NO');pos=(t0a.CODEX_checking_loop=='YES')&(t0a.DSH_checking_loop=='YES')
   tc.append(dict(panel=tag,arm=arm,stop=term,domain=len(pop),n=len(t0a),yes=int(yes.sum()),weight_sum=den,weighted_pct=nratio(t0a.w[yes].sum(),den),lower=nratio(t0a.w[pos].sum(),den),upper=nratio(t0a.w[~neg].sum(),den),codex_n=t0a.CODEX_checking_loop.isin(['YES','NO']).sum(),second_n=t0a.DSH_checking_loop.isin(['YES','NO']).sum()))
for tag,ids in [('HISTORICAL_120',set(hu.root)),*pan.items()]:
 d=hu[hu.root.isin(ids)]
 for stratum,k in hu.groupby(['stage','model','stratum']):
  w0=k[k.root.isin(ids)]
  hs.append(dict(panel=tag,stage=stratum[0],model=stratum[1],stratum=stratum[2],historical=len(k),retained=len(w0),pi1=k.pi1.iloc[0],pi2=k.pi2.iloc[0],weight=k.two_stage_weight.iloc[0],weight_sum=w0.two_stage_weight.sum()))
 for j0 in ['Y_process','D_Y_process']:
  g=d.dropna(subset=[j0,'Y_process_human']);w=g.two_stage_weight;match=g[j0].eq(g.Y_process_human)
  hh.append(dict(panel=tag,judge=j0,retained=len(d),roots=d.root.nunique(),common=len(w),same=match.sum(),sum_weights=w.sum(),weighted=nratio(w[match].sum(),w.sum()),kish=w.sum()**2/(w@w)))
for k,v in dict(PANEL_QC=tot,DISTRIBUTIONS=domains,Q14_TERMINATION=stops,Q14_CONDITIONAL=conditional,Q14_BUDGET=bud,Q14_SPLIT=diff,TASK_C=tc,TASK_C_STRATA=tcstr,HUMAN120_DOMAIN=hh,HUMAN120_STRATA=hs,AGREEMENT_ALL=agreement).items():out(k,v)
