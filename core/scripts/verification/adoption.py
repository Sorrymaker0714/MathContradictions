"""Only the new continuation is passed into this scanner; no access to source answers."""
import re
from dataclasses import dataclass,asdict

import sys

from survey import boxes,prose_claim,target, label,openwrap,wrap, form
from values import clean
@dataclass(frozen=True)
class Hit:
    start:int
    end:int
    text:str
    method:str
    claim_end:int
def lexical(v):
    return re.sub(r'[\s]','',clean(v))
def shell(s):
    # Only formatting after a COMPLETE declaration. No ellipses or question marks.
    return not re.search(r'\.\s*\.',s) and bool(re.fullmatch(r'(?:[\s.$*!✅✔]|\\[\])])*',s))
num=r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+|/\d+)?'
rev=re.compile(r"\b(?:actually|instead|retract(?:ed)?|wrong|incorrect|mistake|rather than|wait|not correct|on second thought|reconsider|correction)\b",re.I)
hyp=re.compile(r"\b(?:if|maybe|could|might|would|assum(?:e|ing)|suppose|hypothetically|guess|not|wrong|incorrect|previous|earlier)\b",re.I)
delims=[(r'\[',r'\]'),(r'\(',r'\)'),('$$','$$'),('$','$')]
def terminal_bold(line):
    return bool(re.search(r'(?:^|[\s:])\*\*[^*\n]+\*\*[.\s]*\Z',line))
# Input-side contracts identify the requested mathematical object, independent of its value.
roles={
 '00549':r'(?:the )?number (?:that )?(?:must|should|needs to) (?:be placed|go|be put) in the box(?: [^.!?\n]{1,90})? (?:is|equals)',
 '00403':r'(?:the )?remainder when [^.!?\n]{1,150} (?:is|equals)',
 '00312':r'(?:the )?result of 4 divided by [^.!?\n]{1,75} (?:is|equals)',
 '00866':r'(?:the )?probability(?: [^.!?\n]{0,50}?)? (?:is|equals)',
 '00582':r'rosa is','00045':r'(?:mazie gave darla|darla received)',
 '00018':r'(?:the nurses|they) started with','00112':r'(?:daisy bought|the bag of carrots weighed)',
 '00138':r'mary should bake','00159':r'the redwood weighs'}
role_units={'00582':r'years old','00045':r'marbles','00018':r'bandages(?: on the first day)?','00112':r'pounds(?: of carrots)?','00138':r'pans(?: worth of cupcakes)?','00159':r'pounds'}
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
