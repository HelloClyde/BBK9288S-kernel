from pathlib import Path
import tempfile,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];out=Path(tempfile.mkdtemp(prefix='frames-Font-regression-',dir=ROOT.parent));print('ACTUAL_OUTPUT='+str(out),flush=True)
raise SystemExit(subprocess.call([sys.executable,str(ROOT/'firmware-rebuild/tools/test_system_c.py'),'--runtime-families-only','--only-function','native_gui_TextOutLen','--capture-timeouts','--out',str(out)],cwd=ROOT))
