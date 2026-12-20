"""Offline assembly only. Caller supplies authorized Unicode strings, not file paths."""
from hashlib import sha256
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from prompts.C2_FH.assembler import assemble,G_WEAK,ALERT,RECHECK
def apply(prefix,cut,prefix_digest,witness,symptom,location,matched=None):
    if len(prefix)!=cut or sha256(prefix.encode('utf8')).hexdigest()!=prefix_digest:
        raise ValueError('Check the frozen Unicode cut and bytes')
    a=assemble(dict(prefix=prefix,cut=cut,prefix_cut_sha256=prefix_digest,SEP='\n\n',WITNESS=witness,H_FLAG=symptom,L_SLOT=location))
    a['F_H+G']=a.pop('F_H_G')
    if matched is not None:
        a['C0']=prefix+'\n\n'+matched
        a['C0+G']=a['C0']+' '+ALERT+' '+RECHECK
        a['C0_Gweak']=a['C0']+' '+G_WEAK
        a['FH_Gweak']=a['F_H']+' '+G_WEAK
    return a
def exposure_seed(root,slot):
    msg='\0'.join(['ECPS_V1_3_NATURAL_CONTINUATION_SCALE01_N16_V1','20260912',root,str(slot)])
    return int(sha256(msg.encode('utf8')).hexdigest()[:8],16)
if __name__=='__main__':
    p='x\nα'
    d=apply(p,len(p),sha256(p.encode()).hexdigest(),'w','h','l','c')
    assert len(d)==12 and d['S']==p and d['F_H+G']==p+'\n\nw '+ALERT+' '+RECHECK
    assert d['C0_Gweak']==d['C0']+' '+G_WEAK
    print('Assembly smoke check passed')
