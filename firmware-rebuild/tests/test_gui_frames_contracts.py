"""Exact frame field/CFG, old-body and module-ownership admission guards."""

from pathlib import Path

from types import SimpleNamespace

import copy,gzip,json,sys,unittest

F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F/'tools'))

from test_c_recovery import config,STOP

from native_flow import Image

from typed_rom_callbacks import catalog,validated_callback_slots,_frame_callback_proofs

from gui_frames_cases import NEW_FRAME_FUNCTIONS

from gui_frames_scope import validate_metadata as validate,validate as validate_runtime

from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases

class ExactFrameCallbacks(unittest.TestCase):

    @classmethod

    def setUpClass(cls):

        cls.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());cls.raw=config.SOURCE.read_bytes()[64:]

        with gzip.open(F/'build/system-linked/native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']

        cls.memory=Image(cls.raw,0x2000000,0x2000e54,0x2099016,op)

    def test_actual_catalog_fields_and_exact_property_signature_consumer_proofs(self):

        rows=validated_callback_slots(self.raw,0x2000000,self.spec,self.memory);self.assertEqual(set(rows),{int(r["address"],16)for r in catalog()["slots"]})

        r=rows[0x22527ec];self.assertEqual((r['provider'],r['original_target']),('native_gui_gal_BitsPerPixel','0x201900a'))

        self.assertEqual(r['C_signature'],{'return':'int','parameters':['struct T_GAL_GraphicContext *'],'variadic':False,'unspecified_parameters':False})

        self.assertEqual(r['native_consumer_proof']['initialized_RAM_address'],'0x23800e0')

        self.assertEqual(r['native_consumer_proof']['typed_field']['actual_complete_consumer_CFGs_verified'],4)

    def test_missing_wrong_RAM_or_provider_selector_is_rejected(self):

        for kind in ('missing','RAM','provider','duplicate'):

            s=copy.deepcopy(self.spec);r=next(r for r in s['ROM_provider_slots']if r['address']=='0x22527ec')

            if kind=='missing':s['ROM_provider_slots'].remove(r)

            elif kind=='RAM':r['initialized_RAM_address']='0x23800e4'

            elif kind=='provider':r['provider']='native_gui_gal_GetFgColor'

            else:s['ROM_provider_slots'].append(copy.deepcopy(r))

            with self.subTest(kind=kind),self.assertRaises(ValueError):validated_callback_slots(self.raw,0x2000000,s,self.memory)

    def test_complete_native_consumer_CFG_cannot_lose_EXT_or_field(self):

        for kind in ('EXT','field','CFG'):

            c=copy.deepcopy(catalog());r=c['frame_GAL_consumers'][0]

            if kind=='EXT':next(i for i in r['CFG_instructions']if i['address']=='0x200cf8e')['EXT']=[]

            elif kind=='field':r['actual_GAL_fields'][0]['offset']=36

            else:r['CFG_instructions'].pop()

            with self.subTest(kind=kind),self.assertRaises(ValueError):_frame_callback_proofs(self.memory,c)

    def test_capability_dispatch_requires_the_exact_bounded_seven_word_table(self):

        for kind in ('target','count','instruction'):

            c=copy.deepcopy(catalog());r=c['frame_GAL_consumers'][-1]

            if kind=='target':r['frame_capability_table']['targets'][5]='0x202509c'

            elif kind=='count':r['frame_capability_table']['count']=8

            else:next(i for i in r['CFG_instructions']if i['address']=='0x2025088')['word']='0x1038'

            with self.subTest(kind=kind),self.assertRaises(ValueError):_frame_callback_proofs(self.memory,c)

class FrameScopeAdmission(unittest.TestCase):

    def setUp(self):

        self.spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());self.modules=[None,json.loads((F/'build/system-linked/C/C-probe.json').read_text()),json.loads((F/'build/draw-moved/C-probe.json').read_text())]

        raw=[original_provider_symbols(self.spec)]+[selected_C_provider_symbols(self.spec,{**m['symbols'],**m.get('C_support',{}),**m.get('CPU_labels',{})})for m in self.modules[1:]]

        self.lookup=[expand_provider_aliases(self.spec,r)for r in raw];self.guests=[SimpleNamespace(frames_inputs={'profile':self.spec,'module':m,'breakpoints':{STOP}})for m in self.modules]

    def test_actual_per_VM_modules_and_original_metadata_are_admitted(self):self.assertTrue(validate(self.guests,self.lookup))

    def test_dedicated_metadata_still_cannot_authorize_fake_live_guests(self):
        for guest in self.guests:
            guest.frames_inputs.update(kernel=config.SOURCE,fresh_hardware_family='GUI_frames')
        self.assertTrue(validate(self.guests,self.lookup))
        with self.assertRaises(ValueError):validate_runtime(self.guests,self.lookup)
        self.guests[0].frames_inputs['fresh_hardware_family']='CPU_architectural_leaves'
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)

    def test_actual_frames_family_requires_fresh_disposed_hardware_guests(self):
        import test_runtime_gui_frames as family
        from runtime_family_guest_scope import hardware_family_disposal_required,family_input_context_attribute
        self.assertTrue(family.REQUIRED_FRESH_HARDWARE_GUESTS)
        self.assertTrue(hardware_family_disposal_required(family))
        self.assertEqual(family_input_context_attribute(family),'frames_inputs')

    def test_offline_metadata_cannot_authorize_overlapping_live_frame_guests(self):
        with self.assertRaises(ValueError):validate_runtime(self.guests,self.lookup)

    def test_each_new_body_cannot_be_an_old_factory_entry(self):

        for i in (1,2):

            for name in NEW_FRAME_FUNCTIONS:

                look=copy.deepcopy(self.lookup);look[i][name]=look[0][name]

                with self.subTest(implementation=i,name=name),self.assertRaises(ValueError):validate(self.guests,look)

    def test_missing_body_or_wrong_module_symbol_is_rejected(self):

        for name in NEW_FRAME_FUNCTIONS:

            spec=copy.deepcopy(self.spec);spec['functions']=[f for f in spec['functions']if f['name']!=name];self.guests[1].frames_inputs['profile']=spec

            with self.subTest(name=name),self.assertRaises(ValueError):validate(self.guests,self.lookup)

        self.guests[1].frames_inputs['profile']=self.spec;look=copy.deepcopy(self.lookup);look[2]['native_gui_LineTo']+=2

        with self.assertRaises(ValueError):validate(self.guests,look)

    def test_STOP_and_three_guests_and_exact_input_keys_are_required(self):

        self.guests[1].frames_inputs['breakpoints']=set()

        with self.assertRaises(ValueError):validate(self.guests,self.lookup)

        self.guests[1].frames_inputs['breakpoints']={STOP};self.guests[1].frames_inputs['fake']='unknown'

        with self.assertRaises(ValueError):validate(self.guests,self.lookup)

        with self.assertRaises(ValueError):validate(self.guests[:2],self.lookup[:2])

    def test_same_link_base_or_application_RAM_is_rejected(self):

        m=copy.deepcopy(self.modules[2]);m['address']='0x2700000';self.guests[2].frames_inputs['module']=m

        with self.assertRaises(ValueError):validate(self.guests,self.lookup)

        self.guests[2].frames_inputs['module']=self.modules[1];self.lookup[2]=self.lookup[1]

        with self.assertRaises(ValueError):validate(self.guests,self.lookup)

if __name__=='__main__':unittest.main()

