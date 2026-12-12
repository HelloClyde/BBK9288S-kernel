"""Counted RSP ownership regression; old fixture is byte-exact frozen run_actual body."""
from pathlib import Path
import ast,hashlib,importlib.util,json,os,sys,types,unittest
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;TOOLS=HERE.parent/'tools'
REPO=next(root for root in HERE.parents if(root/'firmware-rebuild/tools/rsp_transport.py').is_file())
sys.path[:0]=[str(TOOLS),os.environ.get('BBK_SETTINGS_FIXTURE_TOOLS',str(TOOLS)),str(REPO/'firmware-rebuild/tools')]
path=TOOLS/'settings_gui_runtime.py';raw=path.read_text(encoding='utf8').encode('utf8')
new_line=b"                assert r.command(f'Z0,{pc:x},2')=='OK'"
old_line=b"                for target in stops:assert r.command(f'Z0,{target:x},2')=='OK'"
assert raw.count(new_line)==1
previous=raw.replace(new_line,old_line)
# These exact run_actual function bytes were checked against the frozen
# historical whole helper SHA11fc7f5b...a65a1ff. A later boundary_observers
# addition in make_handlers is outside this RSP ownership regression.
# Normalize line endings only, then pin both complete function bodies. The
# negative body remains the original rearm-all-stops bug, not a new fake helper.
def actual_body(module_bytes):
    source=module_bytes.decode('utf8');nodes=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='run_actual']
    assert len(nodes)==1
    return (ast.get_source_segment(source,nodes[0])+'\n').encode('utf8')
assert hashlib.sha256(actual_body(raw)).hexdigest()=='765038a65b61c5f1994556afbc775a65143e02d5586233be40d65c22356cc1f3','current RSP helper body changed'
assert hashlib.sha256(actual_body(previous)).hexdigest()=='fbd3914399b51da5df7b479479d3814a52b160a82e860c4d777977356a6be5a7','negative fixture differs from frozen old RSP helper body'

def load(raw,name):
    module=types.ModuleType(name);module.__file__=str(path);exec(compile(raw,str(path), 'exec'),module.__dict__);return module
old=load(previous,'old_settings_runtime');new=load(raw,'new_settings_runtime')
STOP=0x27ff040;STACK=0x27fe000;OBSERVER=0x2020000;HANDLER=0x2020010;SUBJECT=0x2020020
class Remote:
    def __init__(self,sequence,existing=None):self.counts=dict(existing or {STOP:1});self.sequence=list(sequence);self.commands=[];self.values=[0]*21
    def write(self,a,b):pass
    def regs(self):return list(self.values)
    def setregs(self,v):self.values=list(v)
    def command(self,c):
        self.commands.append(c)
        if c.startswith(('Z0,','z0,')):
            at=int(c.split(',')[1],16);value=self.counts.get(at,0)
            if c[0]=='Z':self.counts[at]=value+1;return 'OK'
            if not value:return 'E22'
            if value==1:self.counts.pop(at)
            else:self.counts[at]=value-1
            return 'OK'
        if c=='c':
            at=self.sequence.pop(0);self.values[16]=at
            if at in (STOP,STOP+32):self.values[18]+=4
            return 'T05core:01;'
        if c=='s':self.values[16]+=2;return 'T05core:01;'
        raise AssertionError(c)
class Guest:
    def __init__(self,sequence,existing=None):self.remote=Remote(sequence,existing);self.void_entries=set()
class Tests(unittest.TestCase):
    def run_simple(self,module,existing=None):
        g=Guest([OBSERVER,STOP],existing);before=dict(g.remote.counts)
        result=module.run_actual(g,SUBJECT,[],{HANDLER:lambda r,v:(0,{})},{OBSERVER:lambda r,v:{'observe':'actual-body'}})
        return g,before,result
    def test_old_helper_leaks_other_handler_breakpoint(self):
        g,before,result=self.run_simple(old)
        self.assertEqual(g.remote.counts,{**before,HANDLER:1})
    def test_fixed_helper_restores_exact_initial_multiplicities(self):
        g,before,result=self.run_simple(new)
        self.assertEqual(g.remote.counts,before)
        self.assertEqual(g.remote.commands.count(f'Z0,{HANDLER:x},2'),1)
    def test_existing_caller_breakpoints_and_return_metadata_unchanged(self):
        existing={STOP:1,OBSERVER:1,HANDLER:2,0x2701000:1}
        g,before,result=self.run_simple(new,existing)
        self.assertEqual(g.remote.counts,before)
        self.assertEqual(result[1],[{'observe':'actual-body'}])
    def test_nested_observer_call_balances_shared_breakpoint_addresses(self):
        g=Guest([OBSERVER,STOP+32,STOP]);before=dict(g.remote.counts)
        def observer(r,v):
            saved=r.regs()
            new.run_actual(g,SUBJECT+4,[],{HANDLER:lambda r,v:(0,{})},{OBSERVER:lambda r,v:{}},stop=STOP+32)
            r.setregs(saved);return {'nested':True}
        result=new.run_actual(g,SUBJECT,[],{HANDLER:lambda r,v:(0,{})},{OBSERVER:observer})
        self.assertEqual(g.remote.counts,before);self.assertEqual(result[1],[{'nested':True}])
    def test_original_provider_guard_still_rejects(self):
        forbidden=0x2001234;g=Guest([forbidden]);g.old_guard_entries={forbidden}
        # Supply only the read demanded by the unchanged diagnostic assertion.
        g.remote.read=lambda a,n:bytes(n)
        before=dict(g.remote.counts)
        with self.assertRaisesRegex(AssertionError,'old recovered provider executed'):
            new.run_actual(g,SUBJECT,[])
        self.assertEqual(g.remote.counts,before)
if __name__=='__main__':unittest.main(verbosity=2)
