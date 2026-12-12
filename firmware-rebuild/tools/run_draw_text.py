from pathlib import Path
import sys,tempfile,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
out=Path(tempfile.mkdtemp(prefix='draw-normal-',dir=ROOT.parent))
cmd=[sys.executable,str(ROOT/'firmware-rebuild/tools/test_system_c.py'),'--runtime-families-only','--only-function','native_gui_DrawTextEx','--capture-timeouts','--out',str(out)]
print('ACTUAL_OUTPUT='+str(out),flush=True)
p=subprocess.run(cmd,cwd=ROOT)
print('DRAW_EXIT='+str(p.returncode),flush=True)
raise SystemExit(p.returncode)
