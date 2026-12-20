import json,hashlib
def digest(x):
    if not isinstance(x,(bytes,str)):x=json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    return hashlib.sha256(x.encode('utf-8') if isinstance(x,str) else x).hexdigest()
def expand(slot,byf,cfg):
    f=byf[slot['case_id']]
    return {**f,'slot_id':slot['sample_id'],'state_id':slot['case_id'],'sample_index':slot['sample_index'],'seed':slot['seed'],
            'sampling_params':{**cfg['sampling'],'seed':slot['seed']},'config_sha256':digest(cfg)}
