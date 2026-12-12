"""Host-only bookkeeping/AST checks. No QEMU or NAND is opened."""
from pathlib import Path
import ast
import sys
import hashlib
import json
import struct
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gui_provider_trace import ProviderTrace

HERE = Path(__file__).resolve().parent
REBUILD = HERE.parent



class Remote:
    def __init__(self):
        self.log, self.breakpoints = [], set()

    def command(self, text):
        self.log.append(('command', text))
        if text == 'c':
            return 'T05'
        verb, pc, size = text.split(',')
        pc = int(pc, 16)
        assert size == '2'
        if verb == 'Z0':
            assert pc not in self.breakpoints
            self.breakpoints.add(pc)
        elif verb == 'z0':
            assert pc in self.breakpoints
            self.breakpoints.remove(pc)
        else:
            raise AssertionError(text)
        return 'OK'

    def read(self, address, size):
        self.log.append(('read', address, size))
        assert size == 4
        return struct.pack('<I', 0x12345678)


class StripTrace(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        if node.name == 'exercise' and node.args.args[-1].arg == 'trace_gui_providers':
            node.args.args.pop();node.args.defaults.pop()
        return self.generic_visit(node)

    def visit_If(self, node):
        if any((isinstance(n, ast.Name) and n.id == 'provider_trace') or
               (isinstance(n, ast.Attribute) and n.attr == 'trace_gui_providers')
               for n in ast.walk(node.test)):
            return None
        return self.generic_visit(node)

    def visit_Assign(self, node):
        if any(isinstance(n, ast.Name) and n.id in ('provider_trace', 'ProviderTrace')
               for n in ast.walk(node.value)):
            return None
        return self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id == 'exercise':
            node.keywords=[k for k in node.keywords if k.arg != 'trace_gui_providers']
        return self.generic_visit(node)

    def visit_Expr(self, node):
        call=node.value
        if isinstance(call, ast.Call):
            if call.args and isinstance(call.args[0], ast.Constant) and call.args[0].value == '--trace-gui-providers':
                return None
        return self.generic_visit(node)


def restore_USB_task_test_identity(node):
    """Undo only the exact typed Task3 expectation; retain the old AST guard."""
    adapted=ast.parse("""
expected={1:0x203863e,3:symbols.get('native_usb_task',0x20832bc),5:0x2088b2e,6:0x20084ee}
task_entries={'kernel_sha256':report['kernel_sha256'],'tasks':tasks,
    'expected':{str(slot):hex(entry)for slot,entry in expected.items()},
    'USB_task_expected_from_actual_linked_symbol':'native_usb_task'in symbols}
(out/'native-task-entry-observation.json').write_text(json.dumps(task_entries,indent=2)+'\\n',encoding='utf-8')
assert all(int(tasks[slot-1]['entry'],16)==entry for slot,entry in expected.items()),task_entries
""").body
    original=ast.parse("""
expected={1:0x203863e,3:0x20832bc,5:0x2088b2e,6:0x20084ee}
assert all(int(tasks[slot-1]['entry'],16)==entry for slot,entry in expected.items())
""").body
    dump=lambda nodes:ast.dump(ast.Module(body=nodes,type_ignores=[]),include_attributes=False)
    expected=dump(adapted);matches=0
    for parent in ast.walk(node):
        body=getattr(parent,'body',None)
        if not isinstance(body,list):continue
        for index in range(len(body)-len(adapted)+1):
            if dump(body[index:index+len(adapted)])==expected:
                body[index:index+len(adapted)]=original;matches+=1;break
    if matches!=1:raise ValueError('Task3 test identity differs from its exact reviewed change')
    return node


class StaticTraceTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=REBUILD/'build', prefix='gui-provider-host-test-')
        self.out = Path(self.temporary.name)
        self.kernel = self.out/'fake-kernel.bin'
        self.kernel.write_bytes(b'host-only synthetic data, never executed')
        self.manifest = json.loads((HERE/'fixtures/gui-provider-trace.json').read_text())
        self.symbols = {row['name']: 0x2396000+256*i
                        for i, row in enumerate(self.manifest['providers'])}
        self.symbols.update(native_system_tick=0x2319dc0, native_current_tcb=0x2319df0)
        self.remote = Remote()
        self.trace = ProviderTrace(self.remote, self.out, self.kernel,
                                   self.symbols, 'abi-ros', self.manifest)

    def tearDown(self):
        self.temporary.cleanup()

    def hit(self, name):
        registers = list(range(21))
        registers[16], registers[18] = self.symbols[name], 0x27ff000
        self.trace.set_context('executing host-injected ancestor', 'CreateWindowEx', 0x23ffff0)
        return self.trace.handle(registers)

    def test_all_positive_one_shot_remove_before_reads_and_continue(self):
        self.assertEqual(len(self.remote.breakpoints), 20)
        for row in self.manifest['providers']:
            name = row['name']
            start = len(self.remote.log)
            self.assertTrue(self.hit(name))
            entry_log = self.remote.log[start:]
            self.assertEqual(entry_log[0], ('command', f'z0,{self.symbols[name]:x},2'))
            self.assertEqual(entry_log[-1], ('command', 'c'))
            self.assertEqual(len(self.trace.active_negative), 10)
            self.assertFalse(self.hit(name))
        self.assertEqual(len(self.trace.events), 10)
        self.assertEqual(len(self.remote.breakpoints), 10)
        report = self.trace.finish()
        self.assertEqual(report['positive_entry_stops_consumed'], 10)
        self.assertTrue(all(row['natural_CPU_path_first_hit'] for row in report['providers']))
        self.trace.close()
        self.assertFalse(self.remote.breakpoints)

    def test_optional_zeros_retained(self):
        for row in self.manifest['providers']:
            if row['required_for_abi_ros']:
                self.hit(row['name'])
        report = self.trace.finish()
        self.assertEqual(sum(row['first_hit_observed'] for row in report['providers']), 3)
        self.assertEqual(sum(row['first_hit_observed'] == 0 for row in report['providers']), 7)

    def test_negative_guard_fails_before_and_after_positive_removal(self):
        self.hit('native_gui_class_lookup')
        registers = [0]*21
        registers[16] = int(self.manifest['providers'][0]['original_start'], 16)
        with self.assertRaisesRegex(AssertionError, 'legacy GUI provider'):
            self.trace.handle(registers)
        self.assertEqual(len(self.trace.active_negative), 10)

    def test_direct_injected_entry_does_not_satisfy_natural_requirement(self):
        name = 'native_gui_class_lookup'
        registers = [0]*21
        registers[16], registers[18] = self.symbols[name], 0x27ff000
        self.trace.set_context('executing host-injected ancestor', name, self.symbols[name])
        self.trace.handle(registers)
        for other in ('native_gui_caption_alloc', 'native_gui_caption_free'):
            self.hit(other)
        with self.assertRaisesRegex(AssertionError, 'required natural'):
            self.trace.finish()

    def test_missing_required_and_non_C_metadata_rejected(self):
        with self.assertRaisesRegex(AssertionError, 'required natural'):
            self.trace.finish()
        symbols = dict(self.symbols)
        symbols['native_gui_class_lookup'] = 0x200cc28
        with self.assertRaises(AssertionError):
            ProviderTrace(Remote(), self.out, self.kernel, symbols, 'abi-ros', self.manifest)

    def test_original_scenarios_AST_exact_after_trace_and_Task3_identity_removal(self):
        # Original formally coordinated runtime SHA184cc99a... at migration.
        # This digest covers the complete existing exercise/main AST, including
        # drive(10000), ROS guards and all scenario assertions, without needing
        # any private analysis directory or historical source snapshot.
        baseline = {'exercise': 'b5a7e4b128afe69ea0bfd5d1f235cc37daa8352c4b33b174449506745e66e7be', 'main': '62121b15278dd9d2af1722fae375ae22bafedf7fc664cc7e1dd952e33f4d63eb'}
        adapted=ast.parse((REBUILD/'archive/unsupported/test_subsystems_runtime.py.txt').read_text())
        for name, expected in baseline.items():
            node=next(n for n in adapted.body if isinstance(n,ast.FunctionDef)and n.name==name)
            if name=='exercise':node=restore_USB_task_test_identity(node)
            node=StripTrace().visit(node)
            digest=hashlib.sha256(ast.dump(node,include_attributes=False).encode()).hexdigest()
            self.assertEqual(digest,expected,name)
        helper=ast.parse((REBUILD/'tools/gui_provider_trace.py').read_text())
        forbidden=[n.attr for n in ast.walk(helper)if isinstance(n,ast.Attribute)and n.attr in ('setregs','write')]
        self.assertEqual(forbidden,[])
        self.assertNotIn('build/analysis',ast.unparse(helper))

    def test_Task3_identity_exception_cannot_hide_wrong_slot_target_or_other_changes(self):
        source=(REBUILD/'archive/unsupported/test_subsystems_runtime.py.txt').read_text(encoding='utf-8')
        for old,new in [("'native_usb_task',0x20832bc","'other_task',0x20832bc"),
                        ("3:symbols.get(","4:symbols.get("),
                        ("'native_usb_task',0x20832bc","'native_usb_task',0x20832be")]:
            with self.subTest(change=new):
                altered=ast.parse(source.replace(old,new))
                node=next(n for n in altered.body if isinstance(n,ast.FunctionDef)and n.name=='exercise')
                with self.assertRaises(ValueError):restore_USB_task_test_identity(node)


if __name__ == '__main__':
    unittest.main()
