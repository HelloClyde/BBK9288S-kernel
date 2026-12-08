"""Persistent settings and media format bounds across malformed/interrupted input."""
from pathlib import Path
import subprocess,tempfile,unittest
from test_debug_models import build
ROOT=Path(__file__).resolve().parents[1]
class SettingsTests(unittest.TestCase):
 def test_persistence_and_media_bounds(self):
  with tempfile.TemporaryDirectory() as folder:
   target=Path(folder)/'settings.exe'
   env=build(ROOT/'tests/debug_models/settings_model.c',target,['-Wno-misleading-indentation','-Wno-sign-compare'])
   result=subprocess.run([str(target)],capture_output=True,text=True,env=env,timeout=20)
   self.assertEqual(result.returncode,0,result.stderr)
   self.assertIn('PASS settings',result.stdout)
