"""Real soft legacy edges qualify; unrelated/unsafe overflow never does."""
from pathlib import Path
import copy,gzip,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from build_system_c import LegacySoftCallRetention,legacy_soft_retention,SOFT_LEGACY_RANGES
from link_c_module import config
from native_flow import Image,encoded_branch

class LegacySoftBranchRetentionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
        if not any(f.get('cpu_boundary',{}).get('kind')=='soft_register_frame'for f in cls.spec['functions']):
            raise unittest.SkipTest('soft family not integrated')
        cls.directory=ROOT/'firmware-rebuild/build/system-linked/C'
        cls.module=json.loads((cls.directory/'C-probe.json').read_text())
        with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as stream:cls.op=json.load(stream)['entries']
        cls.raw=config.SOURCE.read_bytes()[64:]

    def native(self,changes=()):
        raw=bytearray(self.raw)
        for at,words in changes:struct.pack_into('<'+'H'*len(words),raw,at-0x2000000,*words)
        result=Image(bytes(raw),0x2000000,0x2000e54,0x209a000,self.op);result.code_end=0x2099016
        return result

    def guard(self,native=None,spec=None):
        return legacy_soft_retention(spec or self.spec,native or self.native(),self.directory,self.module,self.op)

    def test_all_actual_overflows_are_exactly_the_12_legacy_CFG_calls(self):
        native=self.native();guard=self.guard(native);dest={int(f['start'],16):int(self.module['symbols'][f['name']],16)for f in self.spec['functions']}
        retained=[];at=native.start
        while at<native.code_end:
            try:ins=native.decode(at)
            except ValueError:at+=2;continue
            if ins.relative and ins.target in dest:
                try:encoded_branch(ins.word,ins.ext,ins.pc,dest[ins.target])
                except ValueError as error:
                    self.assertEqual(str(error),'native branch width overflow')
                    retained.append(guard.retain(ins))
            at=ins.end
        expected=[0x209888c+12*i for i in range(6)]+[0x209891a+12*i for i in range(6)]
        self.assertEqual([int(r['address'],16)for r in retained],expected)
        for r in retained:
            self.assertTrue(r['source_in_actual_native_CFG']and r['source_and_target_C_bodies_audited_closed'])
            self.assertFalse(r['counts_as_relocated_C_edge'])
            at=int(r['address'],16);self.assertEqual(r['original_bytes'],self.raw[at-0x2000000:at-0x2000000+2].hex())
        self.assertEqual(len(guard.audits),14)

    def test_unrecovered_external_caller_cannot_use_exception(self):
        # A short call from just outside the restored family into its first
        # entry is a genuine overflow shape, not permission to skip a caller.
        at,target=0x2098010,0x20980ae
        self.assertFalse(any(int(f['start'],16)<=at<int(f['end'],16)for f in self.spec['functions']))
        words=encoded_branch(0x1c00,(),at,target);native=self.native([(at,words)]);ins=native.decode(at)
        with self.assertRaisesRegex(ValueError,'source is outside'):
            self.guard(native).retain(ins)

    def test_dead_original_owned_bytes_are_not_a_CFG_call(self):
        start,target,shared_ret=0x209888c,0x20988d4,0x20988d2
        # Verifier fixture only: an unconditional jump bypasses a call-shaped
        # old word. A slab-only owner check would incorrectly approve it.
        native=self.native([(start,encoded_branch(0x1e00,(),start,shared_ret)),
            (start+2,encoded_branch(0x1c00,(),start+2,target))])
        self.assertNotIn(start+2,native.trace(start)['instructions'])
        with self.assertRaisesRegex(ValueError,'not in its owner native CFG'):
            self.guard(native).retain(native.decode(start+2))

    def test_wrong_target_width_delay_and_noncall_rejected(self):
        for word,ext in [(0x1c00,(0,)),(0x1d00,()),(0x1e00,())]:
            start,target=0x209888c,0x20988d4;pc=start+2*len(ext)
            native=self.native([(start,encoded_branch(word,ext,pc,target))])
            with self.subTest(word=word,EXT=ext),self.assertRaisesRegex(ValueError,'no-EXT short CALL'):
                self.guard(native).retain(native.decode(start))
        for start,target in [(0x209888c,0x20988d6),(0x2098f00,0x2098f8e)]:
            native=self.native([(start,encoded_branch(0x1c00,(),start,target))])
            with self.subTest(target=target),self.assertRaisesRegex(ValueError,'not an exact recovered soft entry'):
                self.guard(native).retain(native.decode(start))

    def test_partial_or_rebound_family_metadata_rejected(self):
        for field in ['remove','start','end','kind','body','body_section']:
            spec=copy.deepcopy(self.spec);f=next(f for f in spec['functions']if f['name']=='native_soft_double_neg')
            if field=='remove':spec['functions'].remove(f)
            elif field in ['start','end']:f[field]=hex(int(f[field],16)+2)
            else:f['cpu_boundary'][field]='wrong'
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'complete 31-entry'):
                self.guard(spec=spec).retain(self.native().decode(0x209888c))

    def test_actual_source_and_target_C_body_call_DIV_and_section_escape_rejected(self):
        div_word=next(i for i,row in enumerate(self.op)if row['disassembly'].split()[0]=='div0u')
        for owner,mutation in [(owner,mutation)for owner in [0x209888c,0x20988d4]
                for mutation in ['native_call','hardware_DIV','section_escape']]:
            native=self.native();g=self.guard(native);f=g.by_start[owner]
            body,size=g.sections['.c_body_'+f['name']];raw=bytearray(g.C_memory.body)
            if mutation=='hardware_DIV':
                struct.pack_into('<H',raw,body-g.C_memory.base,div_word)
            else:
                if mutation=='native_call':target=0x20988d4;opcode=0x1c00
                else:
                    other,other_size=g.sections['.c_body_native_soft_float_neg']
                    flow=g.C_memory.trace(other)
                    target=next(at for at,i in flow['instructions'].items()if i.base=='ret');opcode=0x1e00
                words=encoded_branch(opcode,(0,0),body+4,target)
                struct.pack_into('<3H',raw,body-g.C_memory.base,*words)
            corrupted=Image(bytes(raw),g.C_memory.base,g.C_memory.start,g.C_memory.end,self.op)
            bad=LegacySoftCallRetention(self.spec,native,corrupted,g.sections,self.module)
            with self.subTest(owner=hex(owner),mutation=mutation),self.assertRaises(ValueError):
                bad.retain(native.decode(0x209888c))

if __name__=='__main__':unittest.main()
