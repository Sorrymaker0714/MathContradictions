"""Reconstruct only from locally supplied ProcessBench. Python 3.10+, standard library."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(x):
    return hashlib.sha256(x if isinstance(x,bytes) else x.encode('utf8')).hexdigest()
def canonical(row):
    return json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def ensure(ok,msg):
    if not ok: raise ValueError(msg)
def verify(x,h,label):
    ensure(digest(x)==h,label+' digest mismatch')
def locate(s,h,n):
    # No quote or preselected occurrence stored. Retain all exact matches.
    hits=[i for i in range(len(s)-n+1) if digest(s[i:i+n])==h]
    ensure(hits,'anchor not found')
    return dict(text=s[hits[0]:hits[0]+n],all_matches=[[i,i+n] for i in hits])
def build(src,target,limit=223):
    ensure(not target.exists() and not target.is_symlink(),'output must be a new path')
    plan=json.loads((ROOT/'recipes.json').read_text('utf8'))
    with (ROOT/'MANIFEST.csv').open(encoding='utf8',newline='')as f:rows=list(csv.DictReader(f))
    ensure(len(rows)==len(set(r['sample_id'] for r in rows))==223,'invalid index')
    rows=rows[:limit]
    db={}
    for split,h in plan['splits'].items():
        file=src/(split+'.json')
        data=file.read_bytes()
        arr=json.loads(data)
        ensure(isinstance(arr,list),'invalid split')
        records={r['id']:r for r in arr}
        ensure(len(records)==len(arr),'duplicate ID')
        required={r['problem_id']for r in rows if r['source']==split}
        ensure(required<=records.keys(),'missing ID in '+split)
        verify(data,h,'wrong split version or bytes '+split)
        db[split]=records
    built=[];status=[]
    for r in rows:
        key=r['seq'];raw=db[r['source']][r['problem_id']];op=plan['recipes'][key]
        verify(canonical(raw),op['source_sha'],'record '+key)
        q=raw['problem'];verify(q,r['problem_sha'],'question '+key)
        base='\n\n'.join(raw['steps'])[:op['cut']]
        verify(base,op['base_sha'],'base '+key)
        prefix=base
        for start,end,insert in reversed(op['edits']):
            ensure(0<=start<=end<=len(base),'edit outside prefix')
            prefix=prefix[:start]+insert+prefix[end:]
        verify(prefix,r['prefix_sha'],'prefix '+key)
        applied={'EMPTY':'','WEAK':'\n\n'+plan['weak']}.get(op['append'])
        prefill=None
        if applied is not None:
            verify(applied,r['applied_sha'],'applied '+key)
            prefill=prefix+applied
            verify(prefill,r['prefill_sha'],'prefill '+key)
        obj=dict(sample_id=r['sample_id'],problem=q,prefix=prefix,applied=applied,prefill=prefill,
                 E0=locate(prefix,*op['E0']),P0=locate(prefix,*op['P0']),
                 text=None,text_status='INDEX_ONLY',applied_status=op['append'])
        built.append((key,obj))
        status.append(dict(seq=key,problem=digest(q),prefix=digest(prefix),applied=digest(applied) if applied is not None else '',prefill=digest(prefill) if prefill is not None else '',reason=op['append'],text='INDEX_ONLY'))
    target.mkdir(parents=True,exist_ok=False)
    for key,obj in built:
        (target/(key.zfill(2)+'.json')).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    with (target/'CHECK.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(status[0]));w.writeheader();w.writerows(status)
    print('Base pass only. Verified',len(built),'records. Complete assistant prefills:',sum(x['prefill'] is not None for _,x in built),'. Continuations: 0 (index only).')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--processbench-dir',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    try:build(args.processbench_dir,args.output)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        sys.exit('RECONSTRUCTION FAILED: '+str(exc))