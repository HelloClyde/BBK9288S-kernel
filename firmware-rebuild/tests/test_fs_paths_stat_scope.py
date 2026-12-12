"""Controlled stat component boundaries stay separate from real-stat chains."""
from pathlib import Path
import ast,hashlib,inspect,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from test_runtime_fs_paths import (STAT,STAT_COMPONENT_MODE,FSPathGuestAdapter,
    PersistentGuardRemote,stat_component_plan,stat_component_handler)
from fs_real_path_oracle import RealStatTraceRemote
import test_runtime_fs_paths as paths

class Remote:
    def __init__(self,pc=STAT):self.commands=[];self.pc=pc;self.stepped=False
    def command(self,text):
        self.commands.append(text)
        if text=='s':self.stepped=True
        return 'T05'if text in ['c','s']else'OK'
    def regs(self):
        values=[0]*21;values[16]=self.pc+(2 if self.stepped else 0)
        values[18]=0x27e0000-(16 if self.stepped else 0);return values
    def read(self,address,length):return bytes.fromhex('0302')
    def setregs(self,values):raise AssertionError('trace must never inject registers/PC')
    def write(self,address,raw):raise AssertionError('trace must never inject code/results')

class Guest:
    def __init__(self):self.remote=Remote();self.void_entries={0x1234}

class PathStatScopeTests(unittest.TestCase):
    def test_all_1040_cases_and_stat_result_helper_AST_unchanged(self):
        function=ast.parse(inspect.getsource(paths._exercise)).body[0];reversed_fields=0
        for node in ast.walk(function):
            if isinstance(node,ast.Dict)and len(node.keys)==1 and ast.unparse(node)=='{g.stat_fixture_entry: stat}':
                node.keys=[ast.Name(id='STAT',ctx=ast.Load())];reversed_fields+=1
        self.assertEqual(reversed_fields,1)
        self.assertEqual(hashlib.sha256(ast.dump(function,include_attributes=False).encode()).hexdigest(),
            '794c8a2b64635246227574ee0030223a99b39200001dca90434f8064250e40b6')

    def test_exact_stat_api_plan_native_linked_moved(self):
        plan=stat_component_plan([{'native_fs_stat':STAT},{'native_fs_stat':0x2398000},{'native_fs_stat':0x2701000}])
        self.assertEqual([p['entry']for p in plan],[STAT,0x2398000,0x2701000])
        self.assertEqual([p['provider_recovered']for p in plan],[False,True,True])

    def test_wrong_original_or_helper_boundary_rejected(self):
        with self.assertRaises(AssertionError):stat_component_plan([{'native_fs_stat':STAT+2},{},{}])
        with self.assertRaises(AssertionError):stat_component_plan([{}, {'native_fs_stat':0x2398000,'native_fs_stat_core':0x2398000},{}])
        with self.assertRaises(AssertionError):stat_component_plan([{}, {'native_fs_stat':0x2398000,'native_fs_chdir':0x2398000},{}])
        with self.assertRaises(AssertionError):stat_component_plan([{}, {'native_fs_stat':STAT+2},{}])

    def test_implicit_or_real_scope_cannot_install_stat_result_fixture(self):
        g=Guest()
        for mode in [None,'real-stat','unrecovered-only']:
            with self.assertRaises(AssertionError):FSPathGuestAdapter(g,{STAT},stat_fixture_entry=0x2398000,mode=mode)
        self.assertEqual(g.remote.commands,[])

    def test_handler_refuses_wrong_actual_entry_before_injection(self):
        calls=[];trace=[]
        handler=stat_component_handler(0x2398000,0x2397000,lambda *args:calls.append(args),trace)
        registers=[0]*21;registers[16]=STAT
        with self.assertRaises(AssertionError):handler(object(),registers)
        self.assertEqual(calls,[]);self.assertEqual(trace,[])

    def test_handler_preserves_controlled_result_and_errno_event(self):
        event={'kind':'unrecovered-stat-boundary','result':0xffffffff,'mutated_drive':1};trace=[]
        handler=stat_component_handler(0x2398000,0x2397000,lambda *args:(0xffffffff,event),trace)
        registers=[0]*21;registers[16]=0x2398000;registers[6:8]=[0x2760100,0x27e0000]
        self.assertEqual(handler(object(),registers),(0xffffffff,event));self.assertEqual(len(trace),1)
        self.assertEqual(trace[0]['mode'],STAT_COMPONENT_MODE)

    def test_reserved_old_stat_guard_and_caller_state_are_preserved(self):
        g=Guest();original=g.remote;void=g.void_entries
        adapter=FSPathGuestAdapter(g,{STAT,0x2078568},stat_fixture_entry=0x2398000,mode=STAT_COMPONENT_MODE)
        self.assertEqual(adapter.remote.guards,{STAT,0x2078568})
        adapter.close();self.assertIs(g.remote,original);self.assertIs(g.void_entries,void)
        self.assertEqual(set(original.commands),{f'{op},{at:x},2'for op in ['Z0','z0']for at in [STAT,0x2078568]})

    def test_partial_guard_installation_unwinds(self):
        class FailedRemote(Remote):
            def command(self,text):
                result=super().command(text)
                return 'E01'if text.startswith('Z0')and len(self.commands)==2 else result
        remote=FailedRemote()
        with self.assertRaises(AssertionError):PersistentGuardRemote(remote,{STAT,0x2078568})
        self.assertEqual(len(remote.commands),3);self.assertTrue(remote.commands[-1].startswith('z0,'))

    def test_real_trace_executes_first_instruction_without_register_injection(self):
        remote=Remote(0x2398000);tap=RealStatTraceRemote(remote,0x2398000);tap.install()
        self.assertEqual(tap.command('c'),'T05');tap.close()
        self.assertEqual(remote.commands,['Z0,2398000,2','c','z0,2398000,2','s','c'])
        self.assertTrue(tap.trace[0]['no_injected_result_or_return_PC']);self.assertFalse(tap.active)

    def test_real_trace_never_consumes_old_stat_negative_stop(self):
        remote=Remote(STAT);tap=RealStatTraceRemote(remote,0x2398000);tap.install()
        self.assertEqual(tap.command('c'),'T05');self.assertEqual(tap.trace,[])
        self.assertNotIn('s',remote.commands);tap.close()
        self.assertEqual(remote.commands,['Z0,2398000,2','c','z0,2398000,2'])


if __name__=='__main__':unittest.main()
