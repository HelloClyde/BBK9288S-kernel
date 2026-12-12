"""Combo/Edit local adapter ownership and admission gates (no firmware execution)."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import unittest,types
from test_c_recovery import STOP
from gui_combo_edit_scope import owned_scope,RAM_RANGES
from test_gui_combo_edit import FAMILY_FUNCTIONS
class Remote:
 def __init__(self):self.data={};self.values=list(range(21));self.breakpoints={STOP,0x2601234};self.commands=[]
 def read(self,at,size):return bytes(self.data.get(at+i,(at+i)&255)for i in range(size))
 def write(self,at,data):self.data.update({at+i:v for i,v in enumerate(data)})
 def regs(self):return list(self.values)
 def setregs(self,v):self.values=list(v)
 def command(self,command):
  self.commands.append(command)
  if command.startswith('Z0,'):self.breakpoints.add(int(command.split(',')[1],16))
  if command.startswith('z0,'):self.breakpoints.remove(int(command.split(',')[1],16))
  return 'OK'
def inputs():
 console=(('native_runtime_printf',0x2096272,0x209628a),('native_runtime_fprintf',0x209628a,0x20962b4),('native_format_core',0x20962e6,0x20967cc),('native_format_emit_packet',0x20087da,0x200881e))
 spec={'functions':[{'name':n,'start':hex(0x2001000+i*16),'end':hex(0x2001008+i*16)}for i,n in enumerate(FAMILY_FUNCTIONS)]+[{'name':n,'start':hex(a),'end':hex(z)}for n,a,z in console],
       'bindings':{'native_gui_font_backend_printf':'native_runtime_printf'},'imports':{}}
 names=tuple(f['name']for f in spec['functions'])
 maps=[{f['name']:int(f['start'],16)for f in spec['functions']}]+[{n:base+i*4 for i,n in enumerate(names)}for base in [0x2396000,0x23c0000]]
 guests=[]
 for i in range(3):
  module=None if not i else {'address':hex([0,0x2396000,0x23c0000][i]),'bytes':1024,'symbols':{n:hex(a)for n,a in maps[i].items()}}
  guests.append(types.SimpleNamespace(remote=Remote(),void_entries=set(),combo_edit_inputs={'profile':spec,'module':module,'breakpoints':frozenset({STOP,0x2601234})},sentinel=object()))
 return guests,maps
class ScopeTests(unittest.TestCase):
 def test_exception_restores_all_RAM_regs_namespace_and_owned_not_borrowed_BP(self):
  gs,maps=inputs();before=[(g.remote.read(0,256),g.remote.regs(),dict(vars(g)))for g in gs]
  with self.assertRaisesRegex(RuntimeError,'fixture'):
   with owned_scope(gs,maps,FAMILY_FUNCTIONS)as local:
    for g in local:
     g.remote.write(0,b'changed');g.remote.setregs([0]*21)
     self.assertEqual(g.remote.command('Z0,2601234,2'),'OK');self.assertEqual(g.remote.command('z0,2601234,2'),'OK')
     self.assertEqual(g.remote.command('Z0,2604320,2'),'OK')
    raise RuntimeError('fixture')
  for g,(memory,registers,namespace)in zip(gs,before):
   self.assertEqual(g.remote.read(0,256),memory);self.assertEqual(g.remote.regs(),registers)
   self.assertEqual(g.remote.breakpoints,{STOP,0x2601234});self.assertEqual(vars(g),namespace)
 def test_overlap_rejected_before_adapter_executes(self):
  gs,maps=inputs();gs[1].combo_edit_inputs['module']['address']='0x2740000'
  with self.assertRaisesRegex(ValueError,'overlap'):
   with owned_scope(gs,maps,FAMILY_FUNCTIONS):self.fail('admitted overlap')
 def test_missing_provider_rejected(self):
  gs,maps=inputs();gs[0].combo_edit_inputs['profile']['functions']=[f for f in gs[0].combo_edit_inputs['profile']['functions']if f['name']!=FAMILY_FUNCTIONS[-1]]
  with self.assertRaisesRegex(ValueError,'partial'):
   with owned_scope(gs,maps,FAMILY_FUNCTIONS):self.fail('admitted partial family')
 def test_symbol_lookup_disagreement_rejected(self):
  gs,maps=inputs();maps[2][FAMILY_FUNCTIONS[0]]+=2
  with self.assertRaisesRegex(ValueError,'lookup'):
   with owned_scope(gs,maps,FAMILY_FUNCTIONS):self.fail('admitted wrong linked symbol')
 def test_caller_must_declare_existing_STOP(self):
  gs,maps=inputs();gs[0].combo_edit_inputs['breakpoints']=frozenset()
  with self.assertRaisesRegex(ValueError,'STOP'):
   with owned_scope(gs,maps,FAMILY_FUNCTIONS):self.fail('unknown ownership')
 def test_unowned_removal_cannot_touch_remote(self):
  gs,maps=inputs()
  with owned_scope(gs,maps,FAMILY_FUNCTIONS)as local:
   with self.assertRaisesRegex(AssertionError,'unowned'):
    local[0].remote.command('z0,2604320,2')
   self.assertNotIn('z0,2604320,2',gs[0].remote.commands)
if __name__=='__main__':unittest.main()
