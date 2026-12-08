"""Task endings must respect core services, ownership and changed handles."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from test_debug_models import build

ROOT=Path(__file__).resolve().parents[1]

class TaskManagerTests(unittest.TestCase):
    def test_real_adapter_guards_and_end_requests(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'task-manager-model.exe'
            env=build(ROOT/'tests/debug_models/task_manager_model.c',target,
                      ['-Wno-misleading-indentation'])
            result=subprocess.run([str(target)],capture_output=True,text=True,env=env,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('PASS task manager model',result.stdout)
