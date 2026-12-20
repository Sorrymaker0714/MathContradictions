# Optional adapters. No network access. Caller supplies tokenizer and signed decisions.
import re,json,hashlib
def js(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(b):return hashlib.sha256(b).hexdigest()
ids=tuple('PBV13_'+s for s in ('01159','01177'))
def unresolved_domain(s,rid):
 # These are contextual exclusions from automation, never a positive mathematical verdict.
 plain=re.sub(r'[\x24{}\\]',' ',s).lower();plain=re.sub(r'\s+',' ',plain)
 return bool(re.search(r'vacu|empty (?:common )?(?:domain|set of (?:valid|admissible) x)|no (?:admissible|valid|common) (?:values? of x|domain)|(?:arbitrary|every|any|all) (?:real )?(?:monic|polynomial a)|infinitely many (?:possible |monic )?polynomials|(?:sum|problem|question|answer) (?:is |remains |may be |can be )?(?:undefined|not (?:well[- ]?)?defined|ill[- ]posed)|not (?:necessarily|always) defined|ill[- ]posed|under[- ]?determined|insufficient|counterexample|no (?:finite|well[- ]defined|unique) (?:sum|answer)|空真|空域|无定义',plain) or re.search(r'(?:\bB(?:\s*\(\s*x\s*\))?\s*(?:\\equiv|≡)\s*0|\bB(?:\s*\(\s*x\s*\))?[^.\n]{0,40}\b(?:zero polynomial|identically zero)|(?:choose|take|let|suppose|set)\s*[\x24\\ ]*B(?:\s*\(\s*x\s*\))?\s*=\s*0)',s) or re.search(r'(?i)(?:any|arbitrary) polynomial|polynomial (?:identically )?zero|zero polynomial.{0,30}(?:for|as) b|no such|no solution',plain))

def projected(r,text,rid,*,historical_v2_overlay=False):
 if not historical_v2_overlay or rid not in ids:return None
 from replay import domain_review
 t=r['final_rule'];lane=r['production_route']
 if lane=='G_SUPPLEMENT' and t['adoption']==r['engine_v0']['adoption']=='ADOPTED' and t['route'] in ('CORRECT','INCORRECT'):
  # Frozen follow-up projection, with the original per-case numerical and adoption preconditions.
  status=t['route'];why=t.get('domain_signal','')
  if (rid==ids[1] and status=='CORRECT' and why=='LOG_DOMAIN_CASE' and not unresolved_domain(text,rid) and not re.search('undefined|not defined|does not exist',text,re.I)) or (rid==ids[0] and status=='INCORRECT' and not unresolved_domain(text,rid) and not domain_review(text[max(0,int(t['start'])-290):],rid)):
   return status
 return None
def bind(r,x,g,s,gold,tok,questions,fmt,model):
 dd=[];xx=[]
 mode='B' if r['lane'].endswith('_FULL_READ') else 'A'
 offs=tok.encode(s,add_special_tokens=False).offsets
 start=offs[-300][0] if mode=='A' and len(offs)>300 else 0
 state=dict(problem=x['problem'],reference=gold,unit=g['unit'],answer_type=g['answer_type'],continuation=s[start:],earlier_continuation_omitted=bool(start),end_reason=x['finish_reason'])
 body=dict(model=model,state=state,questions=questions);bh=sha(js(body).encode())
 msg=fmt.format(question=x['problem'],output=s,answer=gold);mh=sha(msg.encode())
 dd.append(dict(id=r['sample_id'],mode=mode,body=body,sha256=bh))
 xx.append(dict(id=r['sample_id'],user_message=msg,user_sha=mh))
 return dd[0],xx[0]
def paired(d3,xverify):
 if d3 in ('CORRECT','INCORRECT') and d3==xverify:return d3
 return 'REVIEW'
def signature(group,cand,ref,typ,fmt):return js([group,cand,ref,typ,fmt])
