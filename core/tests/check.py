import sys,hashlib,csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for line in (root/'SHA256SUMS.txt').read_text('utf8').splitlines():
 assert hashlib.sha256((root/line[66:]).read_bytes()).hexdigest()==line[:64]
for row in csv.DictReader((root/'scripts/versions.csv').open(encoding='utf8')):
 assert hashlib.sha256((root/row['component']).read_bytes()).hexdigest()==row['component_sha256']
for f,n in [('ARM_COUNTS',48),('V4_292',292),('FIG3_HIST143',36),('BASELINES_HIST143',24),('TABLE1_HIST143',12)]:
 assert len(list(csv.DictReader((Path(sys.argv[1])/(f+'.csv')).open(encoding='utf8'))))==n
import json
checks=json.loads((Path(sys.argv[1])/'tests103.json').read_bytes())
assert len(checks)==4 and all(x['B']==50000 for x in checks)
assert len(list(csv.DictReader((Path(sys.argv[1])/'boundary_same_side.csv').open())))==6
print('Integrity and design checks passed')
