"""Bounded exact math on isolated values. No eval, sympify(string), or free-form code."""
import re, math
import sympy as sp
from functools import lru_cache
from sources import GOLD_HASH,sha,compact

class Unsupported(ValueError): pass
def need(ok):
    if not ok:raise Unsupported()
def degree_bound(x):
    if not x.free_symbols:return 0
    if x.is_Symbol:return 1
    if x.is_Add:return max(map(degree_bound,x.args))
    if x.is_Mul:return sum(map(degree_bound,x.args))
    if x.is_Pow and x.exp.is_Integer and 0<=x.exp<=12:return int(x.exp)*degree_bound(x.base)
    raise Unsupported()
def clean(s):
    s=s.strip()
    while len(s)>1 and s[0]==s[-1]=='$':s=s[1:-1].strip()
    return s.replace(r'\left','').replace(r'\right','').replace(r'\dfrac',r'\frac').replace(r'\tfrac',r'\frac').replace(r'\,',' ').replace(r'\!',' ').replace('−','-').replace(r'\cdot','*').replace(r'\times','*').replace('×','*').replace('√',r'\sqrt').strip()
LEX=re.compile(r'\\sqrt|\\frac|\\pi|\\infty|\d+(?:\.\d+)?|\.\d+|[A-Za-z]|[()+*/^{}-]')
class Arithmetic:
    def __init__(self,s,symbols):
        self.ts=LEX.findall(s)
        need(not re.search(r'[A-Za-z]{2,}',re.sub(r'\\(?:sqrt|frac|pi|infty)(?![A-Za-z])',' ',s)))
        need(len(s)<=150 and 0<len(self.ts)<=55 and ''.join(self.ts)==re.sub(r'\s+','',s))
        need(not re.search(r'\d\s+\\frac|\d\s+\d',s))
        self.ts+=['END'];self.i=0;self.symbols=symbols
    def pop(self):
        t=self.ts[self.i];self.i+=1;return t
    def peek(self):return self.ts[self.i]
    def atom(self):
        t=self.pop()
        if t in ('(','{'):
            v=self.expr();need(self.pop()==(')' if t=='(' else '}'));return v
        if t==r'\sqrt':
            need(self.peek() in ('{','(') or self.peek().isdigit() and len(self.peek())==1)
            v=self.atom();need(v.is_Rational and 0<=v<=10**12);return sp.sqrt(v)
        if t==r'\frac':
            need(self.peek()=='{');n=self.atom();need(self.peek()=='{');d=self.atom()
            need(d.is_number and d.is_zero is False and not d.has(sp.oo));return n/d
        if re.fullmatch(r'\d+(?:\.\d+)?|\.\d+',t):
            need(len(t)<=15);return sp.Rational(t)
        if t==r'\pi':return sp.pi
        if t=='i' and 'i' in self.symbols:return sp.I
        need(t in self.symbols);return sp.Symbol(t)
    def power(self):
        a=self.atom()
        if self.peek()=='^':
            self.pop()
            # Only literal bounded integer exponents, not arbitrary exponent trees.
            brace=self.peek()=='{'
            if brace:self.pop()
            neg=self.peek()=='-'
            if neg:self.pop()
            t=self.pop();need(t.isdigit() and len(t)<=3)
            k=int(t)*(-1 if neg else 1)
            if brace:need(self.pop()=='}')
            need(abs(k)<=12 and (k>=0 or a.is_number and a.is_zero is False))
            need(k!=0 or a.is_zero is False)
            need(not a.free_symbols or not a.is_Add or k<=4)
            need(degree_bound(a)*abs(k)<=12 and all(abs(int(j)).bit_length()*max(1,abs(k))<2048 for j in a.atoms(sp.Integer)))
            a=a**k
        return a
    def unary(self):
        if self.peek() in ('+','-'):return (-1 if self.pop()=='-' else 1)*self.unary()
        return self.power()
    def product(self):
        a=self.unary()
        while self.peek() not in ('+','-','}',')','END'):
            t=self.peek();div=t=='/'
            if t in ('*','/'):self.pop()
            else:
                # 2(3), 3x and a radical product are supported. No juxtaposed digits.
                need(not (t[0].isdigit() or t.startswith('.')))
            b=self.unary()
            if div:need(b.is_number and b.is_zero is False and self.peek() in ('END','+','-','*','/','}',')'))
            a=a/b if div else a*b
        return a
    def expr(self):
        a=self.product()
        while self.peek() in ('+','-'):
            op=self.pop();b=self.product();a=a+b if op=='+' else a-b
        return a
@lru_cache(maxsize=17000)
def expr(s,syms):
    p=Arithmetic(s,syms);a=p.expr();need(p.peek()=='END' and sp.count_ops(a)<48 and not a.has(sp.nan,sp.zoo,sp.oo,-sp.oo))
    if a.free_symbols:
        need(len(a.free_symbols)<=3 and degree_bound(a)<=12)
    return sp.expand(a)
def mode(g):
    t=g['answer_type']
    if t in ('set_or_multicomponent','set_of_ordered_pairs','ordered_pair_solution_set','set_of_ordered_triples'):return 'SET'
    if t=='interval':return 'INTERVAL'
    if t in ('ordered_pair','ordered_triple','ordered_list'):return 'ORDERED'
    if t in ('scalar','scalar_thousands_separators','symbolic_or_text','Expression','Numerical'):return 'EXPR'
    return 'UNSUPPORTED_TYPE'
def symbols(g):
    a=clean(str(g['answer']))
    # Restrict polynomial symbols to the published expression, excluding TeX names.
    a=re.sub(r'\\[A-Za-z]+','',a)
    return ''.join(sorted(set(re.findall(r'[A-Za-z]',a))))
def parts(s):
    stack=[];out=[];begin=0
    for i,c in enumerate(s):
        if c in '({[':stack.append(c)
        elif c in ')}]':need(stack and stack.pop()=={')':'(','}':'{',']':'['}[c])
        elif c==',' and not stack:out.append(s[begin:i].strip());begin=i+1
    need(not stack);out.append(s[begin:].strip());need(len(out)<=20 and all(out));return out
def exact(s,g):
    s=clean(s);t=mode(g);sy=symbols(g)
    need(0<len(s)<190)
    def elem(x):return expr(x.strip(),sy)
    if t=='INTERVAL':
        need(s[0] in '[(' and s[-1] in '])')
        a,b=parts(s[1:-1]);endpoint=lambda x: -sp.oo if x==r'-\infty' else sp.oo if x in (r'\infty',r'+\infty') else elem(x)
        lo,hi=endpoint(a),endpoint(b);need(lo<hi and (lo!=-sp.oo or s[0]=='(') and (hi!=sp.oo or s[-1]==')'))
        return ('INTERVAL',s[0],lo,hi,s[-1])
    if t=='ORDERED':
        if s.startswith('(') and s.endswith(')'):s=s[1:-1]
        xs=parts(s);need(len(xs)>1);return ('ORDERED',tuple(map(elem,xs)))
    if t=='SET':
        if s.startswith(r'\{') and s.endswith(r'\}'):s=s[2:-2]
        elif s.startswith('{') and s.endswith('}') and ',' in s:s=s[1:-1]
        s=s.replace(r'\text{ and }',',')
        nested='pair' in g['answer_type'] or 'triple' in g['answer_type']
        def component(x):
            if nested:
                need(x.startswith('(') and x.endswith(')'));xx=parts(x[1:-1]);need(len(xx)==(3 if 'triple' in g['answer_type'] else 2));return tuple(map(elem,xx))
            return elem(x)
        return ('SET',frozenset(component(x) for x in parts(s)))
    need(t=='EXPR')
    if re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',s):s=s.replace(',','')
    return elem(s)
def expression_unit(s,g):
    s=clean(s);u=g.get('unit') or ('degrees' if r'\circ' in str(g['answer']) or re.search(r'\bin degrees\b',g['problem'],re.I) else '')
    if u=='degrees':
        s=re.sub(r'(?:\^\{?\\circ\}?|°|\\text\{\s*degrees\s*\}|\s+degrees)\s*$','',s,flags=re.I)
    elif u=='percent':
        s=re.sub(r'(?:\\?%|\s+percent)\s*$','',s,flags=re.I)
    elif u:
        pat=re.escape(u)
        s=re.sub(r'(?:\\text\{\s*'+pat+r'\s*\}|\s+'+pat+r')\s*$','',s,flags=re.I)
    return s.strip()
def fmt_flags(g):
    q=g['problem'].lower()
    return dict(simplest_fraction=bool(re.search('simplified common fraction|simplest (?:common )?fraction|fraction in (?:its )?simplest',q)),fraction_required=bool(re.search('(?:enter|express) your answer as a (?:common )?fraction',q)),mixed_number='express your answer as a mixed number' in q,integer_form=bool(re.search('rounded to the nearest integer[.]?$|express your answer as an integer',q)),decimal_tenth='nearest tenth' in q,proof=g['proof_request_screen'],unit=g['unit'],problem_sha256=g['problem_sha256'])
def fraction_form(s):
    m=re.fullmatch(r'(-?)\\frac\{(-?\d+)\}\{(\d+)\}|(-?\d+)/(\d+)',clean(s))
    if not m:return None
    return (int(m[1]+m[2]) if m[3] and not(m[1] and m[2].startswith('-')) else int(m[4]),int(m[3] or m[5]))
def valcheck(v,g):
    try:
        a=exact(expression_unit(v,g),g)
    except (Unsupported,ValueError,TypeError,IndexError,ZeroDivisionError,sp.PolynomialError,RecursionError):return 'UNPARSED',False
    if g['gold_status']!='VERIFIED_OFFICIAL':return 'GOLD_UNRESOLVED',True
    try:
        b=exact(expression_unit(str(g['answer']),g),g)
        flags=fmt_flags(g)
        if flags['proof']:return 'PROOF_REVIEW',True
        if flags['mixed_number']:return 'FORMAT_REVIEW',True
        if flags['integer_form'] and not re.fullmatch(r'[+-]?\d+',clean(v)):return 'FORMAT_REVIEW',True
        if flags['simplest_fraction'] or flags['fraction_required']:
            form=fraction_form(v)
            if not form or flags['simplest_fraction'] and (form[1]<=0 or math.gcd(*form)!=1):return 'FORMAT_REVIEW',True
        if flags['decimal_tenth'] and not re.fullmatch(r'[+-]?\d+\.\d',clean(v)):return 'ROUNDING_REVIEW',True
        if type(a) is tuple or type(b) is tuple:
            if type(a)!=type(b) or a[0]!=b[0]:return 'TYPE_REVIEW',True
            if a==b:return 'EQUAL',True
            # Unequal representations of algebraic components may still be equivalent.
            def rational_components(x):
                if isinstance(x,(tuple,frozenset)):return all(rational_components(y) for y in x)
                return isinstance(x,str) or x in (sp.oo,-sp.oo) or x.is_Rational
            return ('UNEQUAL' if rational_components(a) and rational_components(b) else 'EQUIVALENCE_REVIEW'),True
        diff=sp.expand(a-b)
        if diff==0:return 'EQUAL',True
        if diff.free_symbols:return ('UNEQUAL' if diff.is_polynomial() and not sp.Poly(diff,*sorted(diff.free_symbols,key=str)).is_zero else 'EQUIVALENCE_REVIEW'),True
        if diff.is_zero is False:return 'UNEQUAL',True
        return 'EQUIVALENCE_REVIEW',True
    except (Unsupported,ValueError,TypeError,IndexError,ZeroDivisionError,sp.PolynomialError,RecursionError):return 'GOLD_OR_FORMAT_REVIEW',True
