"""Corrupt copies of actual C helper bytes, never the candidate or its source."""
from pathlib import Path
import gzip,json,struct,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from link_c_module import config
from native_flow import Image,encoded_branch
from audit_typed_API_adapters import audit_helper_transfers
from audit_c_stack import own_frame
class FormatMachineSupportTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  b=ROOT/'firmware-rebuild/build/system-linked';cls.meta=json.loads((b/'C/C-probe.json').read_text());cls.raw=(b/'C/C-probe.bin').read_bytes();cls.base=int(cls.meta['address'],16)
  cls.op=json.load(gzip.open(b/'native/opcode-map.json.gz','rt'))['entries'];cls.entry=int(cls.meta['C_support']['native_format_sprintf_words'],16);cls.target=int(cls.meta['symbols']['native_format_core'],16)
  text=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--symbols','--wide',str(b/'C/C-probe.elf')],text=True)
  row=next(line.split()for line in text.splitlines()if line.split()and line.split()[-1]=='native_format_sprintf_words');cls.end=cls.entry+int(row[2])
 def image(self,raw=None):return Image(self.raw if raw is None else raw,self.base,self.base,self.base+len(self.raw),self.op)
 def call(self):
  memory=self.image();at=self.entry
  while at<self.end:
   i=memory.decode(at)
   if i.relative and i.text.split()[0].removesuffix('.d')=='call':return i
   at=i.end
  self.fail('actual C helper has no call')
 def test_actual_helper_calls_exact_shared_core_and_balances_frame(self):
  rows=audit_helper_transfers(self.image(),self.entry,self.end,{self.target});self.assertEqual(len(rows),1)
  self.assertEqual(own_frame(self.image(),self.entry,self.end)['machine_own_frame_max_bytes'],8)
 def test_redirecting_call_to_primary_is_rejected(self):
  i=self.call();wrong=int(self.meta['symbols']['native_runtime_sprintf'],16);words=encoded_branch(i.word,i.ext,i.pc,wrong);changed=bytearray(self.raw);changed[i.address-self.base:i.end-self.base]=struct.pack('<'+'H'*len(words),*words)
  with self.assertRaisesRegex(AssertionError,'different implementation'):audit_helper_transfers(self.image(changed),self.entry,self.end,{self.target})
 def test_unproved_indirect_call_is_rejected(self):
  i=self.call();word=next(e['word']for e in self.op if e.get('assembly')=='call %r0');changed=bytearray(self.raw);struct.pack_into('<H',changed,i.address-self.base,word)
  with self.assertRaisesRegex(AssertionError,'unproved indirect transfer'):audit_helper_transfers(self.image(changed),self.entry,self.end,{self.target})
 def test_extra_saved_register_cannot_hide_unbalanced_own_frame(self):
  changed=bytearray(self.raw);self.assertEqual(struct.unpack_from('<H',changed,self.entry-self.base)[0],0x0200);struct.pack_into('<H',changed,self.entry-self.base,0x0201)
  with self.assertRaises(ValueError):own_frame(self.image(changed),self.entry,self.end)
if __name__=='__main__':unittest.main()
