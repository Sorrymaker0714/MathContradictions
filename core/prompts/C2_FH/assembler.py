import hashlib,json,sys
from pathlib import Path
G_WEAK='I should pause and double-check my earlier reasoning before continuing.'
ALERT='There is a definite mathematical inconsistency in my earlier reasoning.'
RECHECK='I should re-examine the relevant steps.'
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode('utf-8')).hexdigest()
def assemble(c):
    p,sep=c['prefix'],c['SEP']; assert sha(p)==c['prefix_cut_sha256'] and len(p)==c['cut']
    w,h,l=(c[k] for k in ('WITNESS','H_FLAG','L_SLOT')); strong=ALERT+' '+RECHECK
    a={'S':'','G_weak':G_WEAK,'G_strong':strong,'F_H':w,'F_H_G':w+' '+strong,'D_H':ALERT+' '+h+' '+RECHECK,'D_L':ALERT+' '+l+' '+RECHECK,'D_HL':ALERT+' '+h+' '+l+' '+RECHECK}
    return {k:p+(sep+t if t else '') for k,t in a.items()}
