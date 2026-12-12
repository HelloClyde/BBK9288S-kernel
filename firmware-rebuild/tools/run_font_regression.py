from pathlib import Path
import sys,tempfile,subprocess
ROOT=Path(__file__).resolve().parents[2]
out=Path(tempfile.mkdtemp(prefix='draw-Font25-regression-',dir=ROOT.parent))
print('ACTUAL_OUTPUT='+str(out),flush=True)
p=subprocess.run([sys.executable,str(ROOT/'firmware-rebuild/tools/test_system_c.py'),'--runtime-families-only','--only-function','native_gui_TextOutLen','--capture-timeouts','--out',str(out)],cwd=ROOT)
raise SystemExit(p.returncode)
