from sources import *
from math_verify import parse,verify,LatexExtractionConfig
from values import valcheck,expression_unit
import time,psutil,logging,os
from functools import lru_cache
logging.disable(logging.CRITICAL)
@lru_cache(maxsize=512)
def gold(latex):
    return parse('$'+latex.strip('$')+'$',extraction_config=[LatexExtractionConfig()],fallback_mode='no_fallback',parsing_timeout=None)
def reply(req):
    if req.get('test_sleep'):
        time.sleep(10)
    rid=req['rid'];g=REG[rid];v=req['v']; base=req.get('baseline',False)
    gv=expression_unit(str(g['answer']),g) if not base else str(g['answer'])
    a=gold(gv)
    if base:
        b=parse(v,parsing_timeout=None)
        # README default on full prediction, with fallback strings retained.
        a=parse('$'+gv.strip('$')+'$',parsing_timeout=None)
        old='NA'
    else:
        old=valcheck(v,g)[0]
        v=expression_unit(v,g)
        if not v or len(v)>190 or '$' in v or '\n' in v or re.search(r'\\(?:boxed|text|hbox|begin|end)\b',v):
            return dict(old=old,mv=None,parsed=[],why='VALUE_SURFACE_UNSUPPORTED')
        b=parse('$'+v+'$',extraction_config=[LatexExtractionConfig()],fallback_mode='no_fallback',parsing_timeout=None)
    return dict(old=old,mv=bool(verify(a,b,timeout_seconds=None)) if a and b else None,parsed=[str(x)[:300] for x in b],types=[type(x).__name__ for x in b],why='PARSED' if a and b else 'PARSE_FAILED')
if __name__=='__main__':
    print('READY:'+str(os.getpid()),flush=True)
    for line in sys.stdin:
        start=time.process_time()
        try:out=reply(json.loads(line))
        except Exception as e:out=dict(old='ERROR',mv=None,parsed=[],why=type(e).__name__)
        out.update(cpu=time.process_time()-start,peak_bytes=psutil.Process().memory_info().rss)
        print(json.dumps(out,ensure_ascii=True),flush=True)
