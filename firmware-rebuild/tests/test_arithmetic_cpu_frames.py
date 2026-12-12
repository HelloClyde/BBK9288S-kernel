"""Exact CPU transport templates and rejection of arithmetic C fallback."""
from pathlib import Path
import gzip,hashlib,json,re,struct,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from audit_c_stack import cpu_boundary,own_frame,integer_body_policy,soft_body_policy
from link_c_module import config
from native_flow import Image,encoded_branch

KINDS={'integer_divmod_signed_registers','integer_divmod_unsigned_registers','soft_register_frame'}

class ArithmeticCPUFrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.load_inputs(ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json',
            ROOT/'firmware-rebuild/build/system-linked/C',ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz')

    @classmethod
    def load_inputs(cls,profile,directory,opcode_map):
        spec=json.loads(profile.read_text())
        cls.functions=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')in KINDS]
        if not cls.functions:raise unittest.SkipTest('arithmetic C family not integrated')
        assert len(cls.functions)==35,'Partial arithmetic closure cannot be accepted'
        cls.raw=(directory/'C-probe.bin').read_bytes()
        metadata=json.loads((directory/'C-probe.json').read_text());cls.base=int(metadata['address'],16)
        assert metadata['profile_sha256']==hashlib.sha256(profile.read_bytes()).hexdigest()
        assert metadata['sha256']==hashlib.sha256(cls.raw).hexdigest()
        with gzip.open(opcode_map,'rt')as stream:
            cls.op=json.load(stream)['entries']
        table=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(directory/'C-probe.elf')],text=True)
        cls.sections={}
        for line in table.splitlines():
            match=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
            if match:cls.sections[match[1]]=(int(match[2],16),int(match[3],16))

    def image(self,data=None):
        raw=self.raw if data is None else data
        return Image(raw,self.base,self.base,self.base+len(raw),self.op)

    def parts(self,function):
        entry,size=self.sections['.c_'+function['name']]
        body,body_size=self.sections[function['cpu_boundary']['body_section']]
        return entry,size,body,body_size

    def test_exact_35_boundaries_frames_and_closed_C_bodies(self):
        memory=self.image()
        for function in self.functions:
            with self.subTest(function=function['name']):
                entry,size,body,body_size=self.parts(function);kind=function['cpu_boundary']['kind']
                report=cpu_boundary(memory,entry,entry+size,kind,body)
                expected=72 if kind=='soft_register_frame'else 76
                self.assertEqual(report['machine_own_frame_max_bytes'],expected)
                self.assertEqual(own_frame(memory,entry,entry+size)['machine_own_frame_max_bytes'],expected)
                policy=soft_body_policy if kind=='soft_register_frame'else integer_body_policy
                self.assertTrue(policy(memory,body,body+body_size)['C_body_closed_no_outgoing_calls'])

    def test_every_boundary_bit_and_wrong_declared_target_rejected(self):
        for function in self.functions:
            entry,size,body,body_size=self.parts(function);kind=function['cpu_boundary']['kind']
            for byte in range(size):
                for bit in range(8):
                    changed=bytearray(self.raw);changed[entry-self.base+byte]^=1<<bit
                    with self.subTest(function=function['name'],byte=byte,bit=bit):
                        with self.assertRaises(ValueError):cpu_boundary(self.image(bytes(changed)),entry,entry+size,kind,body)
            for end,target in [(entry+size,body+2),(entry+size-2,body),(entry+size+2,body)]:
                with self.assertRaises(ValueError):cpu_boundary(self.image(),entry,end,kind,target)

    def test_C_bodies_reject_calls_DIV_and_in_module_CFG_escape(self):
        div_word=next(i for i,row in enumerate(self.op)if row['disassembly'].split()[0]=='div0u')
        jp_word=next(i for i,row in enumerate(self.op)if 0x0800<=i<=0x1fff and row['disassembly'].split()[0]=='jp')
        for kind,policy in [('integer_divmod_signed_registers',integer_body_policy),('soft_register_frame',soft_body_policy)]:
            function=next(f for f in self.functions if f['cpu_boundary']['kind']==kind)
            entry,size,body,body_size=self.parts(function)
            for word in [0x1c00,div_word]:
                changed=bytearray(self.raw);struct.pack_into('<H',changed,body-self.base,word)
                with self.assertRaises(ValueError):policy(self.image(bytes(changed)),body,body+body_size)
            # Land on a real RET inside the same Image, outside this C body.
            # No outgoing CALL or external transfer can explain the rejection.
            landing=self.base+len(self.raw)
            changed=bytearray(self.raw+struct.pack('<H',0x640))
            words=encoded_branch(jp_word,(0,0),body+4,landing)
            changed[body-self.base:body-self.base+6]=struct.pack('<3H',*words)
            memory=self.image(bytes(changed));self.assertEqual(memory.decode(body).target,landing)
            self.assertEqual(memory.decode(body).base,'jp');self.assertFalse(memory.decode(body).delayed)
            with self.assertRaisesRegex(ValueError,'CFG escaped'):policy(memory,body,body+body_size)

if __name__=='__main__':unittest.main()
