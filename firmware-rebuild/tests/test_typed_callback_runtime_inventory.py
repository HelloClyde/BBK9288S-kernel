"""Dynamic callback/RAM/vector census and strict runtime preflight guards."""
from pathlib import Path
import copy,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from verify_typed_callbacks_runtime import runtime_inventory

class TypedCallbackRuntimeInventoryTests(unittest.TestCase):
    def fixture(self):
        normal={'provider':'normal','original_target':'0x2001000','native_consumer_proof':{'initialized_RAM_address':'0x2380010'}}
        usb={'provider':'usb','original_target':'0x2002000','native_consumer_proof':{'table':'0x224e994'}}
        irq={'interrupt_provider':'irq','original_target':'0x2003000','ordinary_CALL_ABI':False,'vector_number':25,'hardware_role':'HSDMA channel3'}
        slots={0x225271c:normal,0x224e994:usb,0x2000064:irq,0x2000400:{'original_target':'0x2004000','table_kind':'unrecovered_API'}}
        spec={'functions':[{'start':row['original_target']}for row in [normal,usb,irq]],
            'ROM_provider_slots':[{'address':'0x225271c','provider':'normal','original_target':'0x2001000','initialized_RAM_address':'0x2380010'},
                {'address':'0x224e994','provider':'usb','original_target':'0x2002000'}],
            'ROM_interrupt_vector_slots':[{'address':'0x2000064','provider':'irq','original_target':'0x2003000'}]}
        metadata={'symbols':{'normal':'0x2396000','usb':'0x2396020','irq':'0x2396040'}}
        receipt={'ROM_pointer_slots_validated':4,'typed_ROM_callback_slots':2,'typed_ROM_interrupt_vector_slots':1,
            'ROM_pointer_provenance':[{'address':hex(at),**row}for at,row in slots.items()if at!=0x2000400]}
        return spec,metadata,receipt,slots
    def test_counts_derive_from_positions_and_types(self):
        result=runtime_inventory(*self.fixture())
        self.assertEqual(result['typed_positions'],4)
        self.assertEqual(len(result['ordinary_callbacks']),2);self.assertEqual(len(result['initialized_RAM_fields']),1)
        self.assertEqual(len(result['IRQ_vectors']),1);self.assertFalse(result['IRQ_vectors'][0]['entry_invoked_by_this_tool'])
        self.assertFalse(result['IRQ_vectors'][0]['ordinary_CALL_ABI'])
    def test_stale_counts_selectors_and_provenance_rejected(self):
        for mutation in ['total','ordinary','IRQcount','duplicate','missing','selector','RAM']:
            spec,metadata,receipt,slots=self.fixture()
            if mutation=='total':receipt['ROM_pointer_slots_validated']=5
            elif mutation=='ordinary':receipt['typed_ROM_callback_slots']=22
            elif mutation=='IRQcount':receipt['typed_ROM_interrupt_vector_slots']=0
            elif mutation=='duplicate':receipt['ROM_pointer_provenance'].append(copy.deepcopy(receipt['ROM_pointer_provenance'][0]))
            elif mutation=='missing':receipt['ROM_pointer_provenance'].pop()
            elif mutation=='selector':spec['ROM_provider_slots'][0]['provider']='other'
            else:spec['ROM_provider_slots'][0]['initialized_RAM_address']='0x2380014'
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):runtime_inventory(spec,metadata,receipt,slots)
    def test_hardware_vector_cannot_be_reclassified_as_normal_CALL(self):
        spec,metadata,receipt,slots=self.fixture();slots[0x2000064]['ordinary_CALL_ABI']=True
        receipt['ROM_pointer_provenance']=[{'address':hex(at),**row}for at,row in slots.items()if at!=0x2000400]
        with self.assertRaisesRegex(AssertionError,'IRQ vector cannot'):runtime_inventory(spec,metadata,receipt,slots)
    def builtin_fixture(self):
        spec,metadata,receipt,slots=self.fixture()
        signature={'return':'int','parameters':['int'],'variadic':False,'unspecified_parameters':False}
        app={'builtin_app_provider':'app','original_target':'0x205fae6','original_symbol':'native_system_settings',
            'registry_index':13,'PFUN_C_signature':signature}
        slots[0x21e875c]=app;spec['functions'].append({'start':'0x205fae6'})
        spec['ROM_builtin_app_slots']=[{'address':'0x21e875c','provider':'app','original_target':'0x205fae6',
            'original_symbol':'native_system_settings','registry_index':13}]
        metadata['symbols'].update(app='0x2396060',native_system_settings='0x2396060')
        receipt['ROM_pointer_slots_validated']=5;receipt['typed_ROM_builtin_app_slots']=1
        receipt['ROM_pointer_provenance'].append({'address':'0x21e875c',**app})
        return spec,metadata,receipt,slots
    def test_AppEntry_is_separate_typed_storage_not_an_extra_invocation(self):
        result=runtime_inventory(*self.builtin_fixture())
        self.assertEqual(result['typed_positions'],5)
        self.assertEqual(len(result['ordinary_callbacks']),2)
        self.assertEqual(len(result['IRQ_vectors']),1)
        self.assertEqual(len(result['builtin_app_entries']),1)
        self.assertFalse(result['builtin_app_entries'][0]['entry_invoked_by_this_tool'])
    def test_AppEntry_count_identity_alias_type_and_overlapping_class_rejected(self):
        for mutation in ['count','selector','alias','signature','overlap']:
            spec,metadata,receipt,slots=self.builtin_fixture()
            if mutation=='count':receipt['typed_ROM_builtin_app_slots']=0
            elif mutation=='selector':spec['ROM_builtin_app_slots'][0]['registry_index']=14
            elif mutation=='alias':metadata['symbols']['native_system_settings']='0x205fae6'
            elif mutation=='signature':slots[0x21e875c]['PFUN_C_signature']['return']='unsigned int'
            else:slots[0x21e875c]['provider']='app'
            receipt['ROM_pointer_provenance']=[{'address':hex(at),**row}for at,row in slots.items()if at!=0x2000400]
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):runtime_inventory(spec,metadata,receipt,slots)

if __name__=='__main__':unittest.main()
