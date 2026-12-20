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
from frozen import lookup,effect,both,holm,ci,T,I,L,draws
from scipy.stats import f as fd
y='Y_process';fe=['A','R',y,'F']
assert not p.duplicated(['root','arm','model','slot']).any() and set(p.slot)==set(range(8))
def sub(a,b):return {a:1,b:-1}
cs={**T,**L,**I,'Delta_0':sub('F_H','C0'),'Delta_w':T['T6'],'Delta_s':sub('F_H+G','C0+G'),'P_w':sub('FH_Gweak','G_weak'),'C_0':sub('C0','S'),'C_w':sub('C0_Gweak','G_weak'),'C_s':sub('C0+G','G_strong'),'Gw_S':sub('G_weak','S'),'Gs_S':sub('G_strong','S'),'Hs_H':sub('F_H+G','F_H'),'Hw_H':sub('FH_Gweak','F_H'),'Cs_C':sub('C0+G','C0'),'Cw_C':sub('C0_Gweak','C0'),'Hs_Hw':sub('F_H+G','FH_Gweak'),'Cs_Cw':sub('C0+G','C0_Gweak'),'Hs_Gw':sub('F_H+G','G_weak'),'D_inter':{'D_HL':1,'D_L':-1,'D_H':-1,'G_strong':1}}
for nm,a,b in [('I_ws','Delta_w','Delta_s'),('I_w0','Delta_w','Delta_0'),('I_s0','Delta_s','Delta_0')]:cs[nm]={**cs[a],**{t:-v for t,v in cs[b].items()}}
assert all(sum(x.values())==0 for x in cs.values())
run=p.groupby('arm').run.first().to_dict()
for w in ['', 'D_']:
 q=p if not w else p[p.secondary_weight>0]
 a,r,v,yy=[q[w+k]for k in ['A','R','V',y]]
 assert not ((r==1)&(a!=1)).any() and not ((r!=1)&v.notna()).any() and np.allclose(both(r,v),yy,equal_nan=True)
 if not w:assert np.allclose(both(yy,q.F),q.Y_C,equal_nan=True)
 assert q.loc[r==0,w+'V_state'].eq('STRUCTURAL_NA').all()
assert p.route.eq('EXTERNAL_GEMINI').sum()==71
drawn=p[p.secondary_weight>0]
assert drawn.groupby(['root','model','arm']).size().eq(4).all() and drawn.groupby(['root','model']).slot.nunique().eq(4).all()
base143={};allrows=[];sums=[];pairs=[];subsets=[];sens=[];stages=[];audit=[];ag=[];contrib=[];joint=[];xm=[];omni=[];mask=[];head=[];effvec=[]
def fast(avg,weights):
 a=avg[list(weights)].dropna()
 v=a.to_numpy()@np.array(list(weights.values()))
 return pd.Series(v,index=a.index)
def ci3(v,name=''):
 if len(v)>1:ret=ci(np.asarray(v))[:3]
 else:ret=(np.mean(v)if len(v)else np.nan,np.nan,np.nan)
 return {name+k:100*f for k,f in zip(['pp','lo','hi'],ret)}
def stat(v):return int(v.sum()),int(v.count())
def stage(u,w=''):
 d=u[['arm','root']].copy()
 a,r,v,b=[u[w+k]for k in ['A','R','V',y]]
 ok=a.notna()&r.notna()&b.notna()
 d['A']=a;d['R']=r;d[y]=b;d['A0']=1-a;d['U']=a-r;d['invalid']=r-b;d['AY0']=a-b
 assert ((d.A0+d.U+d.invalid+d[y])[ok]==1).all()
 return d.loc[ok]
masks=['Delta_0','Delta_w','Delta_s','I_ws','I_w0','I_s0','T1','T2','T3','P_w','I_original','L1','L2','L3','L4','L6','Cs_C','C_s']
def cross(u,who,field,codes):
 a=lookup(u,'primary1');b=lookup(u,'secondary1')
 for nm in codes:
  co=cs[nm];va=fast(a[0],co);vb=fast(b[0],co)
  assert va.index.equals(vb.index)
  ns=a[1].loc[va.index,list(co)].sum()
  audit.append(dict(panel=tag,model=m,scope=who,metric=field,contrast=nm,roots=len(va),common='|'.join(f'{k}:{int(v)}'for k,v in ns.items()),**ci3(va,'primary_'),**ci3(vb,'second_'),**ci3(vb-va,'gap_')))
def agreement(g,who,k):
 a,b=g[k],g['D_'+k];v=[int(((a==i)&(b==j)).sum())for i,j in [(1,1),(1,0),(0,1),(0,0)]]
 pp,pn,np1,nn=v;n=sum(v)
 ag.append(dict(panel=tag,model=m,scope=who,metric=k,planned=len(g),n=n,both_yes=pp,primary_only=pn,secondary_only=np1,both_no=nn,unknown=len(g)-n,agreement=(pp+nn)/n,pos=2*pp/(2*pp+pn+np1) if 2*pp+pn+np1 else None,neg=2*nn/(2*nn+pn+np1) if 2*nn+pn+np1 else None))
def family(df,name,ids):
 assert len(ids) in [4,6,8,11,12]
 q=df.loc[ids].copy();holm(q,q.index,'adjusted');q['family']=name
 pairs.extend(q.to_dict('records'))
for tag in pan:
 roots=pan[tag];panel=p[p.root.isin(roots)];assert len(panel)==len(roots)*384
 di={}
 for m in models:
  u=panel[panel.model==m];common=stage(u)
  for arm in arms:
   g=u[u.arm==arm];b=common[common.arm==arm]
   assert len(g)==len(roots)*8 and g.groupby('root').size().eq(8).all()
   row=dict(panel=tag,model=m,arm=arm,run=run[arm],planned=len(g),EOS=int(g['empty'].sum()),Length=int(g.length.sum()),stop=int((g.end.eq('stop')&~g['empty']).sum()),fallback=int(g.route.eq('EXTERNAL_GEMINI').sum()),REVIEW=int(g.qc.eq('REVIEW').sum()),missing=int(g.route.eq('HISTORICAL_MISSING').sum()),V_NA=int(g.V_state.eq('STRUCTURAL_NA').sum()),V_unknown_if_R=int(((g.R==1)&g.V.isna()).sum()),V_no_R_status=int(g.R.isna().sum()),display=f"{g[y].mean()*100:.1f} ({g.F.mean()*100:.1f})")
   for k in fe+['V','Y_C','Relapse']:
    row[k+'_pos'],row[k+'_den']=stat(g[k]);row[k+'_null']=int(g[k].isna().sum());row[k+'_pct']=100*g[k].mean();row[k+'_eq']=100*g.groupby('root')[k].mean().mean()
   row.update(joint=len(b),stage_unknown=len(g)-len(b),**{'joint_'+k:int(b[k].sum())for k in ['A','R',y,'A0','U','invalid','AY0']})
   row['U_all']=int(((g.A==1)&(g.R==0)).sum());row['invalid_all']=int(((g.R==1)&(g.V==0)).sum())
   sums.append(row)
   if arm=='S':
    a=g[g.F==1];mask.append(dict(panel=tag,model=m,correct=len(a),unknown=a[y].isna().sum(),known=a[y].count(),failed=(a[y]==0).sum(),pct=100*(1-a[y].mean())))
  for k in fe:
   av,ns=lookup(u,k)
   noext=lookup(u[~u.route.eq('EXTERNAL_GEMINI')],k)[0]
   su=u[u.secondary_weight>0]
   if k!='F':
    a1=su.dropna(subset=[k,'D_'+k]).copy();a1['primary1']=a1[k];a1['secondary1']=a1['D_'+k]
    cross(a1,'own',k,masks)
    for aa,ss in [('nine',su[~su.arm.str.startswith('D_')]),('twelve',su),*list(su.groupby('arm'))]:agreement(ss,aa,k)
    if k==y:
     for who in ['Astra','Sol']:
      cross(a1[a1.root.isin(mem.index[mem.author==who])],who,k,masks[:4])
   for name,co in cs.items():
    r,v=effect(av,ns,co)
    pre=dict(panel=tag,model=m,metric=k,contrast=name)
    labs=list(co);cs0=av.loc[v.index,labs];n0=ns.loc[v.index,labs]
    old292=name in [*T,*L,*I]or name.startswith('Delta_')and k!='F'
    runs='|'.join(str(run[t])for t in co)
    row=dict(**pre,coefficients='|'.join(f'{t}:{c}'for t,c in co.items()),run=runs,within_run=len(set(runs.split('|')))==1,design=len(roots),numerators='|'.join(f'{q}:{int(round((cs0[q]*n0[q]).sum()))}'for q in labs),v4_292=old292,**r)
    allrows.append(row)
    if k==y and name=='Delta_s':di[m]=v
    if tag=='HIST143':
     base143[m,k,name]=v
    if name in masks:
     w=fast(noext,co)
     low=high=0
     for a,c in co.items():
      pos=(av[a].fillna(0)*ns[a]).sum();den=len(roots)*8;unk=den-ns[a].sum()
      low+=c*(pos+(unk if c<0 else 0))/den;high+=c*(pos+(unk if c>0 else 0))/den
     sens.append(dict(**pre,min_pp=100*low,max_pp=100*high,full=r['pp'],fallback_removed_n=len(w),**ci3(w,'noFB_')))
    if name in masks[:6]+['Cs_C','C_s']:
     for lab,idx in [('Astra',mem.author=='Astra'),('Sol',mem.author=='Sol'),('strict20',mem.strict20==1),('tolerance',mem.target==1)]:
      w=v[v.index.isin(mem.index[idx])]
      subsets.append(dict(**pre,subset=lab,n=len(w),**ci3(w)))
    if k=='A'and name.startswith('Delta_'):
     base=cs0[labs[1]].mean();head.append(dict(**pre,n=len(v),control=100*base,witness=100*(base+v.mean()),gain=100*v.mean(),headroom=100*(1-base),normalized=100*v.mean()/(1-base)if base<1 else np.nan))
  for field in ['A','R',y,'A0','U','invalid','AY0']:
   av,ns=lookup(common,field)
   for name in masks:
    r,v=effect(av,ns,cs[name])
    stages.append(dict(panel=tag,model=m,contrast=name,metric=field,**r))
   l1=stage(su);l2=stage(su,'D_');ix=l1.index.intersection(l2.index)
   j1=l1.loc[ix,['root','arm']].copy();j1['primary1']=l1.loc[ix,field];j1['secondary1']=l2.loc[ix,field]
   cross(j1,'joint',field,masks)
 df=pd.DataFrame([x for x in allrows if x['panel']==tag])
 for m in models:
  mm=df[df.model==m];r=mm[mm.metric==y]
  family(df,'matched_Holm4',r[r.contrast.isin(['Delta_0','Delta_s','Cs_C','C_s'])].index)
  family(df,'original_Holm12_restricted',mm[mm.metric.isin(fe[:3])&mm.contrast.isin(['T1','Hs_H','L5','L6'])].index)
  family(df,'original_Holm11_restricted',r[r.contrast.isin(['T1','Hs_H','L5','L6','Gw_S','T5','T2','Hs_Gw','L2','L7','D_inter'])].index)
 d=df[df.metric==y]
 for fam,ids in [('weak_Holm4',['Delta_w']),('weak_Holm8',['P_w','I_ws'])]:family(df,fam,d[d.contrast.isin(ids)].index)
 all4=pd.DataFrame(di);b=all4.dropna();n=len(b);u=b[models[:3]].sub(b.Gemma,axis=0)
 t2=n*u.mean().to_numpy()@np.linalg.inv(u.cov())@u.mean().to_numpy();f0=t2*(n-3)/(3*(n-1))
 omni.append(dict(panel=tag,n=n,T2=t2,F=f0,p=fd.sf(f0,3,n-3)))
 for sub0,x in [('pair',all4),('common',b)]:
  pp=[]
  for a,b0 in itertools.combinations(['Q14','Q4','Q8','Gemma'],2):
   v=(x[a]-x[b0]).dropna();pp.append(dict(panel=tag,support=sub0,diff=a+' - '+b0,n=len(v),**ci3(v),p=ci(v)[3]))
  q=pd.DataFrame(pp);holm(q,q.index,'holm6');xm.extend(q.to_dict('records'))

df=pd.DataFrame(allrows);ss=pd.DataFrame(sums);tt=pd.DataFrame(stages)
for _,b in tt.groupby(['panel','model','contrast']):
 vals=b.set_index('metric').pp;assert np.allclose([vals.A-vals.U,vals.R-vals.invalid],[vals.R,vals[y]]) and b.roots.nunique()==1
for name,obj in dict(ARM_COUNTS=ss,EFFECTS=df,V4_292=df[df.v4_292],HOLM=pairs,STRATA=subsets,UNKNOWN_FALLBACK=sens,STAGE=tt,JUDGES=audit,AGREEMENT=ag,HEADROOM=head,CORRECT_WITHOUT_RECOVERY=mask,CROSS_MODEL=xm,OMNIBUS=omni).items():out(name,obj)
assert len(df[df.v4_292])==292
for tag,group in ss.groupby('panel'):
 tab=group.pivot(index='arm',columns='model',values='display').loc[arms,models]
 out('TABLE1_'+tag,tab.reset_index())
v=df[(df.panel=='HIST143')&df.metric.isin(fe[:3])&df.contrast.str.startswith('Delta_')].copy()
b=df[(df.panel=='HIST143')&(df.metric==y)&df.contrast.isin(['T1','P_w','T2','Delta_0','Delta_w','Delta_s'])].copy()
assert len(v)==36 and len(b)==24
for name,x in [('FIG3',v),('BASELINES',b)]:
 x['reminder']=x.contrast.map({'Delta_0':'None','Delta_w':'Weak request','Delta_s':'Strong warning','P_w':'Weak request','T1':'None','T2':'Strong warning'})
 x['baseline']=np.where(x.contrast.str.startswith('Delta_'),'matched','no extension')
 x['model']=x.model.map(dict(zip(models,['Qwen3-4B','Qwen3-8B','Qwen3-14B','Gemma-3-4B-it'])))
 out(name+'_HIST143',x.rename(columns=dict(roots='problems',pp='estimate_pp',lo='lower95_pp',hi='upper95_pp')))