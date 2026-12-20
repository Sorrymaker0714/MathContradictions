# Constrain Python file reads to package, output and installed environment.
from pathlib import Path
import os,sys,runpy
module=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
allowed=[module.parents[1],out,Path(sys.base_prefix).resolve(),Path(sys.prefix).resolve()]
def guard(event,args):
    if event.startswith(('socket.','subprocess.','os.system','os.startfile')):
        raise PermissionError(event)
    if event=='open' and isinstance(args[0],(str,bytes)) and os.name=='nt':
        f=Path(os.path.abspath(os.fsdecode(args[0])))
        if not any(f.is_relative_to(a) for a in allowed) and str(f).lower()!=os.devnull:
            raise PermissionError('Outside isolated run: '+str(f))
sys.addaudithook(guard)
sys.path.insert(0,str(module.parent))
sys.argv=[str(module),str(out)]
runpy.run_path(str(module),run_name='__main__')
