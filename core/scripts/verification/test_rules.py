"""Self-contained offline checks. No original items."""
import os,json,tempfile,sys,subprocess,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 q='Toy number?'
 gold=dict(answer='7',answer_type='scalar',gold_status='VERIFIED_OFFICIAL',problem=q,problem_sha256=hashlib.sha256(q.encode()).hexdigest(),proof_request_screen=False,unit='')
 for n in range(3):
  (d/f'v{n}.jsonl').write_text(''.join(json.dumps(dict(gold,root_id=k,problem_group_id=k,answer=v))+'\n' for k,v in [('toy1','7'),('toy2','8')]),encoding='utf8')
 cases=[r'Final answer: \boxed{7}',r'Final answer: \boxed{8}',r'Final answer: \boxed{7}. I retract this.',r'Final answer: \boxed{7}. Final answer: \boxed{8}',r'Final answer: \boxed{',r'Final answer: \boxed{7}','','','No decision.',r'Final answer: \boxed{7}',r'Final answer: \boxed{7}',None,' ']
 with (d/'cases').open('w',encoding='utf8')as f:
  for i,s in enumerate(cases):
   print(json.dumps(dict(sample_id=str(i),root_id='toy2' if i==9 else 'toy1',text=s,is_truncated=int(i in (4,5)),finish='length' if i in (4,5) else 'stop',empty_eos=i==6)),file=f)
 subprocess.run([sys.executable,'-B','-X','utf8',str(here/'replay.py'),str(d/'cases'),str(d/'out')],env=dict(os.environ,REFERENCE_DIR=tmp),check=True)
 out=list(map(json.loads,(d/'out').read_bytes().splitlines()))
 v=[x.get('final_rule',{}).get('status',x['production_route'])for x in out]
 print(v)
 a,b,c,u='CORRECT','INCORRECT','TECHNICAL_CHECK','UNRESOLVED'
 assert v==[a,b,u,u,u,a,'NO_NEW_ANSWER',c,u,b,a,c,c]
 assert out[0]['engine_v0']['value_key']!=out[9]['engine_v0']['value_key'] and out[10]['engine_v0']['cache_hit']
 print('Rule tests passed')
