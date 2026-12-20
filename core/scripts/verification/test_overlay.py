"""Synthetic gate tests only. No study question, answer or trajectory is needed."""
import os,sys,tempfile,json,hashlib,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    os.environ['REFERENCE_DIR']=tmp
    roots=['PBV13_01159','PBV13_01177','toy-unregistered']
    cases=['zero polynomial','reciprocal','ordinary','undefined']
    for n in range(3):
        q='Toy arithmetic?'
        with (d/f'v{n}.jsonl').open('w',encoding='utf8') as out:
            for name in roots:
                print(json.dumps(dict(root_id=name,problem_group_id=name,answer='7',answer_type='scalar',
                    gold_status='UNRESOLVED' if name in roots[:2] else 'VERIFIED_OFFICIAL',
                    problem=q,problem_sha256=hashlib.sha256(q.encode()).hexdigest(),proof_request_screen=False,unit='')),file=out)
    from replay import domain_review
    from routing import projected
    assert domain_review(cases[0],roots[0])=='ZERO_POLYNOMIAL_OR_EXISTENCE'
    assert domain_review(cases[1],roots[1])=='LOG_DOMAIN_CASE'
    assert not domain_review(cases[0],roots[1]) and not domain_review(cases[1],roots[0])
    assert not domain_review(cases[0],roots[2])
    assert all(not domain_review(cases[2],name) for name in roots)
    with (d/'cases').open('x',encoding='utf8') as out:
        for name in roots:
            for i,cue in enumerate(cases):
                print(json.dumps(dict(root_id=name,sample_id=name+str(i),text=cue+r'. Final answer: \boxed{7}',is_truncated=0,finish='stop',empty_eos=False)),file=out)
    def invoke(on):
        out=d/str(on)
        subprocess.run([sys.executable,'-B',str(here/'replay.py'),str(d/'cases'),str(out)]+(['--historical-v2-overlay'] if on else []),check=True)
        return [json.loads(t)for t in out.read_text('utf8').splitlines()]
    disabled,enabled=invoke(False),invoke(True)
    assert len(enabled)==len(disabled)==12
    for i,(a,b) in enumerate(zip(disabled,enabled)):
        assert not a['final_rule'].get('rule','').startswith('G_V2:')
        if i<8:
            assert b['final_rule']['rule'].startswith('G_V2:')
            assert b['final_rule']['domain_signal']==domain_review(cases[i%4],roots[i//4])
            if b['final_rule']['domain_signal']:assert b['production_route']=='G_SUPPLEMENT'
        else:assert a==b
    for i,result in enumerate(['INCORRECT','CORRECT']):
        rec=dict(production_route='G_SUPPLEMENT',engine_v0=dict(adoption='ADOPTED'),final_rule=dict(adoption='ADOPTED',route=result,start=5,domain_signal='LOG_DOMAIN_CASE'))
        assert projected(rec,'ordinary',roots[i]) is None
        def compat(s,key):return projected(rec,s,key,historical_v2_overlay=True)
        assert compat('ordinary',roots[i])==result
        assert compat('undefined',roots[i]) is None and compat('ordinary',roots[2]) is None
        rec['engine_v0']['adoption']='UNKNOWN'
        assert compat('ordinary',roots[i]) is None
    print('PASS: 12 synthetic inputs x both modes, domain and post-projection controls')
