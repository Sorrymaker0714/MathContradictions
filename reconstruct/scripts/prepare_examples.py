"""V4.1 private reader extension. No inference. Never execute embedded problem code."""
import argparse, csv, json, io, sys
from pathlib import Path
from base_restore import digest,canonical,ensure,verify,ROOT,build
def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def save(f,x):
    f.write_bytes((json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode())
def csvout(f,x):
    with f.open('x',encoding='utf-8',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(x[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(x)
def load(f):return json.loads(f.read_bytes())
def guard(d):
    index={}
    for line in (d/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,n=line.split('  ',1)
        ensure(n not in index and (d/n).resolve().is_relative_to(d.resolve()),'manifest key')
        verify((d/n).read_bytes(),h,n)
        index[n]=h
    return index
def run(a):
    target=a.output
    ensure(not target.exists() and not target.is_symlink(),'existing destination')
    guard(ROOT)
    manifest=rows(ROOT/'MANIFEST.csv')
    expected=rows(ROOT/'component_index.csv')
    limit=40 if a.base40 else 223
    ensure(len(manifest)==223 and len(expected)==272,'wrong edition')
    manifest=manifest[:limit]

    parts={}
    if a.texts_dir:
        d=a.texts_dir
        guard(d)
        items=load(d/'components.json')

        ensure(isinstance(items,list),'component list')
        last=-1
        for x in items:
            ensure(set(x)=={'key','root','scope','kind','codepoints','sha256','text'},'extra or missing fields')
            i=next((i for i,w in enumerate(expected) if w['key']==x['key']),-1)
            ensure(i>last,'invalid key, duplicate or out of order')
            last=i
            ensure(all(x[k]==v for k,v in expected[i].items()),'binding mismatch')
            ensure(isinstance(x['text'],str) and len(x['text'])==int(x['codepoints']),'text length')
            verify(x['text'],x['sha256'],x['key'])
            parts[x['key']]=x['text']
    if a.base40:
        expected=expected[:89]
        parts={x['key']:parts[x['key']] for x in expected if x['key'] in parts}
    if a.require_complete:ensure(len(parts)==len(expected),'incomplete components')
    build(a.processbench_dir,target/'base',limit)
    base={x['seq']:load(target/'base'/(x['seq'].zfill(2)+'.json')) for x in manifest}
    positions=load(ROOT/'positions.json')
    # The fixed strings are present in the historical statistical core.
    constants={}
    if a.core_dir:
        import ast
        f=a.core_dir/'prompts/C2_FH/assembler.py'
        verify(f.read_bytes(),'f104bf74a1eae61044a97c666338ae2e24a8ed80d386aded9ed9ef9bc516d7cd','core constants')
        for x in ast.parse(f.read_bytes()).body:
            if isinstance(x,ast.Assign) and x.targets[0].id in ('G_WEAK','ALERT','RECHECK'):
                constants[x.targets[0].id]=ast.literal_eval(x.value)
    weak=load(ROOT/'recipes.json')['weak']
    if constants:ensure(weak==constants['G_WEAK'],'weak reminder')
    alert=constants.get('ALERT')
    recheck=constants.get('RECHECK')
    def join(*xs):return None if None in xs else ' '.join(xs)
    strong=join(alert,recheck)
    logical={}
    for rec in rows(ROOT/'matrix.csv'):
        r,arm=rec['root'],rec['arm']
        j=next(base[x['seq']] for x in manifest if x['root']==r)
        w,c,h,l=[parts.get(r+'.'+s) for s in ('F_H','C0','H_FLAG','L_SLOT')]
        suffix={'S':'','G_weak':weak,'G_strong':strong,'F_H':w,'F_H+G':join(w,strong),'FH_Gweak':join(w,weak),
                'C0':c,'C0+G':join(c,strong),'C0_Gweak':join(c,weak),'D_H':join(alert,h,recheck),
                'D_L':join(alert,l,recheck),'D_HL':join(alert,h,l,recheck)}[arm]
        more=('\n\n'+suffix if suffix else suffix)
        pf=None if more is None else j['prefix']+more
        if pf is not None:
            verify(pf,rec['prefill'],arm)
            verify(more,rec['applied'],arm)
            verify(canonical(dict(user=j['problem'],assistant_prefill=pf)),rec['canonical'],arm)
        logical[r,arm]=dict(root=r,arm=arm,user=j['problem'],applied=more,assistant_prefill=pf,
                            canonical=rec['canonical'] if pf is not None else None)
    regs=rows(ROOT/'registration.csv')
    ensure(len(logical)==144 and len(regs)==len(set((x['root'],x['arm'],x['model'])for x in regs))==576,'design')
    for x in regs:
        h=logical[x['root'],x['arm']]['canonical']
        if h:ensure(h==x['canonical_sha256'],'registration')
    save(target/'inputs.json',list(logical.values()))
    status=[];count=0
    for i,x in enumerate(manifest,1):
        n=x['seq'];j=base[n];pos=positions[n]
        ensure(str(i)==n and j['sample_id']==x['sample_id'],'draw binding')
        for f in ('E0','P0'):
            ensure(pos[f] in j[f]['all_matches'],'frozen anchor')
            j[f]['frozen_span']=pos[f]
        if x['panel']=='C2':j['applied']=logical[x['root'],x['arm']]['applied']
        if x['branch']=='fork':
            par=parts.get('parent.00350.3')
            if par is not None:
                ensure(len(par)==pos['t_H']==512 and digest(par)==pos['before_H_inclusive_sha'],'parent')
                j['applied']=par if x['arm']=='N-H' else join(par,strong)
        j['prefill']=None if j['applied'] is None else j['prefix']+j['applied']
        j['text']=parts.get(x['component'])
        j['text_status']='EXACT' if j['text'] is not None else 'WITHHELD'
        if j['applied'] is not None:j['applied_status']='EXACT'
        j['coordinates']=pos
        row={'seq':n,'sample_id':x['sample_id']}
        for field in ('problem','prefix','applied','prefill','text'):
            v=j[field];row[field]=None if v is None else digest(v)
            if v is not None:
                verify(v,x[field+'_sha'],n+' '+field)
                count+=1
        status.append(row)
        save(target/(n.zfill(2)+'.json'),j)
    csvout(target/'FIELDS.csv',status)
    ev=0
    for r in rows(ROOT/'EVIDENCE.csv'):
        if int(r['seq'])>limit: continue
        j=base[r['seq']];txt=j[r['field']]
        if txt is not None:
            verify(txt[int(r['start']):int(r['end'])],r['sha256'],r['evidence_id'])
            ev+=1
    stats=dict(components=len(parts),texts=sum(x['text']!=None for x in status),prefills=sum(x['prefill']!=None for x in status),
               strings=count,evidence=ev,logical_inputs=sum(x['canonical']!=None for x in logical.values()),
               linked_registrations=sum(logical[x['root'],x['arm']]['canonical']!=None for x in regs))
    if a.require_complete:ensure((count,ev,stats['logical_inputs'])==(5*limit,224 if a.base40 else 254,144),'incomplete replay')
    save(target/'RESULT.json',stats)
    print(stats)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('processbench-dir','output','core-dir','texts-dir'):
        p.add_argument('--'+name,type=Path,required=name in ('processbench-dir','output'))
    p.add_argument('--base40',action='store_true')
    p.add_argument('--require-complete',action='store_true')
    try:run(p.parse_args())
    except (ValueError,KeyError,TypeError,OSError) as e:sys.exit('RECONSTRUCTION FAILED: '+str(e))
