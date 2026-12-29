"""Host guards for the explicit GUI font-provider migration."""
import ast,copy,importlib.util,json,sys,types,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
TOOLS=Path(__file__).resolve().parents[1]/'tools';sys.path.insert(0,str(TOOLS))
import gui_actual_font_input as A
import settings_gui_fixture as F

class Memory:
 def __init__(self):self.data={}
 def write(self,a,b):self.data.update((a+i,v)for i,v in enumerate(b))
 def read(self,a,n):return bytes(self.data.get(a+i,0)for i in range(n))

class Tests(unittest.TestCase):
 def setUp(self):
  self.spec=json.loads((TOOLS.parent/'profiles/system-c-recovery-9288s.json').read_text())
  self.lookup={f['name']:int(f['start'],16)for f in self.spec['functions']}
  self.g=types.SimpleNamespace(text_rendering_inputs={'profile':self.spec,'module':None,'breakpoints':{0x27ff040}})
 def test_factory_contract(self):
  _,rows=A.contract(self.g,self.lookup)
  self.assertEqual(len(rows),32)
  self.assertEqual(len({r['address'] for r in rows}),32)
  self.assertEqual(sum(r['provider']=='native_gui_font_GB2312Matches' for r in rows),1)
 def test_context_required(self):
  with self.assertRaisesRegex(ValueError,'caller must'):A.contract(types.SimpleNamespace(),self.lookup)
 def test_provider_required(self):
  del self.lookup['native_gui_CreateLogFont']
  with self.assertRaisesRegex(ValueError,'incomplete'):A.contract(self.g,self.lookup)
 def test_precise_provider_identity(self):
  self.lookup['native_gui_CreateLogFont']+=2
  with self.assertRaisesRegex(ValueError,'identity'):A.contract(self.g,self.lookup)
 def test_exact_matcher_fields_required(self):
  self.spec['ROM_font_lifecycle_slots'].pop()
  with self.assertRaisesRegex(ValueError,'exact Font29'):A.contract(self.g,self.lookup)
 def test_new_nine_word_fields_exact(self):
  _,rows=A.contract(self.g,self.lookup)
  expected={base+offset for base in (0x2380394,0x23803c4,0x23803f4)for offset in (36,40,44)}
  actual={int(row['initialized_RAM_address'],16)for row in rows if int(row['initialized_RAM_address'],16)in expected}
  self.assertEqual(actual,expected)
 def test_word_RAM_field_cannot_be_reclassified(self):
  row=next(row for row in self.spec['ROM_font_operation_slots']if row['initialized_RAM_address']=='0x23803b8')
  row['initialized_RAM_address']='0x23803bc'
  with self.assertRaisesRegex(ValueError,'selector differs'):A.contract(self.g,self.lookup)
 def test_component_GC_has_real_bitmap_methods_and_private_pixels(self):
  r=Memory();self.g.remote=r
  fields=[(F.GC+offset,name)for offset,name in [(108,'native_gui_fb2_DrawPixel'),(144,'native_gui_fb2_PutBox'),(152,'native_gui_fb2_PutBoxMask')]]
  self.g.actual_font_fields=fields.copy();r.write(F.GC,bytes(168))
  for at,name in fields:r.write(at,A.W(self.lookup[name]))
  gc=A.allocate_component_gc(self.g,self.lookup,F,[F.GC,111,80,1],F.DATA)
  self.assertEqual(A.U(r,F.DATA),gc)
  self.assertEqual(r.read(gc,32),A.W(111,80,160,240,1,2,40,9600))
  self.assertEqual(A.U(r,gc+68),A.COMPAT_PIXELS)
  self.assertNotEqual(A.U(r,gc+68),A.FRONT)
  for at,name in fields:self.assertEqual(A.U(r,gc+at-F.GC),self.lookup[name])
 def test_actual_console_symbol_binding_and_old_import_are_required(self):
  # Console2 is now recovered. Reject a wrong real endpoint or a regression
  # to the old numeric import, rather than forbidding its actual C provider.
  for mutation in ('symbol','binding','old_import'):
   with self.subTest(mutation=mutation):
    spec=copy.deepcopy(self.spec);lookup=dict(self.lookup)
    if mutation=='symbol':lookup['native_runtime_printf']+=2
    elif mutation=='binding':spec['bindings']['native_gui_font_backend_printf']='native_runtime_fprintf'
    else:spec['imports']['native_gui_font_backend_printf']='0x2096272'
    guest=types.SimpleNamespace(text_rendering_inputs={'profile':spec,'module':None,'breakpoints':{0x27ff040}})
    with self.assertRaisesRegex(ValueError,'console'):A.contract(guest,lookup)
 def test_frontdoors_export_actual_font_providers(self):
  for name in ('test_runtime_system_settings','test_runtime_resource_manager','test_runtime_time_settings'):
   module=__import__(name)
   self.assertTrue(set(A.REQUIRED)<=set(module.REQUIRED_C_PROVIDERS),name)
 def test_Time_GUI_IE_input_preserves_strict_PSR_guard(self):
  gui=ast.parse((TOOLS/'time_settings_cases_gui.py').read_text())
  cls=next(n for n in gui.body if isinstance(n,ast.ClassDef)and n.name=='TimeGuiGuest')
  self.assertTrue(any(isinstance(n,ast.Assign)and isinstance(n.value,ast.Constant)and n.value.value==16 and any(isinstance(t,ast.Attribute)and t.attr=='initial_PSR'for t in n.targets)for n in ast.walk(cls)))
  text=(TOOLS/'time_settings_oracle_common.py').read_text()
  self.assertIn('after[17] & ~79 == before[17] & ~79',text)
  self.assertIn("getattr(self, 'initial_PSR', 0)",text)
 def test_exception_scope_restores_new_RAM_FSerror_remote_identity(self):
  class Trace:
   def __init__(self,remote,lookup,frame,prior=()):
    self.remote=remote;self.frame=frame;self.retired=[];self.dmas=[];self.raw_normalizations=[];self.real_entries=[];self.external=set(prior);self.owned=set();self.positive={}
   def __getattr__(self,n):return getattr(self.remote,n)
   def add(self,at):self.owned.add(at)
   def unown(self,at):self.owned.discard(at)
  guests=[];remotes=[]
  for _ in range(3):
   g=types.SimpleNamespace(text_rendering_inputs=self.g.text_rendering_inputs,remote=Memory());guests.append(g);remotes.append(g.remote)
   g.remote.write(0x2308aa0,A.W(71));g.remote.write(A.ARENA,b'caller')
  with tempfile.TemporaryDirectory()as folder:
   with patch('test_gui_fillbox.frame_contracts',return_value=[{}]*3),patch('gui_bitmap_trace.BitmapRemote',Trace):
    with self.assertRaisesRegex(RuntimeError,'body failure'):
     with A.input_scope(guests,[self.lookup]*3,folder):
      for g in guests:g.remote.write(0x2308aa0,A.W(16));g.remote.write(A.ARENA,b'changed')
      raise RuntimeError('body failure')
   report=json.loads((Path(folder)/'actual-font-input-and-packed-lifetimes.json').read_text())
   self.assertEqual(report['result'],'FAILED_BODY_CLEANED')
  for g,r in zip(guests,remotes):
   self.assertIs(g.remote,r);self.assertEqual(r.read(0x2308aa0,4),A.W(71));self.assertEqual(r.read(A.ARENA,6),b'caller')
 def test_no_old_font_or_recovered_raster_handlers(self):
  prohibited={0x20265bc,0x202660a,0x2039ed6,0x2027574,0x201d29a,0x202773a,0x201d4dc}
  for name in ('settings_gui_runtime.py','resource_manager_gui_runtime.py','time_settings_gui_runtime.py'):
   tree=ast.parse((TOOLS/name).read_text())
   make=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='make_handlers')
   # Addresses in explanatory code are harmless; literal handler keys are not.
   keys=[]
   for node in ast.walk(make):
    if isinstance(node,ast.Dict):keys.extend(k.value for k in node.keys if isinstance(k,ast.Constant)and isinstance(k.value,int))
    if isinstance(node,ast.Subscript)and isinstance(node.value,ast.Name)and node.value.id=='handlers'and isinstance(node.slice,ast.Constant):keys.append(node.slice.value)
   self.assertFalse(prohibited.intersection(keys),name)
 def test_Init_exception_restores_caller_allocator_READY_errno(self):
  r=Memory();self.g.remote=r
  heap=A.W(0x2730100,0x2753f00,0x2730200,0x2753ee0,3);r.write(0x231a790,heap)
  storage=self.spec['fixed_RAM_objects']['native_boot_ram_storage']
  self.assertEqual(storage,dict(address='0x2391878',bytes=128))
  ready=int(storage['address'],16)+16
  self.assertEqual(ready,0x2391888)
  r.write(ready,A.W(0x12345678));r.write(0x2268278,A.W(91))
  _,rows=A.contract(self.g,self.lookup)
  for row in rows:r.write(0x2252aa0+int(row['initialized_RAM_address'],16)-0x2380394,A.W(int(row['original_target'],16)))
  def invoke(g,pc,args,handlers=None):
   if pc==self.lookup['native_heap_init']:r.write(0x231a790,A.W(*range(5)));return 0,[]
   self.assertEqual(pc,self.lookup['native_gui_font_InitRawFonts']);raise RuntimeError('actual Init failure')
  with self.assertRaisesRegex(RuntimeError,'actual Init failure'):A.initialize(self.g,self.lookup,F,invoke)
  self.assertEqual(r.read(0x231a790,20),heap);self.assertEqual(r.read(ready,4),A.W(0x12345678));self.assertEqual(r.read(0x2268278,4),A.W(91))
 def test_live_heap_overlap_rejected_before_any_registry_write(self):
  r=Memory();self.g.remote=r;r.write(0x231a790,A.W(A.ARENA-16,A.ARENA+32,0,0,1));r.write(A.ARENA,b'live allocation')
  def forbidden(*args):self.fail('guest execution before rejected overlap')
  with self.assertRaisesRegex(ValueError,'overlaps the live'):A.initialize(self.g,self.lookup,F,forbidden)
  self.assertEqual(r.read(A.ARENA,15),b'live allocation');self.assertEqual(r.read(0x2380394,4),bytes(4))

if __name__=='__main__':unittest.main()
