import ast, re, math, statistics, sys
from fractions import Fraction
from collections import defaultdict
from functools import lru_cache
import sympy as sp
def boxes(s):
    out=[]
    for m in re.finditer(r'\\boxed\s*\{',s):
        depth=1;j=m.end()
        while j<len(s) and depth:
            if s[j] in '{}' and (j==0 or s[j-1]!='\\'):depth+=1 if s[j]=='{' else -1
            j+=1
        if not depth:out.append({'start':m.start(),'end':j,'quote':s[m.start():j]})
    return out
def rational(s):
    t=s.strip()
    m=re.fullmatch(r'\\(?:d?frac)\{(-?\d+)\}\{(\d+)\}',t)
    if m:t='/'.join(m.groups())
    if not re.fullmatch(r'[+-]?(?:\d+(?:/\d+|\.\d+)?|\.\d+)',t):return None
    try:return Fraction(t)
    except (ValueError,ZeroDivisionError):return None
# All expressions are applied to the new text only. Gold is consulted after candidate selection.
label=re.compile(r'\b(?:(?:the\s+)?(?:final|correct)\s+answer\b(?:\s+is\b)?|(?:the|our|my)\s+answer\s+is\b|answer\s*:)',re.I)
change=re.compile(r'\b(?:actually|instead|correction|retract|rather than|not correct|incorrect|mistake|wait|wrong|recalculate|reconsider)\b',re.I)
wrap=re.compile(r'(?:[\s:.*#$✅✔]|\\[\[\]\(\)])*\Z')
openwrap=re.compile(r'(?:[\s:*$✅✔]|\\[\[(])*\Z')
bare=re.compile(r'[-+]?(?:\d+(?:,\d{3})*(?:/\d+|\.\d+)?|\.\d+)(?![\w/])')
def norm(v):
    x=re.sub(r'\s+','',v).replace(r'\dfrac',r'\frac').replace(r'\tfrac',r'\frac')
    if re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',x):x=x.replace(',','')
    if x.startswith(r'-\frac'):x=x[1:].replace('{','{-',1)
    return rational(x) if len(x)<100 else None
def form(v):
    if not v:return 'NO_LOCATED_SURFACE'
    x=v.strip().replace(r'\left','').replace(r'\right','')
    if r'\begin{' in x:return 'MATRIX_OR_ENVIRONMENT'
    if x.startswith(r'\text{') and len(re.findall(r'[A-Za-z]+',x))>=5:return 'TEXT_OR_LATEX_EXPRESSION'
    if r'\cup' in x or re.search(r'^\[.*[,;].*[\])]$',x) or re.search(r'^\(.*[,;].*\]$',x) or (r'\infty' in x and ',' in x):return 'INTERVAL_OR_UNION'
    if re.search(r'\\[{}]',x):return 'SET_NOTATION'
    if re.search(r'\\pm|\bor\b|\\text\{ or',x):return 'MULTIPLE_BRANCHES'
    if norm(x) is not None:return 'FRACTION' if '/' in x or 'frac' in x else 'DECIMAL' if '.' in x else 'INTEGER'
    if ',' in x:return 'TUPLE_LIST_OR_OPEN_INTERVAL'
    if 'sqrt' in x or '√' in x:return 'RADICAL'
    if 'frac' in x:return 'FRACTION_EXPRESSION'
    if re.search(r'\\text|[a-zA-Z]{4}',x):return 'TEXT_OR_LATEX_EXPRESSION'
    return 'OTHER_EXPRESSION'
# Pre-audited scalar targets: names describe the requested quantity; never the answer.
target={
'00258':r'c','00280':r'a\s*\+\s*b\s*\+\s*m','00293':r'a\s*\+\s*b\s*\+\s*c',
'00355':r'(?:sum of (?:the |its )?digits|digit sum)','00403':r'(?:remainder)',
'00445':r'q','00500':r'b','00637':r'(?:maximum value|maximum)','00734':r'a\s*\+\s*b',
'01672':r'(?:sum of (?:all |the )?(?:positive )?divisors(?: of 1184)?)',
'01705':r'(?:last (?:decimal )?digit)','01897':r'(?:rank(?: of (?:the matrix |matrix )?a)?)',
'02129':r'(?:value of the expression|sum|expression)','00519':r'(?:number of (?:such |possible )?(?:integers|values)(?: of n)?)',
'00650':r'(?:sum of (?:the )?coefficients(?: of g\(x\))?)','01874':r'x\^2\s*\+\s*y\^2\s*\+\s*z\^2',
'00514':r'(?:number of (?:different )?(?:assortments|ways))','01596':r'(?:number of (?:remaining )?integers(?: remaining)?)',
'02185':r'(?:maximum (?:possible )?number of (?:positive terms|positive integers|positive indices))',
'00662':r'(?:remainder)','01545':r'(?:closest integer|nearest integer)',
'01604':r'(?:number of employees|total number of employees)','00754':r'(?:number of (?:such )?pages)',
'01483':r'(?:total number of rotated cycles|number of rotated cycles)',
'00404':r'(?:smallest (?:positive )?integer n|minimum (?:value of )?n)',
}
def key(v):
    n=norm(v)
    return str(n) if n is not None else re.sub(r'\s+','',v)
def has_target(s,rid,num):
    t=target.get(rid[-5:])
    if not t:return False
    # Standalone target directly bound to its reported value. Unit-bearing tasks are not admitted.
    cleaned=s.lower().replace(r'\boxed','').replace(r'\(','').replace(r'\)','').replace(r'\[','').replace(r'\]','')
    cleaned=re.sub(r'[$*{}]','',cleaned)
    for m in re.finditer(r'(?<![a-z0-9+-])(?:'+t+r')\s*(?:is(?: equal to)?|=|:)\s*([+-]?(?:\d+(?:,\d{3})*(?:/\d+|\.\d+)?|\.\d+))(?![/\w+*^-]|\.\d)',cleaned):
        lead=cleaned[max(0,m.start()-55):m.start()]
        if re.search(r'\b(?:if|unless|assum(?:e|ing)|suppose|maybe|might|wrong|not)\b[^.!?\n]*$',lead):continue
        rest=cleaned[m.end():]
        if not re.match(r'^[ \t]*(?:$|\n|[.,;:!?](?!\d))',rest):continue
        if re.match(r'^[ \t]*[,;]?\s*(?:or|if|unless|instead)\b',rest):continue
        if norm(m[1])==num:return True
    return False
def prose_claim(s,rid,marks,term):
    # Terminal declarative sentences for selected single targets. No gold values in the grammar.
    patterns={
      '00005':r'(?:mrs\.? harrington|she) sold N oranges',
      '00018':r'(?:the nurses|they) started with N bandages on the first day',
      '00028':r'N(?:%| percent) of candy[’\x27]s spools are blue',
      '00045':r'mazie gave darla N marbles',
      '00077':r'there are N good oranges',
      '00079':r'(?:they wrote (?:a total of )?N stories (?:in total|altogether)|the total number of stories they wrote altogether is N)',
      '00112':r'(?:daisy bought N pounds of carrots|the bag of carrots weighed N pounds)',
      '00138':r'mary should bake N pans(?: worth of cupcakes| of cupcakes)?',
      '00149':r'joanne (?:gathered|picked) N apples from the average trees',
      '00159':r'(?:the redwood|the remaining redwood) weighs N pounds',
      '00167':r'N people are infected after three days',
      '00582':r'rosa is N years old'}
    pat=patterns.get(rid[-5:])
    if not pat:return None
    cut=len(s)
    if term and marks and marks[-1].end()<=term['start'] and openwrap.fullmatch(s[marks[-1].end():term['start']]):
        # Ignore only a matching, terminal restatement, checked by caller.
        cut=marks[-1].start()
        secondary=re.search(r'(?:\bfinal answer\s*:\s*)$',s[:cut],re.I)
        if secondary:cut=secondary.start()
    chunk=s[:cut]
    number=r'([+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[+-]?\d+(?:\.\d+)?)'
    pat=pat.replace('N',r'[*$]*'+number+r'[*$]*')
    found=re.search(r'(?:^|\n|[.!?]\s+)\s*(?:[✅#*\s]*(?:(?:therefore|thus|so|hence)[, ]+|(?:final answer|answer)\s*:[\s*]*)?)[* ]*(?:'+pat+r')[.\s*!$]*\Z',chunk,re.I)
    if not found:return None
    idx=next(i for i,v in enumerate(found.groups(),1) if v is not None)
    a,b=found.span(idx)
    if term and cut<len(s) and norm(term['value'])!=norm(s[a:b]):return None
    return dict(start=a,end=b,value=s[a:b],kind='TARGET_WITH_UNIT')
