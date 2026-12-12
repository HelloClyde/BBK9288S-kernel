"""Host-only source/scene and caller-observer ownership regression checks."""
from pathlib import Path
import ast,json,tempfile,unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from types import SimpleNamespace
from unittest.mock import patch
import test_gui_bitmap as family
from gui_bitmap_trace import BitmapRemote,NEW

class Remote:
 def __init__(self):self.mem={};self.registers=list(range(21));self.bp={family.STOP,0x7770}
 def read(self,a,n):return bytes(self.mem.get(a+i,0)for i in range(n))
 def write(self,a,b):self.mem.update((a+i,v)for i,v in enumerate(b))
 def regs(self):return self.registers.copy()
 def setregs(self,v):self.registers=list(v)
 def command(self,s):
  kind,at,_=s.split(',');at=int(at,16)
  if kind=='Z0':self.bp.add(at)
  elif kind=='z0':self.bp.remove(at)
  else:raise AssertionError(s)
  return 'OK'
class Adapter:
 def __init__(self,g,lookup,frame,prior=()):
  r=g.remote;self.void_entries=set();r.command('Z0,5550,2');self.remote=SimpleNamespace(owned={0x5550},external={family.STOP},remote=r)
  self.remote.unown=lambda at:(r.command(f'z0,{at:x},2'),self.remote.owned.remove(at));self.remote.guards=lambda at:None

class BitmapOracleScopeTests(unittest.TestCase):
 def test_every_original_case_and_scene_AST_preserved(self):
  fixture=json.loads((Path(__file__).parent/'fixtures/gui-bitmap-case-AST.json').read_text())
  for key,module in [('scale',family.scale),('pixels',family.pixels)]:
   tree=ast.parse(Path(module.__file__).read_text());ex=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='exercise');case=next(n for n in ex.body if isinstance(n,ast.FunctionDef)and n.name=='case');scenes=[n for n in ex.body if(isinstance(n,ast.For)and any(isinstance(x,ast.Call)and isinstance(x.func,ast.Name)and x.func.id=='case'for x in ast.walk(n)))or(isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='case')]
   self.assertEqual(ast.dump(case,include_attributes=False),fixture[key]['case']);self.assertEqual([ast.dump(n,include_attributes=False)for n in scenes],fixture[key]['scenes'])
  self.assertEqual(len(fixture['pixels']['scenes']),8,'two explicit normal API cases must not disappear')
 def lookup(self):
  names=list(NEW)+['native_gui_button_DrawContent','native_gui_packed2_SolidRow','native_gui_packed2_PutBox','native_gui_packed2_BlitRow','native_gui_packed2_CopyRow','native_gui_hw_CopyBytes','native_gui_FillBox','native_gui_gal_GetFgColor','native_gui_gal_SetFgColor','native_gui_gal_SetClipping','native_gui_gal_FillRect','native_gui_gc_FillRect','native_gui_fb2_DrawHLine']
  return {name:0x2396000+i*16 for i,name in enumerate(names)}
 def test_constructor_failure_cleans_observers(self):
  r=Remote();look=self.lookup();del look['native_gui_button_DrawContent']
  with self.assertRaises(KeyError):BitmapRemote(r,look,{})
  self.assertEqual(r.bp,{family.STOP,0x7770})
 def test_borrowed_existing_breakpoint_survives_cleanup(self):
  r=Remote();look=self.lookup();old=look[NEW[0]];r.bp.add(old);a=BitmapRemote(r,look,{},r.bp)
  for at in tuple(a.owned):a.unown(at)
  self.assertEqual(r.bp,{family.STOP,0x7770,old})
 def test_host_exception_restores_ram_regs_and_stop(self):
  functions=[{'name':n,'return':r}for n,(_,_,r)in zip(NEW,family.NATIVE)];gs=[SimpleNamespace(remote=Remote(),bitmap_inputs={'profile':{'functions':functions},'module':None})for _ in range(3)];before=[(g.remote.regs(),set(g.remote.bp))for g in gs];look=[{n:0x2000000+i*32 for i,n in enumerate((*NEW,'native_gui_hw_CopyBytes'))}for _ in range(3)]
  def fail(adapters,lookup,out):
   for g in gs:g.remote.write(0x2740100,b'changed');g.remote.setregs([99]*21)
   raise RuntimeError('controlled host failure')
  with tempfile.TemporaryDirectory()as out,patch.object(family,'actual_frames',return_value=[{}]*3),patch.object(family,'BitmapGuest',Adapter),patch.object(family.scale,'exercise',side_effect=fail):
   with self.assertRaisesRegex(RuntimeError,'controlled host'):family.exercise(gs,look,out)
  for g,(regs,bp)in zip(gs,before):self.assertEqual(g.remote.regs(),regs);self.assertEqual(g.remote.bp,bp);self.assertEqual(g.remote.read(0x2740100,7),bytes(7))
 def test_wrong_original_entry_contract_rejected(self):
  functions=[{'name':n,'start':hex(a),'end':hex(b),'return':r}for n,(a,b,r)in zip(NEW,family.NATIVE)];functions[0]['start']='0x201d4de';g=SimpleNamespace(bitmap_inputs={'profile':{'functions':functions},'module':None},remote=Remote())
  with self.assertRaisesRegex(AssertionError,'entry/range/type'):family.actual_frames([g,g,g],[{}, {}, {}])
if __name__=='__main__':unittest.main()
