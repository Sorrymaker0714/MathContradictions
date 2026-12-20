import numpy as np,pandas as pd,sys,json
from pathlib import Path
from collections import Counter
pre={'statistical_primary': {'B': 50000, 'seed': 20261029}}
def rank(x):
 v,inv,counts=np.unique(x,return_inverse=True,return_counts=True);ends=np.cumsum(counts);return ((ends-counts+1+ends)/2)[inv]
def het(k):
 k=np.asarray(k,dtype=np.int64);n=len(k);K=int(k.sum());obs=int(np.sum(k*(k-1)//2));B=pre['statistical_primary']['B'];rng=np.random.default_rng(pre['statistical_primary']['seed'])
 if n<2 or K<2:return {'n':n,'K':K,'T':obs,'p':1.,'status':'NOT_ESTIMABLE_TOO_FEW_POSITIVES','B':B}
 null=rng.multivariate_hypergeometric(np.full(n,8),K,size=B);tt=np.sum(null*(null-1)//2,axis=1);ex=int(np.sum(tt>=obs))
 return {'n':n,'K':K,'T':obs,'p':(ex+1)/(B+1),'extreme_simulations':ex,'status':'ESTIMABLE','B':B}
def rep(x,y,strata):
 x=np.asarray(x);y=np.asarray(y);n=len(x);B=pre['statistical_primary']['B']
 if n<3 or len(set(x))<2 or len(set(y))<2:return {'n':n,'rho':None,'p':1.,'status':'NOT_ESTIMABLE_CONSTANT_OR_N_LT3','strata':dict(Counter(strata)),'B':B}
 a=rank(x);b=rank(y);a-=a.mean();b-=b.mean();den=float(np.sqrt(np.sum(a*a)*np.sum(b*b)));rho=float(a@b/den);rng=np.random.default_rng(pre['statistical_primary']['seed']);strata=np.array(strata);vals=np.zeros(B);variable=False
 for s in sorted(set(strata)):
  idx=np.where(strata==s)[0];bs=b[idx]
  if len(idx)>1 and np.ptp(bs)>0 and np.ptp(a[idx])>0:variable=True
  if len(idx)==1:vals+=float(a[idx]@bs)
  else:vals+=rng.permuted(np.broadcast_to(bs,(B,len(idx))),axis=1)@a[idx]
 if not variable:return {'n':n,'rho':rho,'p':1.,'status':'NOT_ESTIMABLE_NO_WITHIN_SPLIT_VARIATION','strata':dict(Counter(strata.tolist())),'B':B}
 ex=int(np.sum(vals/den>=rho-1e-12));return {'n':n,'rho':rho,'p':(ex+1)/(B+1),'extreme_simulations':ex,'status':'ESTIMABLE','strata':dict(Counter(strata.tolist())),'B':B}
def holm(pp):
 order=sorted(range(len(pp)),key=lambda i:pp[i]);out=[1.]*len(pp);last=0.
 for r,i in enumerate(order):last=max(last,min(1.,(len(pp)-r)*pp[i]));out[i]=last
 return out

base=Path(__file__).resolve().parents[1]/'labels'
out=Path(sys.argv[1])
w=pd.read_csv(base/'screened120.csv',keep_default_na=False)
w=w[w.native103.eq(1)]
rows=[]
stratum=w.groupby('root_id').split.first()
for judge in ('codex','deepseek'):
 v=w[judge+'_measurement']
 keys=[w.root_id,w.sample_index.ge(8)]
 s=v.eq('YES').groupby(keys).sum().unstack().where(v.isin(['YES','NO']).groupby(keys).sum().unstack().eq(8)).sort_index()
 assert len(s)==103
 p=s.dropna()
 for test,z in [('heterogeneity',het(s[True].dropna().tolist())),('replication',rep(p[False].to_numpy(),p[True].to_numpy(),stratum.loc[p.index].tolist()))]:
  rows.append(dict(judge=judge,test=test,**z))
for r,padj in zip(rows,holm([r['p']for r in rows])):r['holm4_p']=padj
(out/'tests103.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
b=pd.read_csv(base/'boundary.csv')
b=b[b.qualified.eq(1)]
s=b[b.root_id.isin(b[b.arm.eq('Same_side')].root_id)].copy()
assert s.groupby('root_id').arm.nunique().eq(3).all() and s.final_target_H.isin(['YES','NO']).all()
s['yes']=s.final_target_H.eq('YES')
s.groupby(['direction','arm']).yes.agg(['sum','size']).reset_index().to_csv(out/'boundary_same_side.csv',index=False)
