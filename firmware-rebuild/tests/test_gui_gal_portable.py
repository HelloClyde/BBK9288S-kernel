"""Portable GAL host boundary controls; no QEMU or private modules."""
from pathlib import Path
import builtins,dis,gzip,importlib,inspect,json,sys,tempfile,types,unittest
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'tools'))
import test_gui_gal_drawing as front
class GALPortableTests(unittest.TestCase):
 def test_missing_or_stale_C_closure_rejected_before_guest_use(self):
  required=front.FAMILY_FUNCTIONS+front.REQUIRED_C_PROVIDERS
  native={n:0x2010000+i*16 for i,n in enumerate(required)}
  linked={n:0x2396000+i*16 for i,n in enumerate(required)}
  moved={n:0x2700000+i*16 for i,n in enumerate(required)}
  mutations=['missing','stale','duplicate']
  with tempfile.TemporaryDirectory()as temp:
   for mutation in mutations:
    table=dict(linked)
    if mutation=='missing':del table[required[-1]]
    elif mutation=='stale':table[required[-1]]=native[required[-1]]
    else:table[required[-1]]=table[required[-2]]
    with self.assertRaises(AssertionError):front.exercise([object(),object(),object()],[native,table,moved],Path(temp))
 def test_native_asset_counts_and_digest_guard(self):
  with gzip.open(P/'tests/fixtures/gui-gal-native-records.json.gz','rt')as f:asset=json.load(f)
  counts={}
  for kind,rows in asset.items():
   self.assertEqual(len(rows),front.EXPECTED_COUNTS[kind]['cases'])
   self.assertTrue(all(x.get('function')and x.get('label')and len(x['digest'])==64 for x in rows))
   for x in rows:counts[x['function']]=counts.get(x['function'],0)+1
  self.assertEqual(sum(counts.values()),4348);self.assertEqual(set(counts),set(front.FAMILY_FUNCTIONS))
  with tempfile.TemporaryDirectory()as temp:
   rows=[dict(x)for x in asset['exercise']];rows[0]['digest']='0'*64
   with self.assertRaisesRegex(AssertionError,'frozen'):front.original_records('exercise',rows,Path(temp))
   self.assertEqual(json.loads((Path(temp)/'native-record-difference.json').read_text())['index'],0)
 def test_recursive_global_dependencies_complete(self):
  for name in ['gui_gal_drawing_oracle','gui_gc_clipping_oracle','test_gui_gal_drawing']:
   module=importlib.import_module(name)
   def visit(code):
    for ins in dis.get_instructions(code):
     if ins.opname=='LOAD_GLOBAL':self.assertTrue(ins.argval in vars(module)or hasattr(builtins,ins.argval),(name,code.co_name,ins.argval))
    for const in code.co_consts:
     if isinstance(const,types.CodeType):visit(const)
   for value in vars(module).values():
    if inspect.isfunction(value)and value.__module__==name:visit(value.__code__)
   self.assertFalse(hasattr(module,'main'))
if __name__=='__main__':unittest.main(verbosity=2)
