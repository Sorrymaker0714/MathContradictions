import os,json,hashlib,re,sys
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
def reg(n):
 p=Path(os.environ['REFERENCE_DIR'])/('v%d.jsonl'%n)
 return {d['root_id']:d for d in map(json.loads,p.read_bytes().splitlines())},sha(p.read_bytes())
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True)
REG,GOLD_HASH=reg(0)
