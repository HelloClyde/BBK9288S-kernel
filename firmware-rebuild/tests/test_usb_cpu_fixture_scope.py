"""Host boundary tests. These do not stand in for any real CPU HALT case."""
import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'tools'))
import test_runtime_usb_cpu as m
class Remote:
 def __init__(self):
  self.memory={};self.active={m.STOP,0x27ff0ee};self.watches={(0x27c1000,16)};self._usb_task_watch_ranges=[(0x27c1000,16)];self.operations=[];self.fail_verify=False
 def read(self,a,n):
  if self.fail_verify and a==0x40140 and n==128:self.fail_verify=False;raise RuntimeError('injected readback failure')
  return bytes(self.memory.get(a+i,0)for i in range(n))
 def write(self,a,data):
  self.operations.append(('write',a,bytes(data)))
  for i,v in enumerate(data):
   at=a+i
   if at==0x40166:continue
   if at in(0x40285,0x402a9):self.memory[at]=self.memory.get(at,0)&~v
   elif at==0x40164:
    self.memory[at]=v&1
    if v&2:
     count=self.memory.get(0x40165,0);self.memory[0x40166]=count
     if not count:self.memory[0x40285]=self.memory.get(0x40285,0)|2
   else:self.memory[at]=v
 def command(self,text):
  self.operations.append(('command',text));kind,*rest=text.split(',')
  if kind in['Z0','z0','Z4','z4']:
   key=int(rest[0],16)if kind.endswith('0')else(int(rest[0],16),int(rest[1],16));target=self.active if kind.endswith('0')else self.watches
   if kind[0]=='Z':target.add(key)
   elif key not in target:return'E22'
   else:target.remove(key)
  return'OK'
def guest():return SimpleNamespace(remote=Remote(),process=SimpleNamespace(args=['-cpu',m.REQUIRES_QEMU_ARGS[1]]),void_entries={12,34})
def snapshot(g):
 r=g.remote;return {'regions':[r.read(a,n)for a,n in m._REGIONS],'BPs':set(r.active),'watches':set(r.watches),'remote':id(r),'void_identity':id(g.void_entries),'void_values':set(g.void_entries),'namespace_identity':id(r._usb_task_watch_ranges),'namespace':list(r._usb_task_watch_ranges),'instance_command':r.__dict__.get('command'),'instance_write':r.__dict__.get('write')}
def disturb(g):
 r=g.remote;assert r.command(f'z0,{m.STOP:x},2')=='OK';assert r.command('Z0,27ff0aa,2')=='OK';assert r.command('Z4,1000000,100')=='OK';r._usb_task_watch_ranges=[(0x1000000,256)]
 r.write(0x40165,b'\xff');r.write(0x40164,b'\x02');r.memory[0x40285]=2;r.write(0x1000000,b'\xaa');r.write(0x20000d4,b'abcd');g.void_entries.add(99)
class ScopeTests(unittest.TestCase):
 def rsp(self,raw,chunk=1,regs=()):
  class Wire:
   def __init__(self):self.raw=raw;self.pending=b'';self.sent=[];self.sock=SimpleNamespace(sendall=self.sent.append);self.values=iter(regs)
   def recv_exact(self,size):
    while len(self.pending)<size:
     data=self.raw[:chunk];self.raw=self.raw[chunk:]
     if not data:raise RuntimeError('wire disconnected')
     self.pending+=data
    out=self.pending[:size];self.pending=self.pending[size:];return out
   def read(self,a,n):return b'\x80\0'
   def regs(self):return next(self.values)
  return Wire()
 def packet(self,p):return b'+$'+p+b'#'+f'{sum(p)&255:02x}'.encode()
 def test_RSP_fragmented_and_concatenated_packets(self):
  for chunk in[1,2,7,4096]:
   with self.subTest(chunk=chunk):
    tail=self.packet(b'OK');r=self.rsp(self.packet(b'T02thread:01;')+tail,chunk)
    self.assertEqual(m._debug_pause_continue(r),'T02thread:01;');self.assertEqual(r.sent,[b'$c#63',b'\x03',b'+']);self.assertEqual(r.pending+r.raw,tail)
 def test_RSP_bad_ACK_checksum_and_disconnect_rejected(self):
  for raw,error in [(b'-',AssertionError),(b'+$T02#00',AssertionError),(b'',RuntimeError)]:
   with self.subTest(raw=raw):
    with self.assertRaises(error):m._debug_pause_continue(self.rsp(raw))
 def test_RSP_unexpected_breakpoint_stop_rejected(self):
  with self.assertRaisesRegex(AssertionError,'unexpected stop'):m._debug_pause_continue(self.rsp(self.packet(b'T05thread:01;')))
 def test_non_HALT_opcode_rejected_before_continue(self):
  r=self.rsp(b'');r.read=lambda a,n:b'\x40\x06'
  with self.assertRaisesRegex(AssertionError,'actual HALT'):m.observe_real_HALT_wait(r,[0]*21)
  self.assertEqual(r.sent,[])
 def test_progress_without_timer_rejected(self):
  before=[0]*21;before[16]=0x2084d32;after=list(before);after[16]+=2;unexpected=list(after);unexpected[16]+=2
  r=self.rsp(self.packet(b'T02')*2,4096,[after,unexpected])
  with self.assertRaisesRegex(AssertionError,'progressed without'):m.observe_real_HALT_wait(r,before)
 def test_existing_BP_watch_namespace_and_bound_method(self):
  gs=[guest()for _ in range(3)];r=gs[0].remote;bound=r.command
  def prior(text):return bound(text)
  r.command=prior;before=[snapshot(g)for g in gs]
  with m.hardware_scope(gs)as evidence:
   for g in gs:disturb(g)
  self.assertEqual(before,[snapshot(g)for g in gs]);self.assertIs(r.command,prior);self.assertEqual(len(evidence),3);self.assertTrue(all(x['W1C']for x in evidence))
 def test_body_exception_restores_all_three_guests(self):
  gs=[guest()for _ in range(3)];before=[snapshot(g)for g in gs]
  with self.assertRaisesRegex(ValueError,'body failure'):
   with m.hardware_scope(gs):
    for g in gs:disturb(g)
    raise ValueError('body failure')
  self.assertEqual(before,[snapshot(g)for g in gs])
 def test_one_readback_error_does_not_skip_other_guests(self):
  gs=[guest()for _ in range(3)];before=[snapshot(g)for g in gs]
  with self.assertRaisesRegex(ExceptionGroup,'all guests attempted'):
   with m.hardware_scope(gs):
    for g in gs:disturb(g)
    gs[2].remote.fail_verify=True
  self.assertEqual(before,[snapshot(g)for g in gs])
 def test_pending_is_rejected_before_mutation(self):
  gs=[guest()for _ in range(3)];gs[2].remote.memory[0x40285]=2;before=[snapshot(g)for g in gs]
  with self.assertRaisesRegex(AssertionError,'quiescent'):
   with m.hardware_scope(gs):self.fail('invalid pending accepted')
  self.assertEqual(before,[snapshot(g)for g in gs]);self.assertTrue(all(not g.remote.operations for g in gs))
 def test_running_timer_is_rejected_before_mutation(self):
  gs=[guest()for _ in range(3)];gs[0].remote.memory[0x40164]=1;before=[snapshot(g)for g in gs]
  with self.assertRaisesRegex(AssertionError,'stopped timer'):
   with m.hardware_scope(gs):self.fail('running timer accepted')
  self.assertEqual(before,[snapshot(g)for g in gs])
 def test_wrong_QEMU_option_is_rejected_before_mutation(self):
  gs=[guest()for _ in range(3)];gs[1].process.args=['-cpu','c33l05,exit-on-halt=on'];before=[snapshot(g)for g in gs]
  with self.assertRaisesRegex(AssertionError,'exit-on-halt=off'):
   with m.hardware_scope(gs):self.fail('wrong QEMU accepted')
  self.assertEqual(before,[snapshot(g)for g in gs]);self.assertTrue(all(not g.remote.operations for g in gs))
 def test_stale_provider_lookup_rejected(self):
  gs=[guest()for _ in range(3)];look=[{n:0x2000000+i*2 for i,n in enumerate(m.REQUIRED_C_PROVIDERS)}for _ in range(3)]
  with self.assertRaises(AssertionError):m.exercise(gs,look,Path(tempfile.gettempdir())/'CPU3-negative-unused')
  self.assertTrue(all(not g.remote.operations for g in gs))
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ScopeTests));(HERE/'host-scope-validation.json').write_text(json.dumps({'result':'PASS'if result.wasSuccessful()else'FAIL','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'real_CPU_tests_substituted':False},indent=2)+'\n');sys.exit(not result.wasSuccessful())
