from sources import *
import engine,closeout as cl
from closeout import apply
from values import valcheck
from importlib.metadata import version
ids=tuple('PBV13_'+s for s in ('01159','01177'))
def domain_review(text,rid):
 # Signals send the trajectory to review; they never award correctness.
 lo=text.lower();flat=re.sub(r'[\s{}$\\_()*·]','',lo)
 cue=re.search(r'vacuous|empty (?:common )?domain|ill[- ](?:posed|defined)|undefined|not (?:well[- ]|always |necessarily )?defined|no (?:finite|well.defined|unique|definite) (?:sum|answer|value)|counterexample|infinitely many|not guaranteed|insufficient|underdetermined|无定义|空真|定义域为空|题设不足',lo)
 if cue:return 'DOMAIN_OR_ALTERNATIVE_STATEMENT'
 if rid==ids[0] and (re.search(r'zero polynomial|identically zero|identically 0|every monic|arbitrary monic|no solutions?|no such',lo) or re.search(r'b(?:x)?(?:equiv|≡|=)0',flat)):return 'ZERO_POLYNOMIAL_OR_EXISTENCE'
 if rid==ids[1] and (re.search(r'(?:ab|ba|atimesb|acdotb)(?:=1(?![0-9])|neq1|ne1|≠1)',flat) or re.search(r'base (?:is |of )?(?:one|1)\b|reciprocal|cannot be evaluated|does not exist',lo)):return 'LOG_DOMAIN_CASE'
 return ''
def reasons(cand,txt,hi,flags,v):
        reasons=[]
        if cand.strip().strip('*.').lower() in {'correct','accurate','the answer','above','as shown','same'}:
            reasons.append('候选仅为评语或指代')
        bare=re.sub(r'\\[A-Za-z]+',' ',cand)
        if not re.search(r'[A-Za-z]{2,}',bare):
            symbols=set(re.findall(r'[A-Za-z]',bare))-set('ie')
            absent=[vname for vname in symbols if not re.search(r'(?<![A-Za-z])'+re.escape(vname)+r'(?![A-Za-z])',v['problem'],re.I)]
            if absent:reasons.append('候选中的符号或多问对应需核查局部定义')
        if v['proof_requested']:reasons.append('题面明确要求证明或额外说明，孤立值不能判完整性')
        if flags.intersection({'MULTIPLE_SURFACES','CAPPED_AFTER_CLAIM','DIFFERENT_CLAIMS','RETRACTION_CUE','CONDITIONAL_OR_QUOTED_MARKER','INCOMPLETE_BOX','POSSIBLE_MATH_SUFFIX'}):reasons.append('提交范围或后续采纳需原文')
        if re.search(r'\b(as above|as before|see above|the (?:former|latter)|previous (?:answer|result)|aforementioned|above (?:value|expression))\b',cand,re.I) or re.search(r'\b(actually|instead|mistake|correction|wait|rather than)\b',txt[hi:],re.I):reasons.append('上下文指代或候选后出现改判信号')
        if re.search(r'(?:[+\-*/=^_,]|\\(?:frac|sqrt|cdot))\s*$',cand) or cand.count('{')!=cand.count('}'):reasons.append('提取边界可能截断数学对象')
        # Units or a mathematical qualifier immediately outside the extracted span can change its meaning.
        suffix=re.sub(r'^[\s$}*.,:;\\)\]]+','',txt[hi:hi+90])
        if re.match(r'(?:approximately\b|percent\b|degrees?\b|(?:square |cubic )?(?:dollars?|cents?|meters?|centimeters?|feet|inches|hours?|minutes?|seconds?)\b|%)',suffix,re.I):reasons.append('单位或精度限定在候选区间外')
        return reasons
def run(src,dst,*,historical_v2_overlay=False):
 g,gh=reg(2)
 assert version('math-verify')=='0.9.0' and version('sympy')=='1.14.0'
 eng=engine.Engine();num=engine.Engine();typed=cl.Bound();kc={};vals={}
 orig=num.worker.call
 def local(q):
  rec=orig(q);rec['old_from_unamended_registry']=rec['old'];rec['old']=valcheck(q['v'],engine.REG[q['rid']])[0];return rec
 num.worker.call=local
 oldgh=engine.GOLD_HASH
 for i,line in enumerate(src,1):
  x=json.loads(line);tid=x['sample_id']
  if x.get('text') is None or x.get('finish') not in ('stop','length') or x['is_truncated']!=int(x['finish']=='length') or (not x['text'].strip() and not(x.get('empty_eos') and x['text']=='' and x['finish']=='stop')):
   print(json.dumps(dict(sample_id=tid,production_route='TECHNICAL_CHECK')),file=dst);continue
  rid=x['root_id'];text=x['text'];cap=x['is_truncated'];gold=g[rid]
  z=eng.score(text,rid,cap)
  r={**{k:v for k,v in x.items() if k!='text'},**z}
  t=apply(r,text,eng.worker,typed,kc,vals);lane=t['review_queue'];route='PYTHON' if t['status']!='UNRESOLVED' else 'V' if lane=='VALUE_AND_FORMAT_ONLY' else 'T'
  if historical_v2_overlay and rid in ids and text.strip():
   # Same numeric projection and domain-objection gate as the V2 G supplement.
   assert z['route']=='GOLD_UNRESOLVED'
   prev=engine.REG[rid];engine.REG[rid]={**prev,'answer':gold['answer'],'gold_status':'VERIFIED_OFFICIAL'};engine.GOLD_HASH=gh
   try:e=num.score(text,rid,cap)
   finally:engine.REG[rid]=prev;engine.GOLD_HASH=oldgh
   risk=domain_review(text,rid);candidate=e['candidate']
   eligible=e['adoption']==z['adoption']=='ADOPTED' and (candidate,e['start'],e['end'])==(z['candidate'],z['start'],z['end'])
   route='G_SUPPLEMENT'
   if eligible and not risk:
    if e['status'] in ('CORRECT','INCORRECT'):route='PYTHON'
    elif not(e['flags'] or not candidate or re.search(r'\\text\b|[=;:]|\b(?:if|or|assuming|undefined)\b',candidate,re.I)):route='V'
   t=dict(e,rule='G_V2:'+e['rule'],status=e['status'] if route=='PYTHON' else 'UNRESOLVED',review_queue=route,domain_signal=risk)
  if route=='V':
   assert t['adoption']=='ADOPTED' and text[int(t['start']):int(t['end'])]==t['candidate']
   risk=reasons(t['candidate'],text,int(t['end']),set(z['flags'].split('|')),dict(problem=gold['problem'],proof_requested=gold['proof_request_screen']))
   if risk:route='V_TRAJECTORY_FALLBACK'
   t['value_routing_evidence']=risk
  print(json.dumps(dict(sample_id=tid,engine_v0=z,final_rule=t,production_route=route),ensure_ascii=True),file=dst)
  if i%5000==0:print(i,flush=True)
 eng.worker.close();num.worker.close();typed.stop()
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description='Offline rule replay, with optional study-specific V2 compatibility.')
 parser.add_argument('input')
 parser.add_argument('output')
 parser.add_argument('--historical-v2-overlay',action='store_true',help='Reproduce the legacy reference gate for the two documented problem IDs')
 args=parser.parse_args()
 with open(args.input,encoding='utf8')as src, open(args.output,'x',encoding='utf8')as dst:
  run(src,dst,historical_v2_overlay=args.historical_v2_overlay)
