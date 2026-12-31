"""Regressions for native code/data boundaries, branch bits and ABI exports."""
from pathlib import Path
import copy,gzip,json,re,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import source_tree
from native_flow import Image,encoded_branch,displacement
from rebuild_subsystems import validate_spec,build
import config

class BranchEncodingTests(unittest.TestCase):
    def test_negative_and_positive_width_boundaries_preserve_ignored_ext_bits(self):
        for n,deltas in [(0,[-256,-2,0,2,254]),(1,[-2097152,-258,256,2097150]),
                         (2,[-2147483648,-2097154,2097152,2147483646])]:
            for delta in deltas:
                for keep in range(8):
                    ext=()if n==0 else(0,)if n==1 else(keep,0)
                    words=encoded_branch(0x1d00,ext,0x2001000,0x2001000+delta)
                    actual_ext=tuple(w&8191 for w in words[:-1])
                    self.assertEqual(displacement(words[-1],actual_ext),delta)
                    if n==2:self.assertEqual(actual_ext[0]&7,keep)
        for delta in [-258,256,1]:
            with self.assertRaises(ValueError):encoded_branch(0x1d00,(),0,delta)

@unittest.skipUnless(config.SOURCE.is_file(),'requires pinned original private input')
class NativeSubsystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image=config.SOURCE.read_bytes();cls.body=cls.image[64:]
        cls.profile=json.loads((ROOT/'firmware-rebuild/profiles/9288s-20060802.json').read_text(encoding='utf-8'))
        cls.spec=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
        cls.out=ROOT/'firmware-rebuild/build/subsystems'
        if not(cls.out/'subsystems-validation.json').is_file():
            raise unittest.SkipTest('run rebuild_subsystems.py to enable modular-image checks')
        with gzip.open(cls.out/'opcode-map.json.gz','rt',encoding='utf-8')as f:cls.opcodes=json.load(f)['entries']
        cls.memory=Image(cls.body,0x2000000,0x2000e54,0x209a000,cls.opcodes)
        cls.memory.code_end=int(cls.spec['executable_end'],16)

    def test_all_three_API_tables_match_and_null_GUI_slots_stay_null(self):
        names=validate_spec(self.image,self.profile,self.spec)
        self.assertEqual(sum(t['count']for t in self.spec['api_tables']),557)
        gui=next(t for t in self.spec['api_tables']if t['id']=='gui')
        self.assertEqual([int(e['offset'],16)for e in gui['entries']if not int(e['address'],16)],
                         [0x1c0,0x538,0x53c,0x580,0x614])
        self.assertEqual(names['native_gui_SendMessage'],0x2038024)
        self.assertEqual(names['native_gui_GetActiveWindow'],0x202fdd6)
        self.assertEqual(names['native_time_setup'],0x206b0fa)

    def test_wrong_API_address_offset_and_missing_code_root_are_rejected(self):
        for change in ['address','offset','symbol']:
            spec=copy.deepcopy(self.spec);entry=spec['api_tables'][0]['entries'][0]
            entry[change]='missing_root'if change=='symbol'else'0x2'
            with self.assertRaises(ValueError):validate_spec(self.image,self.profile,spec)

    def test_code_address_constructor_is_unsigned_not_a_negative_pointer(self):
        ins=self.memory.decode(0x205faa4);r={15:0};self.memory.constant_step(ins,r)
        self.assertEqual(r[4],0x205f73a)
        found=self.memory.trace(0x206df7a)
        self.assertIn(0x206da0c,found['callback_candidates'])
        self.assertFalse(self.memory.inside(0x2099534),'string data must not become a callback')

    def test_every_recovered_branch_preserves_original_bits_and_target(self):
        with gzip.open(self.out/'procedures.json.gz','rt',encoding='utf-8')as f:procedures=json.load(f)
        seen=set()
        for p in procedures.values():seen.update(int(a,16)for a in p['instructions'])
        count=0
        for address in seen:
            ins=self.memory.decode(address)
            if ins.relative:
                words=encoded_branch(ins.word,ins.ext,ins.pc,ins.target)
                raw=self.body[address-0x2000000:ins.end-0x2000000]
                self.assertEqual(struct.pack('<'+'H'*len(words),*words),raw);count+=1
        self.assertGreater(count,20000)

    def test_switch_tables_have_guards_and_are_never_reachable_code(self):
        tables=json.loads((self.out/'switch-tables.json').read_text())
        with gzip.open(self.out/'procedures.json.gz','rt',encoding='utf-8')as f:procedures=json.load(f)
        instructions={int(a,16)for p in procedures.values()for a in p['instructions']}
        self.assertGreaterEqual(len(tables),23)
        for table in tables:
            recovered=self.memory.switch_table(self.memory.decode(table['jump']))
            self.assertEqual(recovered,table)
            self.assertTrue(all(self.memory.inside(a)for a in table['targets']))
            self.assertFalse(instructions.intersection(range(table['address'],table['address']+table['count']*4,2)))
        table=tables[0];bad=bytearray(self.body)
        struct.pack_into('<I',bad,table['address']-0x2000000,0x2099534)
        memory=Image(bad,0x2000000,0x2000e54,0x209a000,self.opcodes);memory.code_end=self.memory.code_end
        self.assertIsNone(memory.switch_table(memory.decode(table['jump'])))

    def test_fragment_coverage_and_six_real_objects_produce_original(self):
        report=json.loads((self.out/'subsystems-validation.json').read_text(encoding='utf-8'))
        sections=json.loads((self.out/'module-sections.json').read_text())
        self.assertEqual(sections[0]['start'],0x2000e54);self.assertEqual(sections[-1]['end'],0x209a000)
        self.assertTrue(all(a['end']==b['start']for a,b in zip(sections,sections[1:])))
        self.assertEqual(set(s['owner']for s in sections),set(self.spec['modules'])|{'shared','unclassified'})
        for module in self.spec['modules']:
            self.assertGreater((self.out/(module+'.o')).stat().st_size,100)
            self.assertFalse(report['modules'][module]['C_implementation_recovered'])
        self.assertEqual((self.out/'kernel-9288s-subsystems-rebuilt.bin').read_bytes(),self.image)
        self.assertEqual(report['new_hooks'],0);self.assertEqual(report['new_extension_bytes'],0)

    def test_declared_ABI_functions_have_real_linked_bindings(self):
        header=(source_tree.sources(ROOT/'firmware-rebuild/src').file('native_subsystems.h')).read_text()
        self.assertIn('#include "native_fs_format_contract.h"',header)
        header+='\n'+(source_tree.sources(ROOT/'firmware-rebuild/src').file('native_fs_format_contract.h')).read_text()
        self.assertIn('int native_fs_format(',header)
        names=re.findall(r'\b(native_(?:gui|ros|fs)_\w+)\s*\(',header)
        linked=json.loads((self.out/'kernel-9288s-subsystems-rebuilt.json').read_text())['symbols']
        for name in names:self.assertIn(name,linked)
        self.assertTrue((self.out/'abi_checks.o').exists(),'C33 must compile all struct size/offset assertions')

    def test_build_output_cannot_overwrite_its_source(self):
        with self.assertRaisesRegex(ValueError,'must not contain an input'):build(ROOT)

if __name__=='__main__':unittest.main()
