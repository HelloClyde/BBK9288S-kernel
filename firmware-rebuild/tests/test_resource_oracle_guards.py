"""Host-only breakpoint ownership and portable business-case lock tests."""
from pathlib import Path
import ast,copy,hashlib,sys,types,unittest
from unittest.mock import patch
H=Path(__file__).resolve().parent;ROOT=H.parents[1];TOOLS=ROOT/'firmware-rebuild/tools';sys.path.insert(0,str(TOOLS))
from test_c_recovery import STACK,STOP
from test_runtime_fs_traversal import ReservedRemote
import resource_manager_gui_runtime as GUI
from resource_manager_oracle_common import ResourceGuest
ENTRY=0x2396100;OBS=0x2396200;HANDLER=0x2030000;NEG=0x206da0c

class Remote:
    def __init__(self,sequence):self.sequence=list(sequence);self.bp={STOP,NEG};self.commands=[];self.values=[0]*21
    def write(self,address,data):pass
    def read(self,address,size):return bytes(size)
    def setregs(self,v):self.values=list(v)
    def regs(self):return list(self.values)
    def command(self,text):
        self.commands.append(text)
        if text.startswith(('Z0,','z0,')):
            pc=int(text.split(',')[1],16)
            if text.startswith('Z0,'):self.bp.add(pc)
            else:
                if pc not in self.bp:return 'E02'
                self.bp.remove(pc)
            return 'OK'
        if text=='c':
            self.values[16]=self.sequence.pop(0)
            if self.values[16]==STOP:self.values[18]=STACK+4
            return 'T05'
        if text=='s':self.values[16]+=2;return 'T05'
        raise AssertionError(text)

def guest(sequence):
    raw=Remote(sequence);r=ReservedRemote(raw);r.active.add(NEG)
    return types.SimpleNamespace(remote=r,void_entries=set(),old_guard_entries={NEG},persistent_guards=True),raw



def collapse_frozen_font_setup(node):
    """Recognize only the two exact, frozen actual-font setup substitutions.

    Matching both import and statement prevents this adapter from hiding a
    changed lookup, memory range, event collection, or output expression.
    """
    pairs=[
        (ast.parse('from gui_actual_font_input import normalize as normalize_actual_font\ndata=normalize_actual_font(g,lookup[i],lookup[0],at,g.remote.read(at,size))').body,
         ast.parse('data=bytearray(g.remote.read(at,size))').body),
        (ast.parse("from gui_actual_font_input import state as actual_font_state\nvalue={'return':result,'events':events,'memory':memory,'actual_font':actual_font_state(g,lookup[i],lookup[0])}").body,
         ast.parse("value={'return':result,'events':events,'memory':memory}").body)]
    key=lambda n:ast.dump(n,include_attributes=False)
    class ExactPairs(ast.NodeTransformer):
        def generic_visit(self,current):
            current=super().generic_visit(current)
            for field,body in ast.iter_fields(current):
                if field not in ('body','orelse','finalbody')or not isinstance(body,list):continue
                replacement=[];i=0
                while i<len(body):
                    match=next(((new,old)for new,old in pairs if [key(n)for n in body[i:i+len(new)]]==[key(n)for n in new]),None)
                    if match:
                        new,old=match;replacement.extend(copy.deepcopy(old));i+=len(new)
                    else:replacement.append(body[i]);i+=1
                setattr(current,field,replacement)
            return current
    return ExactPairs().visit(node)

class Tests(unittest.TestCase):
    def test_optimizer_only_reinstalls_removed_observer(self):
        g,r=guest([OBS,HANDLER,STOP]);value,events=GUI.run_actual(g,ENTRY,[],{HANDLER:lambda r,v:(7,{'handler':True})},{OBS:lambda r,v:{'observer':True}})
        self.assertEqual(value,7);self.assertEqual(events,[{'observer':True},{'handler':True}])
        self.assertEqual(r.commands.count(f'Z0,{HANDLER:x},2'),1);self.assertEqual(r.commands.count(f'Z0,{OBS:x},2'),2)
        self.assertEqual(g.remote.active,{NEG});self.assertEqual(r.bp,{STOP,NEG})
    def test_nested_call_missing_handler_is_restored(self):
        g,r=guest([OBS,HANDLER,STOP])
        def observe(remote,v):self.assertEqual(remote.command(f'z0,{HANDLER:x},2'),'OK');return {'nested':True}
        value,_=GUI.run_actual(g,ENTRY,[],{HANDLER:lambda r,v:(11,{})},{OBS:observe})
        self.assertEqual(value,11);self.assertEqual(r.commands.count(f'Z0,{HANDLER:x},2'),2);self.assertEqual(r.bp,{STOP,NEG})
    def test_prefix_exception_cleans_owned_breakpoints(self):
        g,r=guest([OBS])
        def stop(r,v):raise LookupError('captured unsafe native prefix')
        with self.assertRaises(LookupError):GUI.run_actual(g,ENTRY,[],{HANDLER:lambda r,v:(0,{})},{OBS:stop})
        self.assertEqual(g.remote.active,{NEG});self.assertEqual(r.bp,{STOP,NEG})
    def test_old_C_guard_remains_a_hard_failure(self):
        g,r=guest([NEG])
        with self.assertRaisesRegex(AssertionError,'old recovered provider executed'):GUI.run_actual(g,ENTRY,[],{HANDLER:lambda r,v:(0,{})},{})
        self.assertEqual(g.remote.active,{NEG});self.assertEqual(r.bp,{STOP,NEG})
    def test_interface_fixture_cannot_replace_C_provider(self):
        g,r=guest([])
        with patch.object(GUI,'make_handlers',return_value=({},{})):
            with self.assertRaisesRegex(AssertionError,'fixture would replace'):
                ResourceGuest(g,{'already_recovered_formatter':0x20962b4},{'already_recovered_formatter':0x20962b4},{'functions':[]},0)
    def normalize_business(self, tree, name):
        node = copy.deepcopy(next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)))
        node = collapse_frozen_font_setup(node)
        node.name = 'exercise'
        new_guard = ast.parse('old==checked_registry_input(g,slot,name,lookup[0][name],lookup[i][name],old)', mode='eval').body
        old_guard = ast.parse('old==F.w(lookup[0][name])', mode='eval').body
        new_edit = ast.parse('i and old!=F.w(lookup[i][name])', mode='eval').body
        for item in ast.walk(node):
            if isinstance(item, ast.Assert) and ast.dump(item.test) == ast.dump(new_guard):
                item.test = copy.deepcopy(old_guard)
                item.msg = ast.parse('(hex(slot),name,old.hex())', mode='eval').body
            if isinstance(item, ast.If) and ast.dump(item.test) == ast.dump(new_edit):
                item.test = ast.Name(id='i', ctx=ast.Load())
            if isinstance(item, ast.Constant) and isinstance(item.value, str):
                item.value = item.value.replace('resource_manager_gui_runtime', 'resource_gui_runtime')
            if isinstance(item, ast.alias):
                item.name = item.name.replace('resource_manager_gui_runtime', 'resource_gui_runtime')
            if isinstance(item, ast.If) and isinstance(item.test, ast.Compare) and item.test.comparators and isinstance(item.test.comparators[0], ast.Constant) and (item.test.comparators[0].value == 'registry'):
                first_assert = next((i for i, n in enumerate(item.body) if isinstance(n, ast.Assert)))
                item.body[:first_assert] = [ast.Expr(value=ast.Constant(value='only SDK probe path adaptation'))]
        self.assertIsInstance(node.body[-1], ast.Return)
        node.body[-1] = ast.Return(value=ast.Constant(value='only result/count envelope'))
        return ast.dump(node, include_attributes=False)

    def test_portable_ordinary_business_body_AST_identical(self):
        self.assertEqual(hashlib.sha256((TOOLS/'fixtures/resource-original-ordinary.py').read_bytes()).hexdigest(),'753812bf1d834608e0cb79d638214c03d7175d2348d5b245c7fccbedfa9fb3bd')
        self.assertEqual(hashlib.sha256((TOOLS/'gui_actual_font_input.py').read_bytes()).hexdigest(),'bc7a3409f698b459044ddbd6f737243fb8609e68d31c3110ed6ab0773f6aae41')
        source=ast.parse((TOOLS/'fixtures/resource-original-ordinary.py').read_text(encoding='utf8'))
        portable=ast.parse((TOOLS/'resource_manager_cases.py').read_text(encoding='utf8'))
        self.assertEqual(self.normalize_business(source,'exercise'),self.normalize_business(portable,'exercise_cases'))

    def test_font_setup_allowance_keeps_inputs_outputs_and_cross_guest_check_strict(self):
        source=ast.parse((TOOLS/'fixtures/resource-original-ordinary.py').read_text(encoding='utf8'))
        portable=ast.parse((TOOLS/'resource_manager_cases.py').read_text(encoding='utf8'))
        expected=self.normalize_business(source,'exercise')
        for mutation in ('font_lookup','events','case_input','comparison','digest'):
            changed=copy.deepcopy(portable);done=False
            for n in ast.walk(changed):
                if mutation=='font_lookup'and isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='normalize_actual_font':
                    n.args[2]=ast.parse('lookup[1]',mode='eval').body;done=True;break
                if mutation=='events'and isinstance(n,ast.Dict)and any(isinstance(k,ast.Constant)and k.value=='actual_font'for k in n.keys):
                    n.values[next(i for i,k in enumerate(n.keys)if isinstance(k,ast.Constant)and k.value=='events')]=ast.List(elts=[],ctx=ast.Load());done=True;break
                if mutation=='case_input'and isinstance(n,ast.For)and ast.unparse(n.target)=='(user, permission)':
                    n.iter.elts[0].elts[0]=ast.Constant(value=1);done=True;break
                if mutation=='comparison'and isinstance(n,ast.If)and ast.unparse(n.test)=='values[1:] != [values[0]] * 2':
                    n.test.ops=[ast.Eq()];done=True;break
                if mutation=='digest'and isinstance(n,ast.Dict)and any(isinstance(k,ast.Constant)and k.value=='digest'for k in n.keys):
                    n.values[next(i for i,k in enumerate(n.keys)if isinstance(k,ast.Constant)and k.value=='digest')]=ast.Constant(value='ignored');done=True;break
            with self.subTest(mutation=mutation):
                self.assertTrue(done,'mutation must reach a real business statement')
                self.assertNotEqual(expected,self.normalize_business(changed,'exercise_cases'))

if __name__=='__main__':unittest.main()
