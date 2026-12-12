"""Baseline ABI, corrupt-input refusal and real assembler/linker output checks."""
from pathlib import Path
import copy,gzip,hashlib,json,struct,sys,unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from c33_assembly import normalize
from rebuild_native import build,validate_profile,profile_symbols
import config

class InstructionSpellingTests(unittest.TestCase):
    def test_disassembler_byte_displacement_is_assembler_halfwords(self):
        self.assertEqual(normalize('call -200'),'call -100')
        self.assertEqual(normalize('jrne.d 48'),'jrne.d 24')
        self.assertEqual(normalize('jp 254'),'jp 127')
        self.assertEqual(normalize('call.d %r4'),'call.d %r4')
        self.assertEqual(normalize('jp %r15'),'jp %r15')
        self.assertIsNone(normalize('call 3'))

    def test_unknown_words_do_not_become_claimed_source(self):
        self.assertIsNone(normalize('.word 0xffff'))
        self.assertIsNone(normalize('???'))
        self.assertEqual(normalize('ext 0x1149'),'ext 0x1149')

@unittest.skipUnless(config.SOURCE.is_file(),'requires the pinned original private input')
class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image=config.SOURCE.read_bytes()
        cls.profile_path=ROOT/'firmware-rebuild/profiles/9288s-20060802.json'
        cls.profile=json.loads(cls.profile_path.read_text(encoding='utf-8'))
        cls.out=ROOT/'firmware-rebuild/build/baseline'

    def test_pinned_input_and_all_named_entries(self):
        names=validate_profile(self.image,self.profile)
        self.assertEqual(names['native_time_setup'],0x206b0fa)
        self.assertEqual(names['native_resource_manager'],0x206e018)
        self.assertEqual(len(self.profile['registry']['records']),19)

    def test_adjacent_time_and_manager_misrouting_is_rejected(self):
        profile=copy.deepcopy(self.profile)
        profile['registry']['records'][16]['entry']='0x206e018'
        with self.assertRaisesRegex(ValueError,'entry mismatch'):validate_profile(self.image,profile)

    def test_caption_and_index_are_part_of_the_registry_contract(self):
        for field,value in (('caption','资源管理'),('index',15)):
            profile=copy.deepcopy(self.profile);profile['registry']['records'][16][field]=value
            with self.assertRaises(ValueError):validate_profile(self.image,profile)

    def test_duplicate_registry_alias_is_rejected(self):
        profile=copy.deepcopy(self.profile)
        profile['registry']['records'][16]['symbol']='native_resource_manager'
        with self.assertRaises(ValueError):validate_profile(self.image,profile)

    def test_window_overlap_and_odd_function_address_are_rejected(self):
        profile=copy.deepcopy(self.profile);profile['candidate_instruction_end']='0x021e7600'
        with self.assertRaises(ValueError):validate_profile(self.image,profile)
        profile=copy.deepcopy(self.profile);profile['symbols']['native_home_proc']='0x02040103'
        with self.assertRaises(ValueError):validate_profile(self.image,profile)

    def test_duplicate_or_wrong_export_is_rejected(self):
        profile=copy.deepcopy(self.profile)
        profile['pointer_slots'].append(profile['pointer_slots'][0])
        with self.assertRaises(ValueError):validate_profile(self.image,profile)
        profile=copy.deepcopy(self.profile)
        profile['pointer_slots'][-1]['symbol']='native_resource_manager'
        with self.assertRaises(ValueError):validate_profile(self.image,profile)

    def test_corrupt_or_different_firmware_is_rejected(self):
        for at in (0,20,24,64+0x46a0,len(self.image)-2):
            corrupt=bytearray(self.image);corrupt[at]^=1
            with self.assertRaises(ValueError):validate_profile(bytes(corrupt),self.profile)

    def test_source_directory_cannot_be_used_as_build_output(self):
        with self.assertRaisesRegex(ValueError,'must not contain an input'):
            build(config.SOURCE,self.profile_path,config.TOOLCHAIN,config.QEMU,ROOT)

    def test_linked_ELF_body_and_new_KNL_header_match_original(self):
        if not(self.out/'rebuild-validation.json').is_file():self.skipTest('run rebuild_native.py first')
        result=json.loads((self.out/'rebuild-validation.json').read_text())
        rebuilt=(self.out/'kernel-9288s-native-rebuilt.bin').read_bytes()
        self.assertEqual(rebuilt,self.image)
        self.assertEqual((self.out/'rebuilt-body.bin').read_bytes(),self.image[64:])
        self.assertTrue(result['body_from_linked_ELF'])
        self.assertTrue(result['KNL_header_length_and_checksum_rebuilt'])
        self.assertEqual(result['extension_reservation_bytes'],0)
        self.assertEqual(result['new_hooks'],0)
        self.assertFalse(result['new_reset_trampoline'])
        self.assertEqual(result['output_sha256'],hashlib.sha256(self.image).hexdigest())

    def test_C_registry_uses_named_relocations_and_size_assertions(self):
        if not(self.out/'native_registry.c').is_file():self.skipTest('run rebuild_native.py first')
        source=(self.out/'native_registry.c').read_text()
        self.assertIn('.entry=native_time_setup,',source)
        self.assertIn('.entry=native_resource_manager,',source)
        self.assertNotIn('.entry=0x',source)
        self.assertIn('"native_registry.h"',source)
        names=profile_symbols(self.profile)
        self.assertEqual(names['native_time_setup'],0x206b0fa)

    def test_all_machine_words_have_assembler_or_explicit_preservation(self):
        path=self.out/'opcode-map.json.gz'
        if not path.exists():self.skipTest('run rebuild_native.py first')
        with gzip.open(path,'rt',encoding='utf-8')as f:m=json.load(f)
        self.assertTrue(m['summary']['all_65536_encodings_byte_exact'])
        self.assertEqual(len(m['entries']),65536)
        self.assertEqual((self.out/'opcode-probe.bin').read_bytes(),struct.pack('<65536H',*range(65536)))
        for word,entry in enumerate(m['entries']):
            self.assertEqual(entry['word'],word)
            self.assertTrue(entry['assembly']is not None or entry['fallback']is not None)

if __name__=='__main__':unittest.main()
