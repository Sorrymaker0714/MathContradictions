from shared import *
from typed_values import decision
from score import semantic_flags
from adoption import Hit

from dataclasses import asdict
import psutil,time,logging,subprocess,queue,threading,os
logging.disable(logging.CRITICAL)
overlay,gh=reg(1)
def service():
    print('READY:'+str(os.getpid()),flush=True)
    for line in sys.stdin:
        req=json.loads(line)
        try: out=decision(req,overlay[req['root_id']])
        except Exception as e:out=dict(result='HOLD',rule='VALUE_ERROR_'+type(e).__name__)
        print(json.dumps(out),flush=True)
class Bound:
    def __init__(self):self.p=None
    def stop(self):
        if self.p:self.p.kill();self.p.wait(timeout=10);self.p=None
    def get(self,r):
        if not self.p:
            env=dict(os.environ,PYTHONPATH=str(Path(psutil.__file__).resolve().parents[1]))
            self.p=subprocess.Popen([*( [sys._base_executable,'-S'] if os.name=='nt' else [sys.executable] ),'-X','utf8','-B',str(Path(__file__).resolve()),'worker'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf8')
            self.q=queue.Queue()
            def read(stream,q):
                for ln in stream:q.put(ln.strip())
            threading.Thread(target=read,args=(self.p.stdout,self.q),daemon=True).start()
            assert self.q.get(timeout=15)=='READY:'+str(self.p.pid)
        self.p.stdin.write(json.dumps({k:r[k] for k in ('candidate','root_id','flags')})+'\n');self.p.stdin.flush()
        try:return json.loads(self.q.get(timeout=4))
        except queue.Empty:self.stop();return dict(result='HOLD',rule='TIMEOUT')
def noun(s,q,rid,cap):
    if cap:return
    target=re.search(r'(?:^|[.!?]\s+)What is the ([\w -]{6,95})\?\s*$',q.split('[asy]')[0].strip(),re.I)
    if not target or re.search(r'\b(?:and|or|if|when|not)\b',target[1],re.I):return
    name=re.escape(target[1].strip())
    pat=r'(?:^|\n|(?<=[.!?])\s+)\s*(?:(?:so|therefore|hence|thus),\s*)?(?:the\s+\*\*|\*\*the\s+|the\s+)'+name+r'\s+(?:is|equals)\s+([+-]?\d+(?:/\d+|\.\d+)?)(?:\*\*)?[.!]?\s*\Z'
    m=re.search(pat,s,re.I)
    if not m or m[0].count('**')%2:return
    h,ad,flags,hits=extract(s,rid,q,REG[rid]['unit'],'STOP')
    if flags&{'RETRACTION_CUE','REVISION_CUE','DIFFERENT_CLAIMS','CONDITIONAL_OR_QUOTED_MARKER','INCOMPLETE_BOX','CODE_OR_QUOTATION','POSSIBLE_MATH_SUFFIX','MULTIPLE_SURFACES'}:return
    if any(x.text.strip()!=m[1] for x in hits):return
    if re.search(name+r'\s+(?:is|equals)\s+',s[:m.start()],re.I):return
    return Hit(*m.span(1),m[1],'EXACT_QUESTION_NOUN_MARKDOWN',len(s))
def human_route(route,slen,flags):
    if route=='GOLD_UNRESOLVED':return 'GROUP_GOLD'
    if route=='EQUIVALENCE_OR_FORMAT_UNRESOLVED':return 'VALUE_AND_LOCAL_CONTEXT' if flags&ctx else 'VALUE_AND_FORMAT_ONLY'
    if route in ('ADOPTION_UNRESOLVED','EXTRACTION_FAILED'):
        base='ADOPTION' if route=='ADOPTION_UNRESOLVED' else 'EXTRACTION'
        return base+'_FULL_READ' if slen>=6000 or flags&{'RETRACTION_CUE','DIFFERENT_CLAIMS','MULTIPLE_SURFACES'} else base
    return ''

def apply(r,text,native,worker,kc,vals):
    db=text; uses=Counter(); typedinfo={}; decided=Counter(); gc=defaultdict(Counter)
    def cont(db,r):return db
    rid=r['root_id'];tid=r['sample_id'];g=overlay[rid];base=r['status'];status=base;route=r['route'];s=None;cause='INHERIT';key=r['value_key'];v=r['candidate'];a,b=r['start'],r['end'];flags=set(r['flags'].split('|'));ad=r['adoption']
    if standalone(r):
        uses[key]+=1
        if key not in kc:
            kc[key]=worker.get(r);typedinfo[key]=(rid,v,r['old_math'],r['official_math'],r['official_parse'])
        rec=kc[key];cause=rec['rule']
        if rec['result']!='HOLD':
            assert ad=='ADOPTED'
            s=cont(db,r);assert s[int(a):int(b)]==v
            status=route=rec['result'];decided['977']+=1
    elif route=='GOLD_UNRESOLVED':
        gc[rid]['original_blocked']+=1
        if g['gold_status']=='VERIFIED_DERIVED':
            s=cont(db,r)
            h,ad,fl,_=extract(s,rid,g['problem'],g['unit'],'LENGTH_CAP' if int(r['is_truncated']) else 'STOP')
            assert (h.text if h else '')==v and ad==r['adoption']
            flags.update(fl)
            if not h:route='EXTRACTION_FAILED'
            elif ad!='ADOPTED':route='ADOPTION_UNRESOLVED'
            else:
                route='EQUIVALENCE_OR_FORMAT_UNRESOLVED';flags.update(semantic_flags(s,h,g))
                if not ctx.intersection(flags):
                    key=sha(compact([rid,gh,g['answer_type'],v,fmt_flags(g)]))
                    if key not in vals:vals[key]=worker.get(r)
                    rec=vals[key];cause=rec['rule']
                    if rec['result']!='HOLD':status=route=rec['result'];decided['gold']+=1
            gc[rid][route]+=1
    if route in ('ADOPTION_UNRESOLVED','EXTRACTION_FAILED') and g['gold_status']=='VERIFIED_OFFICIAL' and not int(r['is_truncated']):
        s=cont(db,r) if s is None else s;h=noun(s,g['problem'],rid,False)
        if h and not semantic_flags(s,h,g):
            rec=native.call(dict(rid=rid,v=h.text))
            from adapter import rational
            n,ref=rational(h.text),rational(str(g['answer']))
            scale_risk=n and ref and any(n*k==ref or ref*k==n for k in (12,60,100,1000)) and re.search(r'cents?|dollars?|percent|hours?|minutes?|seconds?|feet|inch|met(?:er|re)|grams?',g['problem']+' '+s,re.I)
            if not scale_risk and rec['old'] in ('EQUAL','UNEQUAL') and rec['mv']==(rec['old']=='EQUAL'):
                status=route='CORRECT' if rec['mv'] else 'INCORRECT';ad='ADOPTED';v=h.text;a=h.start;b=h.end;cause=h.method;decided['noun']+=1
                key=sha(compact([rid,gh,v,fmt_flags(g),'NOUN']))
    return dict(status=status,route=route,review_queue=human_route(route,len(text),flags),rule=cause,candidate=v,start=a,end=b,adoption=ad,value_key=key,flags="|".join(sorted(flag for flag in flags if flag)))
if __name__=='__main__' and sys.argv[1:]==['worker']:service()
