import sys,subprocess,os
from pathlib import Path
if not __debug__:raise RuntimeError('Keep checks enabled')
here=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=False)
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[key]='1'
os.environ['MPLCONFIGDIR']=str(out/'render_cache')
for mod in ('historical','native_tests','panels','sensitivity','plot'):
 subprocess.run([sys.executable,'-I','-B','-X','utf8',str(here/'isolated.py'),str(here/(mod+'.py')),str(out)],check=True)
print('OFFLINE REPLAY COMPLETE')
