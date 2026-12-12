"""State/ownership and fail-closed placement tests for the loader frontdoor."""
from pathlib import Path
import sys,unittest,tempfile,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
sys.path.append(str(Path.cwd()/'firmware-rebuild/tools'))
import launcher_flow_oracle_common as c

class Remote:
 def __init__(self,seed):
  self.memory=bytearray([seed])*0x600000;self.ports=bytearray([0xa5,0x5a,seed]);self.values=[seed+i for i in range(21)];self.bp={c.CALLER_STOP};self.fail_at=None
 def read(self,at,n=1):
  if at==0x402d8:return bytes(self.ports[:n])
  assert 0x2260000<=at<=at+n<=0x2860000
  return bytes(self.memory[at-0x2260000:at-0x2260000+n])
 def write(self,at,data):
  if at==0x402d8:self.ports[:len(data)]=data;return
  assert 0x2260000<=at<=at+len(data)<=0x2860000
  self.memory[at-0x2260000:at-0x2260000+len(data)]=data
 def regs(self):return list(self.values)
 def setregs(self,v):self.values=list(v)
 def command(self,text):
  adding=text.startswith('Z0,');removing=text.startswith('z0,');assert adding or removing,text
  pc=int(text.split(',')[1],16)
  if adding and self.fail_at==pc:self.fail_at=None;return 'E01'
  if adding:self.bp.add(pc)
  else:self.bp.remove(pc)
  return 'OK'

class Guest:
 def __init__(self,index):self.remote=Remote(17+index);self.void_entries={0x1234};self.sentinel=object()
 def run(self,*args,**kw):raise AssertionError('caller.run must not be replaced or called')

class StateLeaseTests(unittest.TestCase):
 def build(self):
  guests=[Guest(i)for i in range(3)];spec={'source_sha256':c.SOURCE_SHA256,'functions':[{'name':'native_launcher_os_version','start':'0x2042630','end':'0x2042636','return':'unsigned'}],'bindings':{}}
  look=[{'native_launcher_os_version':at}for at in [0x2042630,0x2396000,0x23c0000]]
  for i,g in enumerate(guests):
   meta=None
   if i:
    code=bytes([i])*16;g.remote.write(look[i]['native_launcher_os_version'],code);meta={'address':hex(look[i]['native_launcher_os_version']),'bytes':16,'symbols':{'native_launcher_os_version':hex(look[i]['native_launcher_os_version'])},'sha256':hashlib.sha256(code).hexdigest()}
   g.launcher_flow_inputs={'profile':spec,'module':meta,'breakpoints':set(g.remote.bp)}
  return guests,look
 def snapshots(self,gs):return [(bytes(g.remote.memory),bytes(g.remote.ports),g.remote.regs(),set(g.remote.bp),dict(vars(g)),set(g.void_entries))for g in gs]
 def assert_restored(self,gs,saved):
  for g,(ram,ports,regs,bp,namespace,void)in zip(gs,saved):
   self.assertEqual(bytes(g.remote.memory),ram);self.assertEqual(bytes(g.remote.ports),ports);self.assertEqual(g.remote.regs(),regs);self.assertEqual(g.remote.bp,bp);self.assertEqual(set(vars(g)),set(namespace));self.assertTrue(all(vars(g)[k]is v for k,v in namespace.items()));self.assertEqual(g.void_entries,void)
 def test_success_restores_complete_app_old_STOP_RET_hardware_regs_and_context(self):
  gs,look=self.build();gs[1].remote.bp.add(0x2042630);gs[1].launcher_flow_inputs['breakpoints'].add(0x2042630);saved=self.snapshots(gs);token=c._SCOPE.set({'spec':{'sentinel':42}})
  try:
   with tempfile.TemporaryDirectory()as d:
    with c.fixture_adapters(gs,look,d)as adapters:
     self.assertIsNot(adapters[0],gs[0]);self.assertIsNot(adapters[0].remote,gs[0].remote)
     for a in adapters:
      a.remote.write(0x2700000,b'app');a.remote.write(c.CALLER_STOP,b'old-stop');a.remote.write(0x27ff020,b'old-ret');a.remote.write(c.STACK,b'stack');a.remote.write(c.STOP,b'stop');a.remote.write(c.RET,b'ret');a.remote.write(0x402d8,b'\0\0\0');a.remote.setregs([0]*21)
      self.assertEqual(a.remote.command('Z0,26ff080,2'),'OK')
     self.assertEqual(adapters[1].remote.command('z0,2042630,2'),'OK');self.assertIn(0x2042630,gs[1].remote.bp)
    receipt=json.loads((Path(d)/'state-lease-validation.json').read_text());self.assertEqual(receipt['result'],'PASS');self.assertFalse(receipt['cleanup_errors']);self.assertTrue(receipt['scope_ContextVar_restored'])
   self.assertEqual(c.SPEC['sentinel'],42);self.assert_restored(gs,saved)
  finally:c._SCOPE.reset(token)
 def test_exception_unwinds_RAM_MMIO_registers_all_owned_BP_and_namespace(self):
  gs,look=self.build();saved=self.snapshots(gs)
  with tempfile.TemporaryDirectory()as d:
   with self.assertRaisesRegex(RuntimeError,'synthetic'):
    with c.fixture_adapters(gs,look,d)as adapters:
     adapters[2].remote.write(0x27ff020,b'fail');adapters[2].remote.command('Z0,26ff100,2');adapters[2].remote.setregs([99]*21);raise RuntimeError('synthetic')
   receipt=json.loads((Path(d)/'state-lease-validation.json').read_text());self.assertEqual(receipt['result'],'INCOMPLETE_AFTER_EXCEPTION');self.assertFalse(receipt['cleanup_errors'])
  self.assert_restored(gs,saved)
 def test_rejects_default2700000_moved_before_fixture_writes(self):
  gs,look=self.build();saved=self.snapshots(gs);gs[2].launcher_flow_inputs['module']={**gs[2].launcher_flow_inputs['module'],'address':'0x2700000'}
  with self.assertRaises(AssertionError):c.caller_inputs(gs,look)
  self.assertEqual(bytes(gs[0].remote.memory),saved[0][0]);self.assertEqual(bytes(gs[1].remote.memory),saved[1][0])
 def test_rejects_lookup_alias_to_old_native_and_modified_actual_module(self):
  gs,look=self.build();look[1]['native_launcher_os_version']=0x2042630
  with self.assertRaisesRegex(AssertionError,'lookup'):c.caller_inputs(gs,look)
  gs,look=self.build();gs[2].remote.write(0x23c0000,b'bad!')
  with self.assertRaisesRegex(AssertionError,'bytes differ'):c.caller_inputs(gs,look)
 def test_constructor_partial_guard_install_failure_releases_own_BP(self):
  gs,look=self.build();g=gs[1];before=set(g.remote.bp);g.remote.fail_at=0x2222
  with self.assertRaises(AssertionError):c.FlowGuestAdapter(g,look[1],g.launcher_flow_inputs['profile'],1,[0x1111,0x2222],before)
  self.assertEqual(g.remote.bp,before)
 def test_profile_numeric_import_cannot_hide_new_C_provider_as_fixture(self):
  gs,look=self.build();gs[0].launcher_flow_inputs['profile']['imports']={'stale':'0x2042630'}
  with self.assertRaisesRegex(AssertionError,'bypasses recovered C'):c.caller_inputs(gs,look)
 def test_requires_explicit_complete_caller_breakpoint_ownership(self):
  gs,look=self.build();del gs[1].launcher_flow_inputs['breakpoints']
  with self.assertRaisesRegex(ValueError,'breakpoints'):c.caller_inputs(gs,look)

if __name__=='__main__':unittest.main()
