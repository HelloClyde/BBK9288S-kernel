"""Host-only scope and placement guards for caller-owned FillBox oracle."""
import hashlib,json,tempfile,unittest,io
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from types import SimpleNamespace
from unittest.mock import patch
import test_gui_fillbox as family

class Remote:
 def __init__(self):self.mem={};self.registers=list(range(21));self.bp={family.STOP};self.writes=[]
 def read(self,a,n):return bytes(self.mem.get(a+i,0)for i in range(n))
 def write(self,a,b):self.writes.append((a,bytes(b)));self.mem.update((a+i,v)for i,v in enumerate(b))
 def regs(self):return self.registers.copy()
 def setregs(self,v):self.registers=list(v)
 def command(self,s):
  kind,at,_=s.split(',');at=int(at,16)
  if kind=='Z0':self.bp.add(at)
  elif kind=='z0':self.bp.discard(at)
  else:raise AssertionError(s)
  return 'OK'
class Adapter:
 def __init__(self,g,lookup,frame):
  r=g.remote;self.void_entries=set();self.remote=SimpleNamespace(owned={0x5550},external={family.STOP},remote=r)
  r.command('Z0,5550,2')
  self.remote.unown=lambda at:(r.command(f'z0,{at:x},2'),self.remote.owned.remove(at))
  self.remote.guards=lambda at:None
class Image:
 def __init__(self,*a):pass
 def decode(self,at):return SimpleNamespace(word=0x0200,ext=[],end=at+2)
 def trace(self,at):return {'instructions':{at:self.decode(at)}}

class FillBoxScopeTests(unittest.TestCase):
 def fixtures(self,overlap=False):
  spec={'source_sha256':hashlib.sha256(family.config.SOURCE.read_bytes()).hexdigest(),'functions':[{'name':'native_gui_FillBox','start':'0x201d29a','end':'0x201d4dc','return':'void'},{'name':'native_gui_packed2_SolidRow','start':'0x2005f00'},{'name':'native_gui_packed2_PutBox','start':'0x2005a04'},{'name':'native_gui_hw_CopyBytes','start':'0x2005332','end':'0x2005388','return':'void'}]}
  guests=[];look=[]
  for i,base in enumerate([0,0x2396000,0x2396ff8 if overlap else 0x23c8000]):
   r=Remote();symbols={f['name']:hex(base+j*16)for j,f in enumerate(spec['functions'])}
   data=bytes(0x1000);meta={'address':hex(base),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'symbols':symbols}
   guests.append(SimpleNamespace(remote=r,fillbox_inputs={'profile':spec,'module':meta if i else None}))
   look.append({f['name']:int(symbols[f['name']],0)if i else int(f['start'],0)for f in spec['functions']})
  return guests,look
 def frames(self,guests,look):
  with patch.object(family.gzip,'open',return_value=io.StringIO('{"entries": []}')),patch.object(family,'Image',Image),patch.object(family,'own_frame',return_value={}):return family.frame_contracts(guests,look)
 def test_nonoverlap_actual_metadata(self):
  guests,look=self.fixtures();self.assertEqual(len(self.frames(guests,look)),3)
 def test_unaligned_overlapping_modules_rejected(self):
  guests,look=self.fixtures(True)
  with self.assertRaisesRegex(ValueError,'static/code/heap bounds'):self.frames(guests,look)
 def test_aligned_overlap_requires_actual_process_ownership(self):
  guests,look=self.fixtures()
  main=guests[1].fillbox_inputs['module'];moved=guests[2].fillbox_inputs['module']
  main.update(bytes=0x2000,sha256=hashlib.sha256(bytes(0x2000)).hexdigest(),profile_sha256='0'*64)
  moved.update(address='0x2397000',profile_sha256='0'*64)
  moved['symbols']={n:hex(0x2397000+j*16)for j,n in enumerate(moved['symbols'])}
  look[2]={n:int(at,16)for n,at in moved['symbols'].items()}
  with self.assertRaisesRegex(ValueError,'not owned'):self.frames(guests,look)
 def test_old_restored_dependency_rejected(self):
  guests,look=self.fixtures();look[1]['native_gui_packed2_PutBox']=0x2005a04
  with self.assertRaisesRegex(AssertionError,'recovered dependency'):self.frames(guests,look)
 def test_exception_restores_ram_registers_and_only_owned_breakpoints(self):
  guests,look=self.fixtures();saved=[g.remote.regs()for g in guests]
  def fail(adapters,lookup,out):
   for g in guests:g.remote.write(0x2740100,b'changed');g.remote.setregs([99]*21)
   adapters[0].remote.external.add(0x6660);guests[0].remote.command('Z0,6660,2')
   raise RuntimeError('host fixture failure')
  with tempfile.TemporaryDirectory()as out,patch.object(family,'frame_contracts',return_value=[{}]*3),patch.object(family,'CopyGuest',Adapter),patch.object(family.direct,'exercise',side_effect=fail):
   with self.assertRaisesRegex(RuntimeError,'host fixture'):family.exercise(guests,look,out)
  for i,g in enumerate(guests):
   self.assertEqual(g.remote.regs(),saved[i]);self.assertEqual(g.remote.read(0x2740100,7),bytes(7));self.assertEqual(g.remote.bp,{family.STOP})
if __name__=='__main__':unittest.main()
