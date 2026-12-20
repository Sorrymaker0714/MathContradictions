"""Bounded, whole-object canonicalization. No completion or answer-driven substring search."""
import re
from math import gcd
from fractions import Fraction
from shared import *
from values import expression_unit
from official_worker import gold as mv_parse
from math_verify import verify
def atom(s):
    m=re.fullmatch(r'\\(?:text|mathrm)\{\s*([A-Za-z]+)\s*\}',s.strip())
    return (m[1] if m else s.strip()).casefold()
def mathscalar(a,b,g):
    ag=dict(g,answer=b,answer_type='symbolic_or_text',unit='',gold_status='VERIFIED_OFFICIAL',proof_request_screen=False,problem='Compare the two exact mathematical values.')
    old=valcheck(a,ag)[0]
    if old not in ('EQUAL','UNEQUAL'):return None
    x,y=mv_parse(b),mv_parse(a)
    if not x or not y:return None
    mv=verify(x,y,timeout_seconds=None)
    return mv if mv==(old=='EQUAL') else None
def mat(s):
    m=re.fullmatch(r'\\begin\{(pmatrix|bmatrix)\}(.*?)\\end\{\1\}',s.strip(),re.S)
    if not m:return None
    rows=[row.split('&') for row in re.split(r'\\\\',m[2])]
    if not rows or len(rows)>8 or not 1<=len(rows[0])<=8 or any(len(r)!=len(rows[0]) for r in rows):return None
    return [[x.strip() for x in r] for r in rows]
def mixed(s):
    s=s.strip()
    m=re.fullmatch(r'(-?)(\d+)(?:\s*\\(?:d|t)?frac\{(\d+)\}\{(\d+)\}|\s+(\d+)/(\d+))',s)
    if not m:return None
    n,d=int(m[3] or m[5]),int(m[4] or m[6])
    if not 0<n<d or gcd(n,d)!=1:return None
    return str((-1 if m[1] else 1)*(int(m[2])+Fraction(n,d)))
def wanted_unit(q,unit):
    q=q.split('[asy]')[0].lower()
    if unit:return unit.lower()
    if 'degree measure' in q or 'in degrees' in q:return 'degrees'
    if r'\$' in q and re.search(r'how much .*worth\?',q):return 'dollars'
    m=re.search(r'\bwhat is (?:the number of |the [a-z ]{1,50}, in )(inches|feet|minutes|seconds|meters|centimeters)\b',q)
    if m:return m[1]
    m=re.search(r'how many ([a-z]+) (?:are|were|does|did)\b',q)
    return m[1] if m else ''
def stripunit(s,u):
    if not u:return s
    if u=='degrees':return re.sub(r'(?:\^\{?\\circ\}?|°| degrees)$','',s).strip()
    if u=='dollars':s=re.sub(r'^\\\$\s*(?=\d)','',s)
    return re.sub(r'(?:\s+'+re.escape(u)+r'|\s*\\text\{\s*'+re.escape(u)+r'\s*\})$', '',s,flags=re.I).strip()
def decision(r,g):
    s=r['candidate'].strip();ref=g['answer'];q=g['problem'].split('[asy]')[0];kind=g['answer_type'];f=fmt_flags(g)
    def result(v,rule,norm=None):return dict(result='HOLD' if v is None else 'CORRECT' if v else 'INCORRECT',rule=rule,normalized=norm)
    if 'VERIFIER_DISAGREEMENT' in r['flags']:return result(None,'PRESERVE_NATIVE_CONFLICT')
    if not s or len(s)>320 or f['proof']:return result(None,'PROOF_OR_SCOPE')
    if kind=='named_extrema':
        t=re.sub(r'\\(?:text|mathrm)\{\s*(min(?:imum)?(?: value)?|max(?:imum)?(?: value)?|and|[:,=])\s*\}',r' \1 ',s.lower()).replace(r'\min','min').replace(r'\max','max').replace(r'\quad',' ').replace(r'\,',' ')
        m=re.fullmatch(r'\s*(min(?:imum)?|max(?:imum)?)(?: value)?\s*(?:[=:]|is)\s*(-?\d+)\s*(?:,|;|and)\s*(min(?:imum)?|max(?:imum)?)(?: value)?\s*(?:[=:]|is)\s*(-?\d+)\s*',t)
        if m and m[1][:3]!=m[3][:3]:return result({m[1][:3]:int(m[2]),m[3][:3]:int(m[4])}==ref,'EXPLICIT_NAMED_EXTREMA')
        return result(None,'EXTREMA_ROLE_REVIEW')
    if kind=='integer_pair_solution_set' and isinstance(ref,list):
        txt=re.fullmatch(r'\\text\{([A-Za-z ]+)\}',s)
        if (txt[1] if txt else s).strip().casefold() in ('no solutions','no integer solutions','no pairs',r'\emptyset',r'\varnothing'):return result(not ref,'EXPLICIT_EMPTY_SET')
        t=s.replace(r'\left','').replace(r'\right','').strip()
        m=re.fullmatch(r'\\\{(.*)\\\}',t)
        pair=r'\(\s*([+-]?\d+)\s*,\s*([+-]?\d+)\s*\)'
        listing=m[1] if m else t
        if (m or len(re.findall(pair,listing))>=2) and re.fullmatch(pair+'(?:\\s*,\\s*'+pair+')*',listing):
            v={tuple(map(int,p)) for p in re.findall(pair,listing)}
            return result(v==set(map(tuple,ref)),'COMPLETE_INTEGER_PAIR_SET',sorted(v))
        return result(None,'PAIR_SET_REVIEW')
    ref=str(ref).strip('$ ').strip()
    if f['simplest_fraction'] or f['fraction_required'] or f['decimal_tenth'] or f['integer_form']:return result(None,'PRESERVE_FORMAT_CONSTRAINT')
    u=wanted_unit(q,g['unit']);a=stripunit(s,u);b=stripunit(ref,u)
    if f['mixed_number']:
        x,y=mixed(a),mixed(b)
        return result(mathscalar(x,y,g) if x and y else None,'EXACT_PROPER_MIXED_NUMBER',[x,y])
    if kind=='matrix':
        x,y=mat(a),mat(b)
        if not x or not y or (len(x),len(x[0]))!=(len(y),len(y[0])):return result(None,'MATRIX_SHAPE')
        checks=[mathscalar(i,j,g) for row,col in zip(x,y) for i,j in zip(row,col)]
        return result(all(checks) if None not in checks else None,'MATRIX_COMPONENTS',checks)
    if kind=='named_pair':
        m=re.search(r'(?:determine|find)\s+\$([a-z])\$\s+and\s+\$([a-z])\$\s*[?.]?\s*$',q,re.I)
        if not m:return result(None,'VARIABLE_BINDING_REVIEW')
        t=a.replace(r'\quad','').replace(r'\,',' ')
        v=re.fullmatch(r'([A-Za-z])\s*=\s*(-?\d+)\s*,\s*([A-Za-z])\s*=\s*(-?\d+)',t)
        gs=b.split(',')
        if not v or {v[1],v[3]}!={m[1],m[2]} or len(gs)!=2:return result(None,'VARIABLE_BINDING_REVIEW')
        dic={v[1]:v[2],v[3]:v[4]};checks=[mathscalar(dic[n],val,g) for n,val in zip(m.groups(),gs)]
        return result(all(checks) if None not in checks else None,'QUESTION_ORDER_NAMED_PAIR',checks)
    days=set('monday tuesday wednesday thursday friday saturday sunday'.split())
    for labels in [days,{'yes','no'}]:
        if atom(a) in labels and atom(b) in labels:return result(atom(a)==atom(b),'EXACT_CATEGORICAL',[atom(a),atom(b)])
    if kind not in ('Numerical','Expression','scalar','symbolic_or_text','scalar_thousands_separators'):return result(None,'STRUCTURED_TYPE_REVIEW')
    rule=[]
    if a!=s:rule.append('REQUESTED_UNIT')
    if kind=='scalar_thousands_separators':
        def sep(z):
            z=z.replace(r'\!','')
            return z.replace(',','') if re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+',z) else z
        a,b=sep(a),sep(b);rule.append('THOUSANDS_GROUPS')
    v=re.fullmatch(r'([A-Za-z])\s*=\s*([^=]+)',a)
    if v and re.search(r'\b(?:find|value of|values of|determine)\s+\$'+re.escape(v[1])+r'\$(?:[?. ]|$)',q):
        a=v[2];rule.append('NAMED_REQUESTED_QUANTITY')
    if not rule:return result(None,'UNSUPPORTED_OR_SEMANTIC')
    return result(mathscalar(a,b,g),'+'.join(rule),[a,b])
