from sources import *
from collections import Counter,defaultdict
from values import valcheck,fmt_flags
from engine import extract,Worker
ctx={'APPROXIMATION_CONTEXT','TARGET_UNIT_UNCONFIRMED','EXACT_OR_APPROXIMATE_REVIEW','UNIT_CONVERSION_REVIEW','PERCENT_SCALE_REVIEW','POSSIBLE_UNIT_SCALE'}
def standalone(r):return r['route']=='EQUIVALENCE_OR_FORMAT_UNRESOLVED' and not ctx.intersection(r['flags'].split('|'))
