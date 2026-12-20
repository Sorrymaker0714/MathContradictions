import json,re,collections,gzip,sys
from dataclasses import asdict
from sources import *
from values import expression_unit,clean,mode
from adoption import select,form
routes=('DETERMINISTIC_CORRECT','DETERMINISTIC_INCORRECT','NO_NEW_ANSWER','ADOPTION_UNCERTAIN_PARSED','VALUE_OR_FORMAT_REVIEW','NO_PARSED_CANDIDATE','GOLD_UNRESOLVED')
def semantic_flags(s,h,g):
    flags=set()
    if not h:return flags
    q=g['problem'].lower()
    # Keep exact equality separate from a rounded look-alike or an unsupported output unit.
    if re.search(r'\\approx|≈|\bapprox(?:imately)?\b|\brounded to\b',s[max(0,h.start-180):h.end+50],re.I):
        flags.add('APPROXIMATION_CONTEXT')
    measures=re.findall(r'\b(?:cents?|dollars?|feet|foot|inches|yards?|meters?|metres?|centimeters?|miles?|hours?|minutes?|seconds?|degrees?|radians?|percent(?:age)?|pounds?|kilograms?|grams?)\b',s.lower())
    unit=g.get('unit')
    if unit and h.method!='TARGET_PROSE' and measures and unit in ('pounds','minutes','weeks','years','miles/hour'):
        if not re.search(r'\b'+re.escape(unit.rstrip('s'))+r's?\b',s[max(0,h.start-220):h.end+60],re.I):
            flags.add('TARGET_UNIT_UNCONFIRMED')
    if re.search(r'\d\.\d',h.text) and re.search(r'\\sqrt|\\pi',str(g['answer'])):
        flags.add('EXACT_OR_APPROXIMATE_REVIEW')
    # Different named dimensions / scales in the derivation require explicit target-unit evidence.
    groups=[r'cents?|dollars?',r'feet|foot|inches|yards?|meters?|metres?|centimeters?|miles?',r'hours?|minutes?|seconds?',r'degrees?|radians?',r'pounds?|kilograms?|grams?']
    for pattern in groups:
        us={w.rstrip('s').replace('feet','foot').replace('inche','inch') for w in measures if re.fullmatch(pattern,w)}
        if len(us)>1 and h.method!='TARGET_PROSE':flags.add('UNIT_CONVERSION_REVIEW')
    if unit=='percent' and h.method!='TARGET_PROSE' and not re.search(r'%|percent',h.text,re.I):
        flags.add('PERCENT_SCALE_REVIEW')
    if re.search(r'\b(?:radians?|cents?)\b',s[max(0,h.start-90):h.end+30],re.I) and (unit not in ('cents','radians') and h.method!='TARGET_PROSE'):flags.add('UNIT_CONVERSION_REVIEW')
    return flags
