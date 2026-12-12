"""Reject missing portable scenario dependencies before launching a guest."""
from pathlib import Path
import builtins,dis,sys,types,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import gui_packed_rows_oracle as rows
import gui_row_lifetime_oracle as lifetime

def missing_globals(function,namespace=None):
    namespace=function.__globals__ if namespace is None else namespace
    pending=[function.__code__];missing=set()
    while pending:
        code=pending.pop()
        for instruction in dis.get_instructions(code):
            if instruction.opname in ('LOAD_GLOBAL','LOAD_NAME'):
                name=instruction.argval
                if name not in namespace and not hasattr(builtins,name):missing.add(name)
        pending.extend(item for item in code.co_consts if isinstance(item,types.CodeType))
    return missing

class RasterOracleDependencyTests(unittest.TestCase):
    def test_all_portable_scenario_and_frame_helpers_have_bound_globals(self):
        for module,names in [(rows,['exercise_rows','exercise_lifetimes','exercise_aliases']),
                             (lifetime,['frame_contract','expected_pattern','trace_rows'])]:
            for name in names:
                with self.subTest(function=name):self.assertEqual(missing_globals(getattr(module,name)),set())
        self.assertIs(rows.read32,lifetime.read32)

    def test_missing_lifetime_dependency_is_detected_without_executing_a_guest(self):
        namespace=dict(rows.__dict__);namespace.pop('read32')
        self.assertEqual(missing_globals(rows.exercise_lifetimes,namespace),{'read32'})

if __name__=='__main__':unittest.main()
