"""Narrow host adapter regression tests; no firmware/transport substitution."""
from pathlib import Path
import builtins,dis,gzip,importlib,inspect,json,struct,sys,tempfile,types,unittest
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/'tools'))
import launcher_home_oracle_common as c

class Remote:
 def __init__(self):self.mem={};self.writes=[];self.commands=[]
 def read(self,a,n):return bytes(self.mem.get(a+i,0)for i in range(n))
 def write(self,a,data):
  self.writes.append((a,bytes(data)))
  self.mem.update({a+i:b for i,b in enumerate(data)})
 def command(self,s):self.commands.append(s);return 'OK'
class Guest:
 def __init__(self):self.remote=Remote()
class HostAdapterTests(unittest.TestCase):
 def setUp(self):self.temp=tempfile.TemporaryDirectory();self.out=Path(self.temp.name)
 def tearDown(self):self.temp.cleanup()
 def identity(self,active=True):
  gs=[Guest()for _ in range(3)]
  lk=[{c.TypedAppEntryIdentity.PROVIDER:a}if active else{}for a in [0x205fae6,0x2396100,0x2700100]]
  obj=c.TypedAppEntryIdentity(gs,lk,self.out)
  for i,g in enumerate(gs):
   raw=obj.factory if i!=1 or not active else obj.factory[:4]+struct.pack('<I',lk[i][obj.PROVIDER])+obj.factory[8:]
   g.remote.write(obj.RECORD,raw);g.remote.writes=[]
  return obj,gs,lk
 def test_exact_actual_boundary_and_stale_reject(self):
  at=int(c.SPEC['imports']['native_launcher_backend_return_condition'],16)
  lk=[{'native_settings_GetLanguage':at},{'native_settings_GetLanguage':0x2396010},{'native_settings_GetLanguage':0x2700010}]
  self.assertEqual(c.boundary_address(lk,1,'native_launcher_backend_return_condition'),0x2396010)
  lk[1]['native_launcher_backend_return_condition']=at
  with self.assertRaisesRegex(ValueError,'stale'):c.boundary_address(lk,1,'native_launcher_backend_return_condition')
  del lk[1]['native_settings_GetLanguage']
  with self.assertRaisesRegex(ValueError,'lacks'):c.boundary_address(lk,1,'native_launcher_backend_return_condition')
 def test_phase_only_four_bytes_and_exception_restore(self):
  gs=[Guest()for _ in range(3)]
  for i,g in enumerate(gs):g.remote.write(0x22a42a0,bytes([17+i])*12);g.remote.writes=[]
  with self.assertRaisesRegex(RuntimeError,'probe'):
   with c.isolated_phase_input(gs):
    for g in gs:
     self.assertEqual(g.remote.read(0x22a42a4,4),bytes(4));g.remote.write(0x22a42a4,b'abcd')
    raise RuntimeError('probe')
  for i,g in enumerate(gs):
   self.assertEqual(g.remote.read(0x22a42a0,12),bytes([17+i])*12)
   self.assertTrue(all(a==0x22a42a4 and len(b)==4 for a,b in g.remote.writes))
 def test_linked_product_never_repaired(self):
  obj,gs,lk=self.identity();gs[1].remote.write(obj.RECORD,obj.factory);gs[1].remote.writes=[]
  with self.assertRaises(AssertionError):obj.prepare()
  self.assertEqual(gs[1].remote.writes,[])
 def test_moved_input_exact_four_bytes_and_restore(self):
  obj,gs,lk=self.identity();obj.prepare()
  self.assertEqual(gs[1].remote.writes,[])
  self.assertEqual(gs[2].remote.writes,[(obj.SLOT,struct.pack('<I',lk[2][obj.PROVIDER]))])
  obj.close();self.assertEqual(gs[2].remote.read(obj.RECORD,344),obj.factory)
  self.assertEqual(gs[2].remote.writes[-1],(obj.SLOT,obj.factory[4:8]))
 def test_wrong_target_or_other_record_byte_rejected(self):
  for offset in [4,0,8,307,343]:
   obj,gs,lk=self.identity();raw=bytearray(gs[1].remote.read(obj.RECORD,344));raw[offset]^=1;gs[1].remote.write(obj.RECORD,raw)
   with self.assertRaises(AssertionError):obj.prepare()
 def test_filter_only_proven_bit13_full_copy_and_four_byte_map(self):
  obj,gs,lk=self.identity();obj.prepare();r=gs[1].remote;mask=(1<<13)|3;rank=2;dest=obj.FILTER+rank*344
  raw=bytearray(0x2d00);off=dest-0x22a4300;raw[off:off+344]=obj.expected[1];r.write(dest,obj.expected[1])
  result=obj.canonicalize_filter_copy(r,1,'native_launcher_filter_builtin',{'access_mask':mask},[bytes(raw)],0x22a4300,'exact')
  expected=bytearray(raw);expected[off+4:off+8]=obj.factory[4:8]
  self.assertEqual(result,[bytes(expected)]);self.assertEqual(r.read(dest,344),obj.expected[1])
  for name,m in [('other',mask),('native_launcher_filter_builtin',3)]:
   self.assertEqual(obj.canonicalize_filter_copy(r,1,name,{'access_mask':m},[bytes(raw)],0x22a4300,'untouched'),[bytes(raw)])
  invalid=bytearray(obj.expected[1]);invalid[308]^=1;r.write(dest,invalid)
  with self.assertRaisesRegex(AssertionError,'complete'):obj.canonicalize_filter_copy(r,1,'native_launcher_filter_builtin',{'access_mask':mask},[bytes(raw)],0x22a4300,'bad')
  obj.close()
 def test_owned_breakpoints_cleaned_without_stop(self):
  r=Remote();p=c.ReservedRemote(r);p.command('Z0,2396100,2');p.command('Z0,2700100,2');p.command('z0,2396100,2');p.close()
  self.assertEqual(r.commands[-1],'z0,2700100,2');self.assertEqual(p.owned,set())
  with self.assertRaises(AssertionError):p.command(f'Z0,{c.STOP:x},2')
 def test_recursive_global_completeness_and_subject_metadata(self):
  for name in ['launcher_home_policy_oracle','launcher_home_scan_oracle','test_runtime_launcher_home']:
   mod=importlib.import_module(name)
   def visit(code):
    for ins in dis.get_instructions(code):
     if ins.opname=='LOAD_GLOBAL':self.assertTrue(ins.argval in mod.__dict__ or hasattr(builtins,ins.argval),(name,code.co_name,ins.argval))
    for item in code.co_consts:
     if isinstance(item,types.CodeType):visit(item)
   for value in vars(mod).values():
    if inspect.isfunction(value)and value.__module__==name:visit(value.__code__)
  import launcher_home_scan_oracle as scan
  self.assertIsInstance(scan.NEW,list);self.assertEqual(len(scan.NEW),14)
  import test_runtime_launcher_home as front
  self.assertEqual(front.EXPECTED_COUNTS['exercise'],{'cases':1310,'function_calls':1310,'intentional_differences':29})
  self.assertEqual(len(front.FAMILY_FUNCTIONS),14)
 def test_historical_byte_return256_rows_remain_explicitly_excluded(self):
  with gzip.open(HERE/'tests/fixtures/launcher-home-native-records.json.gz','rt',encoding='utf8')as stream:
   historical=json.load(stream)['scan-final']
  labels={f'kind-{kind}-enabled-256'for kind in range(11)}
  self.assertEqual(len(historical),105)
  valid=[row for row in historical if row['label']not in labels]
  omitted=c.original_records('scan-final',valid,labels)
  self.assertEqual(len(valid),94);self.assertEqual(len(omitted),11)
  self.assertEqual({row['label']for row in omitted},labels)
  with self.assertRaises(AssertionError):c.original_records('scan-final',valid,labels-{'kind-0-enabled-256'})
  with self.assertRaises(AssertionError):c.original_records('scan-final',valid[:-1],labels)

if __name__=='__main__':unittest.main(verbosity=2)
