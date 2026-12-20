# Offline statistics. Extracted verbatim at function granularity.
import pandas as pd,numpy as np
from functools import lru_cache
from scipy.stats import t
@lru_cache(None)
def draws(n):
 return np.random.default_rng(20261202+n).multinomial(n,np.full(n,1/n),size=5000)/n
def ci(v):
 v=np.array(v);n=len(v);m=v.mean();sd=v.std(ddof=1)
 lo,hi=np.quantile(draws(n)@v,[.025,.975])
 p=2*t.sf(abs(m)/(sd/np.sqrt(n)),n-1) if sd else (1. if m==0 else 0.)
 return m,lo,hi,p
def holm(frame,ix,target):
 ids=frame.loc[ix].sort_values('p').index;p=frame.loc[ids,'p'].to_numpy()
 frame.loc[ids,target]=np.maximum.accumulate(np.minimum(1,p*np.arange(len(p),0,-1)))
def effect(avg,ns,coef):
 w=pd.Series(coef);idx=list(w.index);a=avg[idx].dropna();v=a@w;n=ns.loc[a.index,idx].sum()
 m,l,u,pv=ci(v) if len(v)>1 else (v.mean(),np.nan,np.nan,np.nan)
 return dict(roots=len(v),known_positions='|'.join(f'{k}:{int(n[k])}' for k in idx),estimate=m,pp=100*m,lo=100*l,hi=100*u,p=pv),v
def lookup(q,field):
 h=q.groupby(['root','arm'])[field];return h.mean().unstack(),h.count().unstack().fillna(0)
def both(a,b):return pd.Series(np.where((a==0)|(b==0),0.,np.where((a==1)&(b==1),1.,np.nan)),index=a.index)
L={'L'+str(k):{a:1,b:-1} for k,(a,b) in enumerate([('D_L','F_H+G'),('D_L','G_strong'),('D_L','D_H'),('D_HL','G_strong'),('D_H','G_strong'),('D_HL','D_L'),('D_HL','D_H'),('D_H','F_H+G'),('D_HL','F_H+G')],1)}
T={'T'+str(k):{a:1,b:-1} for k,(a,b) in enumerate([('F_H','S'),('F_H+G','G_strong'),('G_weak','F_H'),('G_strong','F_H'),('G_strong','G_weak'),('FH_Gweak','C0_Gweak')],1)}
I={'I_original':{'F_H+G':1,'G_strong':-1,'F_H':-1,'S':1}}
contr={a+' − '+b:{a:1,b:-1} for a,b in [('G_weak','S'),('G_strong','G_weak'),('F_H','S'),('F_H+G','F_H'),('F_H+G','G_strong'),('D_H','G_strong'),('D_L','G_strong'),('D_HL','D_L'),('D_HL','D_H')]}
contr['2×2']={'D_HL':1,'D_H':-1,'D_L':-1,'G_strong':1}
pairs=dict(contr)
pairs['F_H+G − G_weak']={'F_H+G':1,'G_weak':-1}
pairs['G_weak − F_H']={'G_weak':1,'F_H':-1}
core=['F_H − S','F_H+G − F_H','D_H − G_strong','D_HL − D_L']
