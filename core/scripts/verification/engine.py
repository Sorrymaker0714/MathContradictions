from sources import *
from adoption import select,Hit,lexical
from adapter import qualified,declarations,rational
from score import semantic_flags
from values import fmt_flags
from dataclasses import asdict
import subprocess,queue,threading,atexit,time,os,psutil
class Worker:
    def __init__(self):self.proc=None;self.cpu=0;self.peak=0;self.timeouts=0;self.total_worker_cpu=0;self.stops=[];atexit.register(self.close)
    def close(self):
        if self.proc is not None:
            pid=self.proc.pid
            if self.proc.poll() is None:
                timing=psutil.Process(pid).cpu_times()
                self.total_worker_cpu+=timing.user+timing.system
                self.proc.kill()
            rc=self.proc.wait(timeout=10)
            self.stops.append(dict(math_process_pid=pid,exit_code=rc))
            self.proc=None
    def start(self):
        # The Windows venv redirector has a different PID from the interpreter.
        # Launch the real interpreter with only the isolated dependency directory.
        env=dict(os.environ,PYTHONPATH=str(Path(psutil.__file__).resolve().parents[1]))
        self.proc=subprocess.Popen([*( [sys._base_executable,'-S'] if os.name=='nt' else [sys.executable] ),'-X','utf8','-B',str(HERE/'official_worker.py')],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8')
        self.q=queue.Queue()
        def listen(stream,q):
            for line in stream:q.put(line.strip())
            q.put(None)
        threading.Thread(target=listen,args=(self.proc.stdout,self.q),daemon=True).start()
        assert self.q.get(timeout=20)=='READY:'+str(self.proc.pid)
    def call(self,req,timeout=4):
        if self.proc is None:self.start()
        self.proc.stdin.write(json.dumps(req)+'\n');self.proc.stdin.flush()
        try:
            line=self.q.get(timeout=timeout)
        except queue.Empty:
            self.close();self.timeouts+=1
            return dict(old='UNKNOWN',mv=None,parsed=[],why='TIMEOUT')
        if line is None:raise RuntimeError('Math-Verify worker exited')
        r=json.loads(line);self.cpu+=r['cpu'];self.peak=max(self.peak,r['peak_bytes']);return r
def extract(s,rid,q,unit,term):
    h,ad,flags,hits=select(s,rid,q,term)
    if ad=='EMPTY':return h,ad,flags,hits
    if ad!='ADOPTED':
        t=qualified(s,dict(problem=q,unit=unit),term,dict(flags=','.join(flags)),[asdict(x) for x in hits])
        if t:
            v,a,b,rule=t;h=Hit(a,b,v,rule,len(s));ad='ADOPTED'
    hazards={'INCOMPLETE_BOX','CODE_OR_QUOTATION','CONDITIONAL_OR_QUOTED_MARKER','RETRACTION_CUE','POSSIBLE_MATH_SUFFIX','DIFFERENT_CLAIMS'}
    if ad!='ADOPTED' and not flags&hazards and not (term=='LENGTH_CAP' and 'REVISION_CUE' in flags):
        # Require an overt conclusion naming the answer, or a submitted standalone boxed conclusion introduced by therefore/thus/hence.
        pat=r'(?:^|[.!?]\s+|\n)\s*(?:(?:therefore|thus|hence|so)[,:]?\s+)?(?:the (?:requested|required|final|correct) (?:value|answer)|our final answer|the answer to the (?:problem|question))\s+(?:is|equals)\s*[:：]?\s*(?:\*\*)?(?:\\\(|\\\[|\${1,2})?(?P<v>[+-]?(?:\d+(?:/\d+|\.\d+)?|\\frac\{-?\d+\}\{\d+\}|\\sqrt\{\d+\}))(?:\\\)|\\\]|\${1,2})?(?:\*\*)?[.!]?\s*\Z'
        m=re.search(pat,s,re.I);candidate=None
        if m:candidate=Hit(*m.span('v'),m['v'],'EXPLICIT_SUBMITTED_VALUE',len(s))
        elif h and h.method=='BOX' and re.fullmatch(r'[\s.$!*\\\])]*',s[h.claim_end:]):
            pos=s.rfind(r'\boxed',0,h.start)
            if re.search(r'(?:^|\n|[.!?]\s+)\s*(?:therefore|thus|hence)[,:]\s*(?:\\\[|\\\(|\${1,2})?\s*$',s[:pos],re.I):candidate=Hit(h.start,h.end,h.text,'EXPLICIT_CONCLUSION_BOX',len(s))
        if candidate and all(lexical(x.text)==lexical(candidate.text) for x in hits):h=candidate;ad='ADOPTED'
    if h and ad=='ADOPTED':
        for m in declarations(s,{'problem':q}):
            if m.end('n')<=h.start and rational(m['n'])!=rational(h.text):
                flags.add('DIFFERING_TARGET_DECLARATION');ad='ADOPTION_REVIEW'
    if h:assert s[h.start:h.end]==h.text
    return h,ad,flags,hits
class Engine:
    def __init__(self):self.worker=Worker();self.cache={};self.requests=0
    def score(self,s,rid,cap):
        g=REG[rid];h,ad,flags,hits=extract(s,rid,g['problem'],g['unit'],'LENGTH_CAP' if cap else 'STOP')
        flags=set(flags);v=h.text if h else '';key='';rec={};hit=False
        if ad=='EMPTY':route='NO_NEW_ANSWER'
        elif g['gold_status']!='VERIFIED_OFFICIAL':route='GOLD_UNRESOLVED'
        elif not h:route='EXTRACTION_FAILED'
        else:
            payload=[g['problem_group_id'],GOLD_HASH,g['answer_type'],v.strip(),fmt_flags(g),'MV0.9.0_C_V1']
            key=sha(compact(payload));hit=key in self.cache;self.requests+=1
            if not hit:self.cache[key]=self.worker.call(dict(rid=rid,v=v))
            rec=self.cache[key];mv=rec['mv'];old=rec['old']
            risk=semantic_flags(s,h,g)
            if h.method in ('UNIT_FINAL_DECLARATION','FULL_REQUESTED_NOUN','REQUESTED_UNIT_EQUATION'):
                risk=semantic_flags(s,Hit(h.start,h.end,v,'TARGET_PROSE',h.claim_end),g)
            n,b=rational(v),rational(str(g['answer']))
            if old=='UNEQUAL' and n and b:
                for rx,k in [(r'cents?|dollars?|percent|meters?|grams?',100),(r'seconds?|minutes?|hours?',60),(r'feet|foot|inch',12),(r'kilomet|meters?|grams?',1000)]:
                    if (b==n*k or b*k==n) and re.search(rx,g['problem'],re.I) and re.search(rx,s,re.I):risk.add('POSSIBLE_UNIT_SCALE')
            flags.update(risk)
            if mv is not None and old in ('EQUAL','UNEQUAL') and mv!=(old=='EQUAL'):flags.add('VERIFIER_DISAGREEMENT')
            if ad!='ADOPTED':route='ADOPTION_UNRESOLVED'
            elif risk or mv is None or old not in ('EQUAL','UNEQUAL') or 'VERIFIER_DISAGREEMENT' in flags:route='EQUIVALENCE_OR_FORMAT_UNRESOLVED'
            else:route='CORRECT' if mv else 'INCORRECT'
        status=route if route in ('CORRECT','INCORRECT','NO_NEW_ANSWER') else 'UNRESOLVED'
        return dict(status=status,route=route,adoption=ad,candidate=v,start=h.start if h else None,end=h.end if h else None,rule=h.method if h else '',flags='|'.join(sorted(flags)),n_candidates=len({x.text for x in hits}),has_new_text=bool(s.strip()),value_key=key,cache_hit=hit,old_math=rec.get('old'),official_math=rec.get('mv'),official_parse=rec.get('why'),confidence='PROVISIONAL_RULE_SUPPORTED' if status!='UNRESOLVED' else 'REVIEW')
