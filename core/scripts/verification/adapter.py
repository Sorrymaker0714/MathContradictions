"""V1 development patch. All surface matches are on the physically separate continuation."""
from sources import *
from values import clean,expr
from fractions import Fraction
from adoption import label
N=r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:/\d+|\.\d+)?'
blockflags={'CONDITIONAL_OR_QUOTED_MARKER','RETRACTION_CUE','CODE_OR_QUOTATION','POSSIBLE_MATH_SUFFIX','INCOMPLETE_BOX'}
def rational(s):
    s=clean(str(s)).strip()
    m=re.fullmatch(r'(-?)\\frac\{(-?\d+)\}\{(\d+)\}',s)
    if m:s=m[1]+m[2]+'/'+m[3]
    if not re.fullmatch(N,s):return None
    try:return Fraction(s.replace(',',''))
    except (ValueError,ZeroDivisionError):return None
def units(g):
    u=g['unit'];q=g['problem']
    if not u and re.search(r'how many years old is',q,re.I):u='years old'
    return u
def target(q):
    q=q.split('[asy]')[0]
    matches=re.findall(r'\bwhat is (?:the )?([a-zA-Z][\w ,\-]{4,125})\?',q,re.I)
    if not matches:return []
    phrase=matches[-1].strip().lower()
    if any(x in phrase for x in (' if ', ' when ', ',', ' or ', ' and ')):return []
    names=[phrase]
    shortened=re.sub(r' of the [a-z]+$','',phrase)
    if shortened!=phrase and len(shortened.split())>=4:names.append(shortened)
    return names
def declarations(s,g):
    names=target(g['problem'])
    if not names:return []
    pattern=r'(?:^|\n|(?<=[.!?])\s+)\s*(?:(?:therefore|thus|so|hence),?\s+)?(?:the )?(?P<obj>'+'|'.join(re.escape(n) for n in names)+r') (?:is|equals)\s+(?:\*\*)?(?P<n>'+N+r')(?:\*\*)?[.]?(?=\s|$)'
    return list(re.finditer(pattern,s,re.I))
def unit_value(text,u):
    if not u:return None
    rx=r'(?:\*\*|__)?(?P<n>'+N+r')(?:\*\*|__)?\s+(?:'+re.escape(u)+r')'
    return re.fullmatch(rx,text.strip(),re.I)
def qualified(s,g,term,z,hits):
    u=units(g);matches=[]
    if u:
        # Require an explicit final declaration and exact target unit. Paired markdown must close.
        rx=r'(?:^|\n)[\s#✅]*(?:\*\*)?(?:the )?final answer(?: is|:)\s*:?\s*(?:\*\*)?(?P<n>'+N+r')(?:\*\*)?\s+'+re.escape(u)+r'(?:\*\*)?[.!]?\s*\Z'
        m=re.search(rx,s,re.I)
        if m and m[0].count('**')%2==0:matches.append((m,'UNIT_FINAL_DECLARATION'))
    for m in declarations(s,g):
        if m['obj'].lower()==target(g['problem'])[0] and not s[m.end():].strip():matches.append((m,'FULL_REQUESTED_NOUN'))
    if 'cups of flour would Paul Bunyan need' in g['problem']:
        m=re.search(r'Paul Bunyan would need:\s*\\\[(?P<lhs>[\d.\s\\times*+/\-]+?)\s*=\s*(?P<n>'+N+r')\s*\\text\{\s*cups of flour\s*\}\.?\\\]\.?\s*\Z',s,re.I)
        if m:
            try:
                if expr(clean(m['lhs']),'')==expr(clean(m['n']),''):matches.append((m,'REQUESTED_UNIT_EQUATION'))
            except (ValueError,TypeError,IndexError):pass
    if len(matches)!=1:return None
    m,method=matches[0];v=m['n'];n=rational(v)
    if n is None or set(z['flags'].split(','))&blockflags:return None
    if term=='LENGTH_CAP' and 'REVISION_CUE' in z['flags']:return None
    for h in hits:
        if h['start']>=m.start('n') and h['end']<=m.end():continue
        x=h['text']
        parsed=rational(x)
        if parsed is None and u and (um:=unit_value(x,u)):parsed=rational(um['n'])
        if parsed!=n:return None
    return v,*m.span('n'),method
