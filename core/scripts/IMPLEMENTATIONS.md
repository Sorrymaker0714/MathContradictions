# Archived implementation excerpts

Non-executable source for inspection only. Snippets preserve historical dependencies and variable names. Execution and hosted services are out of scope. Each digest identifies the file from which the excerpt was taken, before extraction. Line numbers are inclusive.

## Natural sampling · run_scale01.py · 75–78

SHA256 bb1eab85f933286b4779df513a3851efb3ecba149b07d16798508b1f185e4a22

~~~python
def expand(slot,byf,cfg):
    f=byf[slot['case_id']]
    return {**f,'slot_id':slot['sample_id'],'state_id':slot['case_id'],'sample_index':slot['sample_index'],'seed':slot['seed'],
            'sampling_params':{**cfg['sampling'],'seed':slot['seed']},'config_sha256':digest(cfg)}
~~~

## Natural sampling · run_scale01.py · 79–88

SHA256 bb1eab85f933286b4779df513a3851efb3ecba149b07d16798508b1f185e4a22

~~~python
def save_finished(row,req,qcmod):
    sid=row['sample_id'];path=OUT/'samples'/f'{sid}.json'
    immutable(path,row)  # raw result durable BEFORE QC, receipt, checkpoint
    check=qcmod.qc(row,req)
    actual=dict(row['response']['sampling_params_effective']);expected=dict(req['sampling_params'])
    assert set(actual.pop('stop_token_ids'))==set(expected.pop('stop_token_ids')) and actual==expected,'EFFECTIVE_SAMPLING_MISMATCH'
    immutable(OUT/'qc'/f'{sid}.json',check)
    immutable(OUT/'receipts'/f'{sid}.json',dict(sample_id=sid,request_sha256=sha(OUT/'requests'/f'{sid}.json'),response_sha256=sha(path),
        qc_sha256=sha(OUT/'qc'/f'{sid}.json'),config_sha256=req['config_sha256'],finished_utc=row['response']['finished_utc'],status='COMPLETED'))
    return check
~~~

## Boundary sampling · generation_adapter.py · 59–126

SHA256 328c9f185a91bbcce035caafb2f2047c2ea5fa41858ca50aaf7f21a8c032954d

~~~python
def execute(expected):
    assert sha(MANIFEST.read_bytes())==expected
    lock,r,hist=tools()
    m=read(MANIFEST)
    assert m['source_lock_sha256']==sha((HERE/'BATCH_SOURCE_LOCK.json').read_bytes())
    assert m['runner_sha256']==sha(Path(__file__).read_bytes())
    assert m['backend_sha256']==sha((SCALE/'run_scale01.py').read_bytes())
    r['immutable'](HERE/'RUN_CLAIM.json',{'manifest_sha256':expected,'authorization':m['authorization']})
    r['append'](HERE/'RUN_ATTEMPTS.jsonl',dict(started_unix=time.time(),pid=os.getpid(),manifest_sha256=expected))
    cfg=m['generation_config']
    states=m['inputs']
    fidelity={e['state_id']:{**e['prompt_fidelity'],'messages':[dict(role='user',content=e['problem_text'])],
         'assistant_prefill_text':e['assistant_prefix']} for e in states}
    qcmod=runpy.run_path(str(SCALE/'history/remote_adapter.py'))
    for d in ('raw','qc','requests'):
        (HERE/d).mkdir(exist_ok=True)
    expanded=[r['expand']({**s,'case_id':s['state_id']},fidelity,cfg) for s in m['slots']]
    checks={}
    pending=[]
    for req in expanded:
        sid=req['slot_id']
        r['immutable'](HERE/'requests'/f'{sid}.json',req)
        raw=HERE/'raw'/f'{sid}.json'
        if raw.exists():
            row=read(raw)
            assert row['manifest_sha256']==expected and row['request_sha256']==r['digest'](req)
            check=qcmod['qc'](row,req)
            r['immutable'](HERE/'qc'/f'{sid}.json',check)
            checks[sid]=check
        else:
            assert not (HERE/'qc'/f'{sid}.json').exists()
            pending.append(req)
    if not pending:
        print('ALL_RESULTS_ALREADY_COMPLETE',len(checks),flush=True)
        return
    engine=hist.ContinuationBackend(cfg,states,pending)
    attempt=HERE/f'ENGINE_RUNTIME_{len(list(HERE.glob("ENGINE_RUNTIME_*.json"))):02d}.json'
    r['immutable'](attempt,engine.runtime)
    try:
        smoke_ids={s['sample_id'] for s in m['slots'] if s['phase']=='FORMAT_SMOKE'}
        smoke=[q for q in pending if q['slot_id'] in smoke_ids]
        formal=[q for q in pending if q['slot_id'] not in smoke_ids]
        batches=[smoke] if smoke else []
        batches += [formal[i:i+cfg['engineering_batch_size']] for i in range(0,len(formal),cfg['engineering_batch_size'])]
        for batch in batches:
            requests={q['slot_id']:q for q in batch}
            for sid,response in engine.generate_many(batch):
                req=requests.pop(sid)
                row=dict(sample_id=sid,seed=req['seed'],request_sha256=r['digest'](req),config_sha256=req['config_sha256'],manifest_sha256=expected,response=response)
                r['immutable'](HERE/'raw'/f'{sid}.json',row)
                check=qcmod['qc'](row,req)
                assert check['natural_eos'] or check['length_cap'],'UNEXPECTED_FINISH'
                assert not check['length_cap'] or check['generated_tokens']==cfg['sampling']['max_tokens']
                r['immutable'](HERE/'qc'/f'{sid}.json',check)
                checks[sid]=check
                print(f'{len(checks)}/{len(expanded)} {check["finish_reason"]} {check["generated_tokens"]}',flush=True)
            assert not requests,'INCOMPLETE_BATCH'
            reason=r['rate_gate'](checks.values(),cfg)
            if reason:
                r['immutable'](HERE/'GENERATION_STOP.json',dict(reason=reason,completed=len(checks)))
                raise RuntimeError(reason)
            if smoke_ids<=checks.keys() and not (HERE/'FORMAT_SMOKE_PASS.json').exists():
                assert not all(checks[sid]['empty_output'] for sid in smoke_ids)
                r['immutable'](HERE/'FORMAT_SMOKE_PASS.json',dict(samples=sorted(smoke_ids),semantic_labels_inspected=False))
        assert len(checks)==len(expanded)
        r['immutable'](HERE/'GENERATION_COMPLETE.json',dict(samples=len(expanded),formal=m['fixed_sample_count'],technical=m['technical_smoke_count'],manifest_sha256=expected))
    finally:
        engine.close()
~~~

## Original eight arms · worker.py · 4–13

SHA256 4df147f1db912e2fc03a404da5fc022945d568b0bfc31b5d385742ab7f88a9cb

~~~python
def choice(name):
    pool=[]
    for mode in ['cache_off','cache_on']:
        p=O/'PILOT'/'TUNING'/name/mode/'RESULT.json'
        if not p.exists():
            require(mode=='cache_on' and (p.parent/'UNSUPPORTED.json').exists(),'incomplete benchmark');continue
        d=r.read(p);require(d['protocol']==sha(protocol()),'benchmark protocol drift')
        pool.extend(v for v in d['bench'] if not v['preemptions'])
    require(pool,'no stable concurrency')
    return max(pool,key=lambda x:x['tokens_s'])
~~~

## Original eight arms · worker.py · 14–19

SHA256 4df147f1db912e2fc03a404da5fc022945d568b0bfc31b5d385742ab7f88a9cb

~~~python
def selected(m,rel):
    qs=[q for q in r.tasks('FORMAL',m['model']) if q['rep']=='0']
    fixed=[('00500','S'),('00266','F_H'),('00077','D_H'),('00186','Ctrl-Clean')]
    items=[next(q for q in qs if (q['root_id'][-5:],q['arm_id'])==key) for key in fixed]
    extra=[q for q in qs if q not in items];random.Random(20261123).shuffle(extra)
    return [newtask(q,rel,'PILOT_4096') for q in items+extra[:8]]
~~~

## Original eight arms · worker.py · 22–28

SHA256 4df147f1db912e2fc03a404da5fc022945d568b0bfc31b5d385742ab7f88a9cb

~~~python
def verify(path,q,m,z,rel):
    req=r.normalize(q,m,CFG,z);n=r.receipt(path,q,req,rel,z)
    rec=r.read(path);body=rec['response'];ids=body['completion_token_ids']
    require(rec['record_sha256']==sha({k:v for k,v in rec.items() if k!='record_sha256'}),'whole receipt integrity')
    require(body['finish_reason']!='stop' or (ids and ids[-1] in m['stop_ids']) or body['stop_reason'] in m['stop_ids'],'missing native stop evidence')
    require(not rec['empty_eos'] or body['finish_reason']=='stop','empty eos')
    return n
~~~

## Matched extension · generate.py · 8–88

SHA256 9483e205aa560c3bd124598f571a57f3727ed8e93e512cd049d1d7a7c34d32e4

~~~python
def panel_run(panel,name):
    assert panel in ('MAIN143','FH_PENDING','REPAIR_PASS') and name in ('Qwen3-4B','Qwen3-8B','Qwen3-14B','gemma-3-4b-it')
    O=HERE/panel; phase='FORMAL'; m=model(name); auth=r.read(O/'AUTHORIZATION.json')
    require(auth['panel']==panel and auth['protocol']==sha(protocol()),'protocol identity')
    for fn,hs in auth['frozen_files'].items():require(r.filehash(O/fn)==hs,'Changed '+fn)
    rel=r.filehash(O/'AUTHORIZATION.json');roots=r.read(O/'roots.json');all_z=list(map(json.loads,gzip.open(O/'eligible_inputs.jsonl.gz','rb')));by={};inputs={};cs={};qs=[]
    orig={k:x['prefix'] for k,x in roots.items()}
    for x in all_z:
        if x['model']!=m['model']:continue
        k=x['root'];key=(k,x['arm']);sid=x['canonical_sha'];root=roots[k];body=None;pos=0
        while True:
            i=x['text'].find(root['prefix'],pos)
            if i<0:break
            candidate=x['text'][i:];pos=i+1
            if sha(dict(user=root['problem'],assistant_prefill=candidate))==sid:
                body=candidate;break
        require(body is not None and body.startswith(root['prefix']+root['SEP']),'canonical prefill')
        z=dict(x,sample_id=sid,arm_id=x['arm'],root_id=k,problem_group_id=x['group'],witness_sha256=root['FH_sha256'],canonical_sha256=sid,tokens=x['prompt_tokens'])
        require(z['revision']==m['revision'] and sha(z['prompt_token_ids'])==z['ids_sha256'] and r.digest(z['text'].encode())==z['rendered_sha256'],'render payload')
        require(sid not in inputs and key not in by,'duplicate input');by[key]=sid;inputs[sid]=z
        cs[sid]=dict(user=root['problem'],assistant_prefill=body,root_id=k,arm_id=x['arm'],prefix_hash=r.digest(root['prefix'].encode()),cut=root['cut'],sample_id=sid,canonical_sha256=sid,input_panel=panel)
    with (O/'reserved_slots.csv').open(encoding='utf-8-sig',newline='') as f:
        for x in csv.DictReader(f):
            if x['model']!=m['model']:continue
            k=x['root'];sid=by[k,x['arm']];z=inputs[sid]
            q=dict(x,task_id=x['sample_id'],trajectory_sample_id=x['sample_id'],sample_id=sid,arm_id=x['arm'],root_id=k,problem_group_id=x['group'],witness_sha256=z['witness_sha256'],canonical_sha256=x['canonical_sha'],phase='FORMAL',panel=panel,stage='PRE_ANSWER',protocol_sha256=auth['protocol'])
            r.normalize(q,m,CFG,z);qs.append(q)
    require(len(qs)==16*len(roots) and len(inputs)==2*len(roots) and len({q['seed'] for q in qs})==len(qs),'slot count')
    tuning=choice(name);lim=tuning['concurrency'];cache=tuning['cache']
    folder=O/'FORMAL'/name;folder.mkdir(parents=True,exist_ok=True)


    lengths=[];finish=Counter();empty=0;pending=[]
    expected=set(q['task_id'] for q in qs)
    require(len(expected)==len(qs),'duplicate expected')
    existing_paths=list((folder/'raw').glob('*/*.json'))
    files={p.stem:p for p in existing_paths}
    require(len(files)==len(existing_paths) and set(files)<=expected and all(p.parent.name==p.stem[:2] for p in existing_paths),'duplicate, misplaced or unexpected completion')
    for index,q in enumerate(qs):
        if q['task_id'] not in files:pending.append(q);continue
        if index%128==0:print('Checking saved receipt',index,'of',len(qs),flush=True)
        path=path_for(folder,q);lengths.append(verify(path,q,m,inputs[q['sample_id']],rel))
        old=r.read(path);finish[old['response']['finish_reason']]+=1;empty+=old['empty_eos']
    if (folder/'COMPLETE.json').exists():
        require(not pending and r.read(folder/'COMPLETE.json')['completed']==len(qs),'bad completion marker');return
    h,info=load_engine(name,cache,lim);metric=Metrics(h);offsets={}
    try:
        for sid in {q['sample_id'] for q in qs}:
            z=inputs[sid];c=cs[sid];offsets[sid]=rendering(h,m,z,c)
            require(r.digest(orig[c['root_id']].encode())==c['prefix_hash'],'original prefix hash')
            if not c['arm_id'].startswith('Ctrl-'):require(c['assistant_prefill'].startswith(orig[c['root_id']]),'original prefix altered')
        start=time.monotonic();active={};pos=0;prev_progress=0;already=len(lengths);out_tokens=0
        while active or pos<len(pending):
            if (O/'STOP_REQUEST.json').exists():raise RuntimeError('stop requested')
            while pos<len(pending) and len(active)<lim:
                q=pending[pos];pos+=1;z=inputs[q['sample_id']];req=r.normalize(q,m,CFG,z)
                obs=submit(h,q['task_id'],z,req['sampling_params'])
                active[q['task_id']]=(q,z,obs)
            for o in h.engine.step():
                if not o.finished:continue
                q,z,obs=active.pop(o.request_id)
                require(len(o.outputs)==1 and list(o.prompt_token_ids)==z['prompt_token_ids'],'engine prompt/slot mismatch')
                c=cs[q['sample_id']];x=o.outputs[0];ids=list(x.token_ids);s=x.text;end=x.finish_reason
                require(end in ('stop','length') and len(ids)<=4096 and (end!='length' or len(ids)==4096),'invalid terminal response')
                require(end!='stop' or (ids and ids[-1] in m['stop_ids']) or x.stop_reason in m['stop_ids'],'unknown stop')
                is_empty=end=='stop' and (not s.strip() or (all(i in m['stop_ids'] for i in ids) and len(ids)<=1))
                body=dict(prompt_token_ids=list(o.prompt_token_ids),completion_token_ids=ids,completion_text=s,finish_reason=end,stop_reason=x.stop_reason,sampling_params_effective=obs,finished_utc=now())
                raw=dict(task=q,release=rel,input_text=z['text'],response=body,response_sha256=sha(body),canonical_input=c,input_sha256=z['rendered_sha256'],vllm_version=version('vllm'),engine_options=info['engine'],empty_eos=is_empty,empty_text=not s.strip(),length_truncated=end=='length',output_tokens=len(ids),boundaries=dict(assistant_start_char=offsets[q['sample_id']],original_cut=c['cut'],original_prefix_chars=len(orig[q['root_id']]),intervention_start_char=None if c['arm_id'].startswith('Ctrl-') else offsets[q['sample_id']]+len(orig[q['root_id']]),continuation_start_char=len(z['text']),continuation_start_token=z['tokens'],reference_control=c['arm_id'].startswith('Ctrl-')))
                raw['record_sha256']=sha(raw);p=path_for(folder,q)
                r.durable(p,raw);verify(p,q,m,z,rel)
                lengths.append(len(ids));out_tokens+=len(ids);finish[end]+=1;empty+=is_empty
            t=time.monotonic()
            if t-prev_progress>12 or (len(lengths)>already and not (folder/'FIRST_RECEIPT.json').exists()):
                require(shutil.disk_usage(O).free>6*1024**3,'disk reserve below 6 GiB')
                d=dict(model=name,phase=phase,completed=len(lengths),of=len(qs),inflight=len(active),concurrency=lim,decode_tokens_s=metric.gen/max(0.001,t-start),persisted_tokens_s=out_tokens/max(.001,t-start),preemptions=metric.preempt,kv_peak=metric.peak,updated=now())
                status(folder/'PROGRESS.json',d);prev_progress=t
                if len(lengths)>already and not (folder/'FIRST_RECEIPT.json').exists():r.durable(folder/'FIRST_RECEIPT.json',dict(task_id=q['task_id'],full_record_sha256=raw['record_sha256']))
                if metric.preempt>max(32,(len(lengths)-already)//3):raise RuntimeError('sustained preemption')
        require(len(lengths)==len(qs) and set(p.stem for p in (folder/'raw').glob('*/*.json'))==expected,'coverage')
        r.durable(folder/'COMPLETE.json',dict(protocol=rel,model=name,phase=phase,completed=len(lengths),lengths_mean=statistics.mean(lengths),lengths_median=statistics.median(lengths),maximum=max(lengths),output_tokens=sum(lengths),finish=dict(finish),empty_eos=empty,load=info,choice=tuning,preemptions=metric.preempt,kv_peak=metric.peak,elapsed_s=time.monotonic()-start,completed_utc=now()))
    finally:h.engine.engine_core.shutdown()
~~~

## Adoption · adoption.py · 37–100

SHA256 04bb3273391e0f84853a78ab9dfedb438b53824e1ccd6cd6df20a6d5267aab51

~~~python
def detect(s,rid,question):
    hits=[];flags=set();bs=boxes(s);markers=list(label.finditer(s))
    def add(a,b,method,end):
        while a<b and s[a].isspace():a+=1
        while b>a and s[b-1].isspace():b-=1
        if a==b or re.search(r'\\(?:phantom|square|ldots|dots)|^\s*[_?]+\s*$|\.\.\.',s[a:b]):
            flags.add('PLACEHOLDER_SKIPPED');return
        hits.append(Hit(a,b,s[a:b],method,end))
    for b in bs:
        a=s.index('{',b['start'],b['end'])+1;add(a,b['end']-1,'BOX',b['end'])
    if len(bs)!=len(re.findall(r'\\boxed\s*\{',s)):flags.add('INCOMPLETE_BOX')
    def scan_after(i,method):
        # Read an entire delimited object or the entire line, never its first numeral alone.
        m=re.match(r'[\s:*✅✔]*',s[i:]);i+=m.end()
        if i>=len(s):return
        start=i
        for op,cl in delims:
            if s.startswith(op,i):
                start=i+len(op);end=s.find(cl,start)
                if end<0:return
                field=s[start:end].strip()
                if field.startswith(r'\boxed'):return
                add(start,end,method,end+len(cl));return
        if s.startswith(r'\boxed',i):return
        end=s.find('\n',i);end=len(s) if end<0 else end
        field=s[i:end].rstrip()
        if not field.endswith('...'):field=field.rstrip(' \t\r.')
        if field.endswith('**') and terminal_bold(s[s.rfind('\n',0,i)+1:end]):field=field[:-2].rstrip()
        if len(field)<=170 and field and re.match(r'[({\[\\+\-\d.a-zA-Z]',field):
            add(i,i+len(field),method,end)
    for m in markers:
        if re.match(r'[\s:*]*(?:the )?final answer',s[m.end():],re.I):continue
        lead=s[s.rfind('\n',0,m.start())+1:m.start()]
        if hyp.search(lead):flags.add('CONDITIONAL_OR_QUOTED_MARKER')
        scan_after(m.end(),'ANSWER_LABEL')
    p=prose_claim(s,rid,markers,None)
    if p:add(p['start'],p['end'],'TARGET_PROSE',len(s))
    role=roles.get(rid[-5:]);unit=role_units.get(rid[-5:],'')
    if role:
        rx=r'(?:^|\n|(?<=[.!?])\s+)[\s#*]*(?:(?:therefore|so|thus|hence)[, ]+)?(?:'+role+r')\s*:?\s*[*$]*(?P<n>'+num+r')[*$]*\s*(?:'+unit+r')[.*!\s]*\Z'
        if m:=re.search(rx,s,re.I):add(*m.span('n'),'TARGET_PROSE',len(s))
        if rid[-5:]=='00866':
            for m in re.finditer(r'(?:therefore|thus|so),?\s+the probability\s+\\\(\s*P\s*\(\s*10\s*\)\s*\\\)\s+is\s+',s,re.I):
                scan_after(m.end(),'NAMED_TARGET')
    # Target bound by the question. Equations for other variables are never implicitly eligible.
    q=question.split('[asy]')[0]
    varmatch=re.search(r'(?:what is (?:the (?:value|simplified value) of )?|find the value of )\s*\$([a-zA-Z])\$[?.]',q,re.I)
    var=varmatch[1] if varmatch else None
    if rid[-5:]=='00373':var='x'
    if var:
        pat=r'(?:^|\n|[.;]\s+)\s*(?:(?:thus|so|hence|therefore)[, ]+)?(?:\\\(|\\\[|\${1,2})?\s*'+re.escape(var)+r'\s*=\s*'
        for m in re.finditer(pat,s,re.I):
            end=s.find('\n',m.end());end=len(s) if end<0 else end
            v=s[m.end():end].strip()
            v=re.sub(r'[\s.$]*(?:\\\]|\\\))?[\s.$]*$','',v).strip()
            if v and len(v)<95 and '=' not in v and r'\boxed' not in v:
                a=s.index(v,m.end(),end);add(a,a+len(v),'TARGET_ASSIGNMENT',end)
    # Last-resort direct conclusion is only admissible with explicit submission, no final-number fallback.
    if rev.search(s):flags.add('REVISION_CUE')
    if re.search(r'not\s+(?:the\s+)?(?:correct|possible)|(?:answer|result)\s+(?:is|was)\s+(?:incorrect|wrong)|retract',s,re.I):flags.add('RETRACTION_CUE')
    if '~~~' in s or chr(96)*3 in s:flags.add('CODE_OR_QUOTATION')
    if re.search(r'(?:^|\n)\s*>',s):flags.add('CODE_OR_QUOTATION')
    if re.search(r'[\d})\]]\s*[!*]+\s*[.$]*\Z',s) and not terminal_bold(s):flags.add('POSSIBLE_MATH_SUFFIX')
    return sorted(set(hits),key=lambda h:(h.start,h.end,h.method)),flags,markers
~~~

## Adoption · adoption.py · 101–124

SHA256 04bb3273391e0f84853a78ab9dfedb438b53824e1ccd6cd6df20a6d5267aab51

~~~python
def select(s,rid,question,termination):
    hits,flags,markers=detect(s,rid,question)
    if not s.strip():return None,'EMPTY',flags,hits
    def marked(h):
        if h.method in ('TARGET_PROSE','TARGET_ASSIGNMENT','NAMED_TARGET'):return True
        pos=h.start if h.method!='BOX' else s.rfind(r'\boxed',0,h.start)
        for m in reversed(markers):
            if m.end()>pos:continue
            return bool(openwrap.fullmatch(s[m.end():pos]))
        return False
    endhits=[h for h in hits if shell(s[h.claim_end:]) and marked(h)]
    if len({lexical(x.text) for x in hits if x.method in ('BOX','ANSWER_LABEL','NAMED_TARGET')})>1:flags.add('MULTIPLE_SURFACES')
    if not endhits:return (hits[-1] if hits else None),'ADOPTION_REVIEW',flags,hits
    # Duplicated evidence sources at the same ending are harmless only for the same object.
    h=next((x for x in reversed(endhits) if x.method=='TARGET_PROSE'),endhits[-1])
    serious=[x for x in hits if x.method in ('BOX','ANSWER_LABEL','NAMED_TARGET') and x.end<=h.end and lexical(x.text)!=lexical(h.text)]
    serious=[x for x in serious if x.method!='ANSWER_LABEL' or not label.search(x.text)]
    if serious:flags.add('DIFFERENT_CLAIMS')
    if any(f in flags for f in ('INCOMPLETE_BOX','CODE_OR_QUOTATION','CONDITIONAL_OR_QUOTED_MARKER','RETRACTION_CUE','POSSIBLE_MATH_SUFFIX')) or serious:
        return h,'ADOPTION_REVIEW',flags,hits
    if termination=='LENGTH_CAP':
        flags.add('CAPPED_AFTER_CLAIM')
        if 'REVISION_CUE' in flags:return h,'ADOPTION_REVIEW',flags,hits
    return h,'ADOPTED',flags,hits
~~~

## Equivalence · values.py · 110–134

SHA256 aace600f3147704b3c1549661c22fbb99ee07dce97dae618425af4f6b04e4bf6

~~~python
def exact(s,g):
    s=clean(s);t=mode(g);sy=symbols(g)
    need(0<len(s)<190)
    def elem(x):return expr(x.strip(),sy)
    if t=='INTERVAL':
        need(s[0] in '[(' and s[-1] in '])')
        a,b=parts(s[1:-1]);endpoint=lambda x: -sp.oo if x==r'-\infty' else sp.oo if x in (r'\infty',r'+\infty') else elem(x)
        lo,hi=endpoint(a),endpoint(b);need(lo<hi and (lo!=-sp.oo or s[0]=='(') and (hi!=sp.oo or s[-1]==')'))
        return ('INTERVAL',s[0],lo,hi,s[-1])
    if t=='ORDERED':
        if s.startswith('(') and s.endswith(')'):s=s[1:-1]
        xs=parts(s);need(len(xs)>1);return ('ORDERED',tuple(map(elem,xs)))
    if t=='SET':
        if s.startswith(r'\{') and s.endswith(r'\}'):s=s[2:-2]
        elif s.startswith('{') and s.endswith('}') and ',' in s:s=s[1:-1]
        s=s.replace(r'\text{ and }',',')
        nested='pair' in g['answer_type'] or 'triple' in g['answer_type']
        def component(x):
            if nested:
                need(x.startswith('(') and x.endswith(')'));xx=parts(x[1:-1]);need(len(xx)==(3 if 'triple' in g['answer_type'] else 2));return tuple(map(elem,xx))
            return elem(x)
        return ('SET',frozenset(component(x) for x in parts(s)))
    need(t=='EXPR')
    if re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',s):s=s.replace(',','')
    return elem(s)
~~~

## Equivalence · values.py · 152–180

SHA256 aace600f3147704b3c1549661c22fbb99ee07dce97dae618425af4f6b04e4bf6

~~~python
def valcheck(v,g):
    try:
        a=exact(expression_unit(v,g),g)
    except (Unsupported,ValueError,TypeError,IndexError,ZeroDivisionError,sp.PolynomialError,RecursionError):return 'UNPARSED',False
    if g['gold_status']!='VERIFIED_OFFICIAL':return 'GOLD_UNRESOLVED',True
    try:
        b=exact(expression_unit(str(g['answer']),g),g)
        flags=fmt_flags(g)
        if flags['proof']:return 'PROOF_REVIEW',True
        if flags['mixed_number']:return 'FORMAT_REVIEW',True
        if flags['integer_form'] and not re.fullmatch(r'[+-]?\d+',clean(v)):return 'FORMAT_REVIEW',True
        if flags['simplest_fraction'] or flags['fraction_required']:
            form=fraction_form(v)
            if not form or flags['simplest_fraction'] and (form[1]<=0 or math.gcd(*form)!=1):return 'FORMAT_REVIEW',True
        if flags['decimal_tenth'] and not re.fullmatch(r'[+-]?\d+\.\d',clean(v)):return 'ROUNDING_REVIEW',True
        if type(a) is tuple or type(b) is tuple:
            if type(a)!=type(b) or a[0]!=b[0]:return 'TYPE_REVIEW',True
            if a==b:return 'EQUAL',True
            # Unequal representations of algebraic components may still be equivalent.
            def rational_components(x):
                if isinstance(x,(tuple,frozenset)):return all(rational_components(y) for y in x)
                return isinstance(x,str) or x in (sp.oo,-sp.oo) or x.is_Rational
            return ('UNEQUAL' if rational_components(a) and rational_components(b) else 'EQUIVALENCE_REVIEW'),True
        diff=sp.expand(a-b)
        if diff==0:return 'EQUAL',True
        if diff.free_symbols:return ('UNEQUAL' if diff.is_polynomial() and not sp.Poly(diff,*sorted(diff.free_symbols,key=str)).is_zero else 'EQUIVALENCE_REVIEW'),True
        if diff.is_zero is False:return 'UNEQUAL',True
        return 'EQUIVALENCE_REVIEW',True
    except (Unsupported,ValueError,TypeError,IndexError,ZeroDivisionError,sp.PolynomialError,RecursionError):return 'GOLD_OR_FORMAT_REVIEW',True
~~~

## Weak requests · generate.py · 8–88

SHA256 9483e205aa560c3bd124598f571a57f3727ed8e93e512cd049d1d7a7c34d32e4

~~~python
def panel_run(panel,name):
    assert panel in ('MAIN143','FH_PENDING','REPAIR_PASS') and name in ('Qwen3-4B','Qwen3-8B','Qwen3-14B','gemma-3-4b-it')
    O=HERE/panel; phase='FORMAL'; m=model(name); auth=r.read(O/'AUTHORIZATION.json')
    require(auth['panel']==panel and auth['protocol']==sha(protocol()),'protocol identity')
    for fn,hs in auth['frozen_files'].items():require(r.filehash(O/fn)==hs,'Changed '+fn)
    rel=r.filehash(O/'AUTHORIZATION.json');roots=r.read(O/'roots.json');all_z=list(map(json.loads,gzip.open(O/'eligible_inputs.jsonl.gz','rb')));by={};inputs={};cs={};qs=[]
    orig={k:x['prefix'] for k,x in roots.items()}
    for x in all_z:
        if x['model']!=m['model']:continue
        k=x['root'];key=(k,x['arm']);sid=x['canonical_sha'];root=roots[k];body=None;pos=0
        while True:
            i=x['text'].find(root['prefix'],pos)
            if i<0:break
            candidate=x['text'][i:];pos=i+1
            if sha(dict(user=root['problem'],assistant_prefill=candidate))==sid:
                body=candidate;break
        require(body is not None and body.startswith(root['prefix']+root['SEP']),'canonical prefill')
        z=dict(x,sample_id=sid,arm_id=x['arm'],root_id=k,problem_group_id=x['group'],witness_sha256=root['FH_sha256'],canonical_sha256=sid,tokens=x['prompt_tokens'])
        require(z['revision']==m['revision'] and sha(z['prompt_token_ids'])==z['ids_sha256'] and r.digest(z['text'].encode())==z['rendered_sha256'],'render payload')
        require(sid not in inputs and key not in by,'duplicate input');by[key]=sid;inputs[sid]=z
        cs[sid]=dict(user=root['problem'],assistant_prefill=body,root_id=k,arm_id=x['arm'],prefix_hash=r.digest(root['prefix'].encode()),cut=root['cut'],sample_id=sid,canonical_sha256=sid,input_panel=panel)
    with (O/'reserved_slots.csv').open(encoding='utf-8-sig',newline='') as f:
        for x in csv.DictReader(f):
            if x['model']!=m['model']:continue
            k=x['root'];sid=by[k,x['arm']];z=inputs[sid]
            q=dict(x,task_id=x['sample_id'],trajectory_sample_id=x['sample_id'],sample_id=sid,arm_id=x['arm'],root_id=k,problem_group_id=x['group'],witness_sha256=z['witness_sha256'],canonical_sha256=x['canonical_sha'],phase='FORMAL',panel=panel,stage='PRE_ANSWER',protocol_sha256=auth['protocol'])
            r.normalize(q,m,CFG,z);qs.append(q)
    require(len(qs)==16*len(roots) and len(inputs)==2*len(roots) and len({q['seed'] for q in qs})==len(qs),'slot count')
    tuning=choice(name);lim=tuning['concurrency'];cache=tuning['cache']
    folder=O/'FORMAL'/name;folder.mkdir(parents=True,exist_ok=True)


    lengths=[];finish=Counter();empty=0;pending=[]
    expected=set(q['task_id'] for q in qs)
    require(len(expected)==len(qs),'duplicate expected')
    existing_paths=list((folder/'raw').glob('*/*.json'))
    files={p.stem:p for p in existing_paths}
    require(len(files)==len(existing_paths) and set(files)<=expected and all(p.parent.name==p.stem[:2] for p in existing_paths),'duplicate, misplaced or unexpected completion')
    for index,q in enumerate(qs):
        if q['task_id'] not in files:pending.append(q);continue
        if index%128==0:print('Checking saved receipt',index,'of',len(qs),flush=True)
        path=path_for(folder,q);lengths.append(verify(path,q,m,inputs[q['sample_id']],rel))
        old=r.read(path);finish[old['response']['finish_reason']]+=1;empty+=old['empty_eos']
    if (folder/'COMPLETE.json').exists():
        require(not pending and r.read(folder/'COMPLETE.json')['completed']==len(qs),'bad completion marker');return
    h,info=load_engine(name,cache,lim);metric=Metrics(h);offsets={}
    try:
        for sid in {q['sample_id'] for q in qs}:
            z=inputs[sid];c=cs[sid];offsets[sid]=rendering(h,m,z,c)
            require(r.digest(orig[c['root_id']].encode())==c['prefix_hash'],'original prefix hash')
            if not c['arm_id'].startswith('Ctrl-'):require(c['assistant_prefill'].startswith(orig[c['root_id']]),'original prefix altered')
        start=time.monotonic();active={};pos=0;prev_progress=0;already=len(lengths);out_tokens=0
        while active or pos<len(pending):
            if (O/'STOP_REQUEST.json').exists():raise RuntimeError('stop requested')
            while pos<len(pending) and len(active)<lim:
                q=pending[pos];pos+=1;z=inputs[q['sample_id']];req=r.normalize(q,m,CFG,z)
                obs=submit(h,q['task_id'],z,req['sampling_params'])
                active[q['task_id']]=(q,z,obs)
            for o in h.engine.step():
                if not o.finished:continue
                q,z,obs=active.pop(o.request_id)
                require(len(o.outputs)==1 and list(o.prompt_token_ids)==z['prompt_token_ids'],'engine prompt/slot mismatch')
                c=cs[q['sample_id']];x=o.outputs[0];ids=list(x.token_ids);s=x.text;end=x.finish_reason
                require(end in ('stop','length') and len(ids)<=4096 and (end!='length' or len(ids)==4096),'invalid terminal response')
                require(end!='stop' or (ids and ids[-1] in m['stop_ids']) or x.stop_reason in m['stop_ids'],'unknown stop')
                is_empty=end=='stop' and (not s.strip() or (all(i in m['stop_ids'] for i in ids) and len(ids)<=1))
                body=dict(prompt_token_ids=list(o.prompt_token_ids),completion_token_ids=ids,completion_text=s,finish_reason=end,stop_reason=x.stop_reason,sampling_params_effective=obs,finished_utc=now())
                raw=dict(task=q,release=rel,input_text=z['text'],response=body,response_sha256=sha(body),canonical_input=c,input_sha256=z['rendered_sha256'],vllm_version=version('vllm'),engine_options=info['engine'],empty_eos=is_empty,empty_text=not s.strip(),length_truncated=end=='length',output_tokens=len(ids),boundaries=dict(assistant_start_char=offsets[q['sample_id']],original_cut=c['cut'],original_prefix_chars=len(orig[q['root_id']]),intervention_start_char=None if c['arm_id'].startswith('Ctrl-') else offsets[q['sample_id']]+len(orig[q['root_id']]),continuation_start_char=len(z['text']),continuation_start_token=z['tokens'],reference_control=c['arm_id'].startswith('Ctrl-')))
                raw['record_sha256']=sha(raw);p=path_for(folder,q)
                r.durable(p,raw);verify(p,q,m,z,rel)
                lengths.append(len(ids));out_tokens+=len(ids);finish[end]+=1;empty+=is_empty
            t=time.monotonic()
            if t-prev_progress>12 or (len(lengths)>already and not (folder/'FIRST_RECEIPT.json').exists()):
                require(shutil.disk_usage(O).free>6*1024**3,'disk reserve below 6 GiB')
                d=dict(model=name,phase=phase,completed=len(lengths),of=len(qs),inflight=len(active),concurrency=lim,decode_tokens_s=metric.gen/max(0.001,t-start),persisted_tokens_s=out_tokens/max(.001,t-start),preemptions=metric.preempt,kv_peak=metric.peak,updated=now())
                status(folder/'PROGRESS.json',d);prev_progress=t
                if len(lengths)>already and not (folder/'FIRST_RECEIPT.json').exists():r.durable(folder/'FIRST_RECEIPT.json',dict(task_id=q['task_id'],full_record_sha256=raw['record_sha256']))
                if metric.preempt>max(32,(len(lengths)-already)//3):raise RuntimeError('sustained preemption')
        require(len(lengths)==len(qs) and set(p.stem for p in (folder/'raw').glob('*/*.json'))==expected,'coverage')
        r.durable(folder/'COMPLETE.json',dict(protocol=rel,model=name,phase=phase,completed=len(lengths),lengths_mean=statistics.mean(lengths),lengths_median=statistics.median(lengths),maximum=max(lengths),output_tokens=sum(lengths),finish=dict(finish),empty_eos=empty,load=info,choice=tuning,preemptions=metric.preempt,kv_peak=metric.peak,elapsed_s=time.monotonic()-start,completed_utc=now()))
    finally:h.engine.engine_core.shutdown()
~~~

## Checkpoint fork · run_after_release.py · 5–98

SHA256 4a16992afc81a89d10e77d12c37e5152e05be7bd96f82a267a2b3348524ad7b0

~~~python
def run(authorization_file, historical_runtime, output_dir):
    auth_path = Path(authorization_file).resolve()
    folder = Path(output_dir).resolve()
    if HERE in folder.parents or folder == HERE:
        raise ValueError("Use a separate production output directory")
    auth = json.loads(auth_path.read_bytes())
    manifest = HERE / "SHA256SUMS.txt"
    filehash = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    rel = filehash(manifest)
    if auth.get("researcher_approved") is not True or auth.get("study") != "C1_TO_C2_NATURAL_RECOVERY_FORK_V1" or auth.get("package_sha256") != rel:
        raise ValueError("Missing separate researcher release for this package")
    for line in manifest.read_text(encoding="utf8").splitlines():
        digest, name = line.split("  ", 1)
        if filehash(HERE / name) != digest:
            raise ValueError("Changed package member " + name)
    runtime = Path(historical_runtime).resolve()
    spec = json.loads((HERE / "runtime_spec.json").read_bytes())
    for name, digest in spec["native_worker_source_sha256"].items():
        if filehash(runtime / name) != digest:
            raise ValueError("Historical worker differs: " + name)
    sys.path.insert(0, str(runtime))
    from worker import model, CFG, r, sha, protocol, require, choice, rendering, load_engine, Metrics, path_for, verify, submit, now, status, version, Counter, statistics, time, shutil
    name = "Qwen3-4B"
    m = model(name)
    require(sha(protocol()) == spec["protocol_sha256"] and m == spec["model"], "runtime configuration")
    records = lambda filename: [json.loads(line) for line in (HERE / filename).read_bytes().splitlines()]
    cp = {z["checkpoint_id"]: z for z in records("checkpoints.jsonl")}
    inputs = {z["sample_id"]: z for z in records("rendered_inputs.jsonl")}
    app = " " + (HERE / "G_strong.txt").read_bytes().decode()
    cs, orig = {}, {}
    for sid,z in inputs.items():
        c = cp[z["checkpoint_id"]]
        base = c["prefix"] + c["natural_text_through_H"]
        orig[z["checkpoint_id"]] = base
        prefill = base + (app if z["arm_id"] == "N-H+G" else "")
        cs[sid] = dict(user=c["problem"], assistant_prefill=prefill, prefix_hash=r.digest(base.encode()), cut=len(base), checkpoint_id=c["checkpoint_id"], t_H=c["t_H"], root_id=c["root_id"], arm_id=z["arm_id"])
    with (HERE / "reserved_slots.csv").open(encoding="utf-8-sig",newline="") as fd:
        qs = list(csv.DictReader(fd))
    require(len(qs)==896 and len(inputs)==112 and len(cp)==56 and all(q["static_status"]=="STATIC_PASS" for q in qs),"panel")
    for q in qs:
        r.normalize(q,m,CFG,inputs[q["sample_id"]])
    tuning=choice(name);lim=tuning["concurrency"];cache=tuning["cache"]
    folder.mkdir(parents=True, exist_ok=True)

    phase='FORMAL_FORK'
    lengths=[];finish=Counter();empty=0;pending=[]
    expected=set(q['task_id'] for q in qs)
    require(len(expected)==len(qs),'duplicate expected')
    existing_paths=list((folder/'raw').glob('*/*.json'))
    files={p.stem:p for p in existing_paths}
    require(len(files)==len(existing_paths) and set(files)<=expected and all(p.parent.name==p.stem[:2] for p in existing_paths),'duplicate, misplaced or unexpected completion')
    for index,q in enumerate(qs):
        if q['task_id'] not in files:pending.append(q);continue
        if index%128==0:print('Checking saved receipt',index,'of',len(qs),flush=True)
        path=path_for(folder,q);lengths.append(verify(path,q,m,inputs[q['sample_id']],rel))
        old=r.read(path);finish[old['response']['finish_reason']]+=1;empty+=old['empty_eos']
    if (folder/'COMPLETE.json').exists():
        require(not pending and r.read(folder/'COMPLETE.json')['completed']==len(qs),'bad completion marker');return
    h,info=load_engine(name,cache,lim);metric=Metrics(h);offsets={}
    try:
        for sid in {q['sample_id'] for q in qs}:
            z=inputs[sid];c=cs[sid];offsets[sid]=rendering(h,m,z,c)
            require(r.digest(orig[c['checkpoint_id']].encode())==c['prefix_hash'],'original prefix hash')
            if not c['arm_id'].startswith('Ctrl-'):require(c['assistant_prefill'].startswith(orig[c['checkpoint_id']]),'original prefix altered')
        start=time.monotonic();active={};pos=0;prev_progress=0;already=len(lengths);out_tokens=0
        while active or pos<len(pending):
            if (folder/'STOP_REQUEST.json').exists():raise RuntimeError('stop requested')
            while pos<len(pending) and len(active)<lim:
                q=pending[pos];pos+=1;z=inputs[q['sample_id']];req=r.normalize(q,m,CFG,z)
                obs=submit(h,q['task_id'],z,req['sampling_params'])
                active[q['task_id']]=(q,z,obs)
            for o in h.engine.step():
                if not o.finished:continue
                q,z,obs=active.pop(o.request_id)
                require(len(o.outputs)==1 and list(o.prompt_token_ids)==z['prompt_token_ids'],'engine prompt/slot mismatch')
                c=cs[q['sample_id']];x=o.outputs[0];ids=list(x.token_ids);s=x.text;end=x.finish_reason
                require(end in ('stop','length') and len(ids)<=4096 and (end!='length' or len(ids)==4096),'invalid terminal response')
                require(end!='stop' or (ids and ids[-1] in m['stop_ids']) or x.stop_reason in m['stop_ids'],'unknown stop')
                is_empty=end=='stop' and (not s.strip() or (all(i in m['stop_ids'] for i in ids) and len(ids)<=1))
                body=dict(prompt_token_ids=list(o.prompt_token_ids),completion_token_ids=ids,completion_text=s,finish_reason=end,stop_reason=x.stop_reason,sampling_params_effective=obs,finished_utc=now())
                raw=dict(task=q,release=rel,input_text=z['text'],response=body,response_sha256=sha(body),canonical_input=c,input_sha256=z['rendered_sha256'],vllm_version=version('vllm'),engine_options=info['engine'],empty_eos=is_empty,empty_text=not s.strip(),length_truncated=end=='length',output_tokens=len(ids),boundaries=dict(assistant_start_char=offsets[q['sample_id']],original_cut=c['cut'],original_prefix_chars=len(orig[q['checkpoint_id']]),intervention_start_char=None if c['arm_id']=='N-H' else offsets[q['sample_id']]+len(orig[q['checkpoint_id']]),continuation_start_char=len(z['text']),continuation_start_token=z['tokens'],reference_control=c['arm_id'].startswith('Ctrl-')))
                raw['record_sha256']=sha(raw);p=path_for(folder,q)
                r.durable(p,raw);verify(p,q,m,z,rel)
                lengths.append(len(ids));out_tokens+=len(ids);finish[end]+=1;empty+=is_empty
            t=time.monotonic()
            if t-prev_progress>12 or (len(lengths)>already and not (folder/'FIRST_RECEIPT.json').exists()):
                require(shutil.disk_usage(O).free>6*1024**3,'disk reserve below 6 GiB')
                d=dict(model=name,phase=phase,completed=len(lengths),of=len(qs),inflight=len(active),concurrency=lim,decode_tokens_s=metric.gen/max(0.001,t-start),persisted_tokens_s=out_tokens/max(.001,t-start),preemptions=metric.preempt,kv_peak=metric.peak,updated=now())
                status(folder/'PROGRESS.json',d);prev_progress=t
                if len(lengths)>already and not (folder/'FIRST_RECEIPT.json').exists():r.durable(folder/'FIRST_RECEIPT.json',dict(task_id=q['task_id'],full_record_sha256=raw['record_sha256']))
                if metric.preempt>max(32,(len(lengths)-already)//3):raise RuntimeError('sustained preemption')
        require(len(lengths)==len(qs) and set(p.stem for p in (folder/'raw').glob('*/*.json'))==expected,'coverage')
        r.durable(folder/'COMPLETE.json',dict(protocol=rel,model=name,phase=phase,completed=len(lengths),lengths_mean=statistics.mean(lengths),lengths_median=statistics.median(lengths),maximum=max(lengths),output_tokens=sum(lengths),finish=dict(finish),empty_eos=empty,load=info,choice=tuning,preemptions=metric.preempt,kv_peak=metric.peak,elapsed_s=time.monotonic()-start,completed_utc=now()))
    finally:h.engine.engine_core.shutdown()
~~~
