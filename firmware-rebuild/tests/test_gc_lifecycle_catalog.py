"""Narrow constructor typed-slot and boundary ownership regressions."""
from pathlib import Path
import copy,gzip,json,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from test_c_recovery import ROOT,config,STOP
from native_flow import Image
import typed_rom_callbacks as typed
class ConstructorCatalog(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.data=typed.catalog();cls.raw=config.SOURCE.read_bytes()[64:]
  with gzip.open(ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz','rt')as f:ops=json.load(f)['entries']
  cls.memory=Image(cls.raw,0x2000000,0x2000e54,0x2099016,ops)
  cls.rows=[r for r in cls.data['slots']if'gc_lifecycle_field'in r]
 def test_exact_eleven_fields_have_full_original_CFG_proof(self):
  self.assertEqual(len(self.rows),11)
  for row in self.rows:self.assertTrue(typed._GC_lifecycle_proof(self.memory,self.data,row)['complete_native_lifecycle_CFGs_verified'])
 def test_address_offset_and_unknown_resource_word_rejected(self):
  for field,value in [('address','0x217c90c'),('initialized_RAM_address','0x23801e8')]:
   row=copy.deepcopy(self.rows[0]);row[field]=value
   with self.assertRaises(ValueError):typed._GC_lifecycle_proof(self.memory,self.data,row)
 def test_changed_method_return_or_pointer_type_rejected(self):
  for change in ('parameter','return'):
   row=copy.deepcopy(self.rows[0])
   if change=='parameter':row['C_signature']['parameters'][0]='unsigned int'
   else:row['C_signature']['return']='unsigned int'
   with self.assertRaises(ValueError):typed._GC_lifecycle_proof(self.memory,self.data,row)
 def test_shortened_provider_range_rejected_even_if_profile_matches_it(self):
  row=copy.deepcopy(self.rows[0]);row['provider_end']=hex(int(row['provider_end'],0)-2)
  with self.assertRaises(ValueError):typed._GC_lifecycle_proof(self.memory,self.data,row)
 def test_changed_original_target_rejected(self):
  row=copy.deepcopy(self.rows[0]);row['original_target']=hex(int(row['original_target'],0)+2)
  with self.assertRaises(ValueError):typed._GC_lifecycle_proof(self.memory,self.data,row)

class ObserverOwnership(unittest.TestCase):
 def test_host_failure_restores_all_borrowed_RAM_ROM_regs_and_breakpoints(self):
  import tempfile
  from types import SimpleNamespace
  import test_gui_gc_lifecycle as family
  spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
  look=[{f['name']:int(f['start'],0)for f in spec['functions']}]
  look.extend({f['name']:base+i*8 for i,f in enumerate(spec['functions'])}for base in (0x2396000,0x23c9000))
  class Remote:
   def __init__(self):self.changed={};self.breakpoints={STOP};self.values=list(range(21))
   def read(self,a,n):
    raw=config.SOURCE.read_bytes()[64:]
    return bytes(self.changed.get(x,raw[x-0x2000000]if 0x2000000<=x<0x2000000+len(raw)else((x*7+0x34)&255))for x in range(a,a+n))
   def write(self,a,data):self.changed.update({a+i:b for i,b in enumerate(data)})
   def regs(self):return list(self.values)
   def setregs(self,v):self.values=list(v)
   def command(self,c):
    op,at,size=c.split(',');a=int(at,16)
    if op=='Z0':self.breakpoints.add(a)
    elif op=='z0':self.breakpoints.remove(a)
    else:raise AssertionError('No execution in host cleanup fixture')
    return 'OK'
  guests=[];before=[];fields=[r for r in typed.catalog()['slots']if r['kind']=='GAL_GC_framebuffer_initialization'and r['provider']in look[0]]
  for i in range(3):
   r=Remote();r.write(0x4823c,b'\0'*4)
   if i==1:
    for row in fields:r.write(int(row['address'],0),look[i][row['provider']].to_bytes(4,'little'))
   borrowed=look[i][family.FAMILY_FUNCTIONS[0]];r.breakpoints.add(borrowed)
   meta=None if i==0 else {'symbols':{n:hex(a)for n,a in look[i].items()}}
   guests.append(SimpleNamespace(remote=r,process=None,gc_lifecycle_inputs={'profile':spec,'module':meta,'existing_breakpoints':{STOP,borrowed}}))
   regions=[*family.RANGES,*[(int(row['address'],0),4)for row in fields]]
   before.append((r.regs(),[(a,r.read(a,n))for a,n in regions],set(r.breakpoints)))
  with tempfile.TemporaryDirectory()as out:
   with patch.object(family.LocalGuest,'run',side_effect=RuntimeError('injected host observer failure')):
    with self.assertRaisesRegex(RuntimeError,'injected host observer failure'):family.exercise(guests,look,out)
  for g,(regs,regions,bps)in zip(guests,before):
   self.assertEqual(g.remote.regs(),regs);self.assertEqual(g.remote.breakpoints,bps)
   for a,data in regions:self.assertEqual(g.remote.read(a,len(data)),data)

class OptionalConsumerInputs(unittest.TestCase):
 def test_optional_breakpoint_lease_is_not_passed_as_a_frame_artifact_input(self):
  from types import SimpleNamespace
  import tempfile
  import gui_gc_lifecycle_consumers as consumer
  class Inspected(Exception):pass
  contexts=[{'profile':object(),'module':None,'existing_breakpoints':{STOP}}for _ in range(3)]
  guests=[SimpleNamespace(remote=object(),process=None)for _ in range(3)]
  def check(proxies,lookup):
   self.assertTrue(all(set(p.fillbox_inputs)=={'profile','module'}for p in proxies))
   self.assertTrue(all(p.process is None for p in proxies),'this host-only fixture has no live VM identity')
   self.assertTrue(all(p.fillbox_inputs['profile']is c['profile']for p,c in zip(proxies,contexts)))
   raise Inspected()
  with tempfile.TemporaryDirectory()as out,patch.object(consumer,'frame_contracts',side_effect=check):
   with self.assertRaises(Inspected):consumer.run(guests,[{}]*3,contexts,out)
  self.assertTrue(all(set(c)=={'profile','module','existing_breakpoints'}for c in contexts))

if __name__=='__main__':unittest.main()
