"""No inference. Inspect a mock submission and consume a fixed transport fixture."""
import sys,json
from types import SimpleNamespace as Obj
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from generation import rendering,submit,seed
from historical_transport import generate_many
from natural_request import expand
class Tokenizer:
    def apply_chat_template(self,messages,**kw):
        assert messages==[{'role':'user','content':'q'}]
        assert kw==dict(tokenize=False,add_generation_prompt=True,enable_thinking=False)
        return '<think>\n\n</think>\n\n'
    def encode(self,s,**kw):
        assert kw==dict(add_special_tokens=False)
        return list(s.encode())
class Params(Obj):
    def update_from_generation_config(self,fields,eos):
        assert eos in self.stop_token_ids
class Fixture:
    def __init__(self):self.calls=[]
    def add_request(self,k,x,p): self.calls.append((k,x,p))
    def has_unfinished_requests(self):return bool(self.calls)
    def step(self):
        k,x,p=self.calls.pop()
        return [Obj(finished=True,request_id=k,outputs=[Obj(text='',token_ids=[],finish_reason='stop',stop_reason=None)],**x)]
cfg=json.loads((base/'scripts/sampling.json').read_bytes())
for m in cfg['models']:
    if 'Qwen3' not in m['model']:continue
    w=dict(cfg['sampling'],stop_token_ids=m['stop_ids'],seed=seed('fixture',0))
    h=Obj(engine=Fixture(),runtime={},tokenizer=Tokenizer(),RequestOutputKind=Obj(FINAL_ONLY=Obj(name='FINAL_ONLY')),SamplingParams=Params,generation_config_fields={},eos_token_id=m['stop_ids'][0])
    text='<think>\n\n</think>\n\nx'
    z=dict(text=text,prompt_token_ids=list(text.encode()))
    assert rendering(h,m,z,dict(user='q',assistant_prefill='x'))==len(text)-1
    assert submit(h,'fixture',z,w)==w
    h.engine=Fixture()
    a,=generate_many(h,[dict(slot_id='fixture',sampling_params=w,prompt_token_ids=z['prompt_token_ids'])])
    assert a[1]['completion_text']=='' and a[1]['sampling_params_effective']==w
assert expand(dict(case_id='u',sample_id='v',sample_index=0,seed=47),{'u':{}},dict(sampling={}))['sampling_params']==dict(seed=47)
print('Offline transport fixtures passed')
