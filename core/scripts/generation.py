# Offline assembly helpers and dormant historical vLLM methods.
# No engine creation. The statistics command never calls submit.
from hashlib import sha256
def require(flag,message):
 if not flag:raise ValueError(message)
def seed_key(run,namespace,protocol,model,revision,root,arm,canonical,rendered,rep,native_sample=None):
 if run==1:
  if not native_sample:raise ValueError('original native sample key withheld')
  parts=['C2_FINAL201_V1',protocol,'FORMAL',model,revision,native_sample,rendered,str(rep)]
 elif run in [2,3]:
  parts=['C2_MATCHED_EXTENSION_V1' if run==2 else namespace,protocol,'FORMAL',model,revision,root,arm,canonical,rendered,str(rep)]
 else:raise ValueError('unknown run')
 return '|'.join(parts)
def seed(key,nonce):
 return int(sha256((key+'|seed|'+str(nonce)).encode()).hexdigest()[:8],16)
def same_sampling(actual, requested):
    a, b = dict(actual), dict(requested)
    a_stop, b_stop = a.pop("stop_token_ids", None), b.pop("stop_token_ids", None)
    return isinstance(a_stop, list) and isinstance(b_stop, list) and set(a_stop) == set(b_stop) and a == b

def rendering(h,m,z,c):
    tok=h.tokenizer;qwen='Qwen3' in m['model']
    hdr=tok.apply_chat_template([dict(role='user',content=c['user'])],tokenize=False,add_generation_prompt=True,**({'enable_thinking':False} if qwen else {}))
    require(hdr+c['assistant_prefill']==z['text'] and tok.encode(z['text'],add_special_tokens=False)==z['prompt_token_ids'],'assistant prefill mismatch')
    require(not qwen or hdr.endswith('<think>\n\n</think>\n\n'),'non-thinking header')
    require(z['prompt_token_ids'][-1] not in m['stop_ids'],'closed assistant turn')
    return len(hdr)
def submit(h,tid,z,want):
    kw=dict(want,output_kind=h.RequestOutputKind.FINAL_ONLY)
    sp=h.SamplingParams(**kw);sp.update_from_generation_config(h.generation_config_fields,h.eos_token_id)
    observed={k:getattr(sp,k) for k in kw};observed['output_kind']=observed['output_kind'].name
    require(same_sampling(observed,want),'effective sampler changed')
    h.engine.add_request(tid,dict(prompt_token_ids=z['prompt_token_ids']),sp)
    return observed
