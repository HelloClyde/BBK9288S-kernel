"""Position, consumer-CFG, actual-C-type and emitted-symbol callback guards."""
from pathlib import Path
import copy,gzip,json,struct,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from typed_callback_expected import ORDINARY_CALLBACKS_90,FRAME_GC_ADDED_12
from native_flow import Image
from typed_rom_callbacks import catalog,validated_callback_slots,validate_C_callback_contracts,rewrite_ROM_incbin,_routine
from build_system_c import config,classify_ROM_matches

class TypedROMCallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body=config.SOURCE.read_bytes()[64:];cls.data=catalog();cls.base=0x2000000
        cls.spec={'source_sha256':cls.data['source_sha256'],'functions':[], 'ROM_provider_slots':[]}
        for row in cls.data['slots']:
            cls.spec['functions'].append({'name':row['provider'],'start':row['original_target'],'end':row['provider_end'],'source':'unused.c'})
            cls.spec['ROM_provider_slots'].append({k:row[k]for k in ['address','original_target','provider','kind']})
        path=ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz'
        if not path.exists():raise unittest.SkipTest('build_system_c.py generates the qualified opcode map first')
        with gzip.open(path,'rt')as stream:cls.op=json.load(stream)['entries']
    def memory(self,body=None):return Image(self.body if body is None else body,self.base,0x2000e54,0x2099016,self.op)
    def slots(self,spec=None):return validated_callback_slots(self.body,self.base,self.spec if spec is None else spec,self.memory())

    def test_all_90_callbacks_have_real_CFG_and_offset_evidence(self):
        slots=self.slots();self.assertEqual({at:r['provider']for at,r in slots.items()},ORDINARY_CALLBACKS_90)
        self.assertEqual({kind:sum(r['table_kind']==kind for r in slots.values())for kind in ('USB_bounded_state_callback','USB_standard_request_callback','GAL_GC_framebuffer_initialization')},{'USB_bounded_state_callback':18,'USB_standard_request_callback':13,'GAL_GC_framebuffer_initialization':59})
        for at,row in slots.items():
            self.assertEqual(struct.unpack_from('<I',self.body,at-self.base)[0],int(row['original_target'],16))
            self.assertTrue(row['native_consumer_proof']['actual_native_CFG_verified'])
        usb=[r['native_consumer_proof']for r in slots.values()if r['table_kind']=='USB_bounded_state_callback']
        self.assertEqual({r['entry']for r in usb},{'0x20845aa','0x20848d2','0x20854dc','0x2084d52','0x2085c30'})
        added={0x224eb40:'native_usb_cbi_status_start',0x224eb44:'native_usb_cbi_status_wait',
            0x2252848:'native_gui_gal_FillRect',0x2252864:'native_gui_gal_DrawHLine',
            0x2252870:'native_gui_gal_DrawVLine',0x2252888:'native_gui_gal_DrawLine',
            0x225288c:'native_gui_gal_DrawRect',
            0x2252758:'native_gui_fb2_Blit',0x2252768:'native_gui_fb2_CopyBox',
            0x225285c:'native_gui_gal_CopyBox',0x2252860:'native_gui_gal_CrossBlit'}
        self.assertEqual({at:slots[at]['provider']for at in added},added)
        self.assertEqual(set(slots)-set(added),set(ORDINARY_CALLBACKS_90)-set(added))
        self.assertEqual({at:(slots[at]['provider'],int(slots[at]['native_consumer_proof']['initialized_RAM_address'],16))for at in FRAME_GC_ADDED_12},FRAME_GC_ADDED_12)

    def test_all_twelve_Frame_GC_fields_remain_mandatory_and_exact(self):
        for address in FRAME_GC_ADDED_12:
            with self.subTest(address=hex(address)):
                spec=copy.deepcopy(self.spec)
                spec['ROM_provider_slots']=[r for r in spec['ROM_provider_slots']if int(r['address'],16)!=address]
                with self.assertRaisesRegex(ValueError,'missing known active'):self.slots(spec)

    def test_copy_fields_are_exact_ROM_RAM_positions_and_missing_selection_rejects(self):
        slots=self.slots()
        expected={0x2252758:('native_gui_fb2_Blit',0x238004c),0x2252768:('native_gui_fb2_CopyBox',0x238005c),
            0x225285c:('native_gui_gal_CopyBox',0x2380150),0x2252860:('native_gui_gal_CrossBlit',0x2380154)}
        for at,(provider,ram)in expected.items():
            with self.subTest(address=hex(at)):
                self.assertEqual((slots[at]['provider'],int(slots[at]['native_consumer_proof']['initialized_RAM_address'],16)),(provider,ram))
                spec=copy.deepcopy(self.spec);spec['ROM_provider_slots']=[r for r in spec['ROM_provider_slots']if int(r['address'],16)!=at]
                with self.assertRaisesRegex(ValueError,'missing known active'):self.slots(spec)

    def test_bitmap_fields_are_exact_ROM_RAM_positions_and_missing_selection_rejects(self):
        slots=self.slots()
        expected={0x22527e8:('native_gui_gal_BytesPerPixel',0x23800dc),
            0x225284c:('native_gui_gal_PutBox',0x2380140),0x2252854:('native_gui_gal_PutBoxMask',0x2380148),
            0x2252858:('native_gui_gal_ScaleBox',0x238014c),0x225275c:('native_gui_fb2_PutBox',0x2380050),
            0x2252764:('native_gui_fb2_PutBoxMask',0x2380058)}
        for at,(provider,ram)in expected.items():
            with self.subTest(address=hex(at)):
                self.assertEqual((slots[at]['provider'],int(slots[at]['native_consumer_proof']['initialized_RAM_address'],16)),(provider,ram))
                spec=copy.deepcopy(self.spec);spec['ROM_provider_slots']=[r for r in spec['ROM_provider_slots']if int(r['address'],16)!=at]
                with self.assertRaisesRegex(ValueError,'missing known active'):self.slots(spec)

    def test_inactive_old_profile_has_no_new_pointer_provenance(self):
        spec={'source_sha256':self.data['source_sha256'],'functions':[]}
        self.assertEqual(validated_callback_slots(self.body,self.base,spec),{})

    def test_unknown_duplicate_and_missing_active_slots_are_rejected(self):
        for mutation,reason in [('unknown','unknown selected'),('duplicate','duplicate selected'),('missing','missing known active')]:
            with self.subTest(mutation=mutation):
                spec=copy.deepcopy(self.spec)
                if mutation=='unknown':spec['ROM_provider_slots'][0]['address']='0x217c90c'
                elif mutation=='duplicate':spec['ROM_provider_slots'].append(spec['ROM_provider_slots'][0])
                else:spec['ROM_provider_slots'].pop()
                with self.assertRaisesRegex(ValueError,reason):self.slots(spec)

    def test_target_provider_range_and_unrecovered_provider_are_rejected(self):
        for mutation in ['target','provider','range','unrecovered','provider_alias']:
            with self.subTest(mutation=mutation):
                spec=copy.deepcopy(self.spec)
                if mutation=='target':spec['ROM_provider_slots'][0]['original_target']='0x201920e'
                elif mutation=='provider':spec['ROM_provider_slots'][0]['provider']='different_provider'
                elif mutation=='range':spec['functions'][0]['end']='0x2000000'
                elif mutation=='provider_alias':spec['functions'][0]['name']='wrong_name_same_address'
                else:spec['functions'].pop(0)
                with self.assertRaises(ValueError):self.slots(spec)

    def test_profile_cannot_change_RAM_or_USB_table_proof_metadata(self):
        for kind,key,value in [('GAL_GC_framebuffer_initialization','initialized_RAM_address','0x2380004'),
                               ('USB_bounded_state_callback','count',99)]:
            spec=copy.deepcopy(self.spec);row=next(r for r in spec['ROM_provider_slots']if r['kind']==kind);row[key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'evidence metadata mismatch'):self.slots(spec)

    def test_original_source_and_complete_consumer_bytes_are_pinned(self):
        damaged=bytearray(self.body);damaged[0x20845b2-self.base]^=1
        with self.assertRaisesRegex(ValueError,'body hash mismatch'):
            validated_callback_slots(bytes(damaged),self.base,self.spec,self.memory(bytes(damaged)))
        # The consumer's own complete-byte pin independently rejects changes.
        with self.assertRaisesRegex(ValueError,'consumer bytes hash mismatch'):
            _routine(self.memory(bytes(damaged)),self.data['USB_consumers'][0])
        spec=copy.deepcopy(self.spec);spec['source_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'source/base mismatch'):self.slots(spec)

    def test_active_slots_require_actual_native_CFG(self):
        with self.assertRaisesRegex(ValueError,'actual native Image/CFG'):
            validated_callback_slots(self.body,self.base,self.spec)

    def test_actual_C_signature_cannot_be_erased_to_same_width(self):
        slot=next(r for r in self.data['slots']if r['provider']=='native_usb_bulk_in_start')
        with tempfile.TemporaryDirectory(prefix='callback-C-types-')as directory:
            root=Path(directory);source=root/'callback.c';source.write_text('unsigned native_usb_bulk_in_start(void){return 0;}\n')
            spec={'functions':[{'name':slot['provider'],'source':str(source)}]}
            with self.assertRaisesRegex(ValueError,'actual C provider signature differs'):
                validate_C_callback_contracts(spec,{int(slot['address'],16):slot},root,root/'AST')

    def test_incbin_rewrite_emits_actual_symbols_and_preserves_other_bytes(self):
        slots=self.slots();first=min(slots)-self.base;last=max(slots)-self.base+4
        names={at:row['provider']for at,row in slots.items()}
        lines,references=rewrite_ROM_incbin(f'.incbin "original-body.bin", {first}, {last-first}',names,self.base)
        self.assertEqual(len(references),90)
        self.assertEqual({int(r['address'],16)for r in references},set(slots))
        values={row['provider']:0x2396000+4*i for i,row in enumerate(slots.values())}
        emitted=bytearray()
        for line in lines:
            if line.startswith('.long '):emitted+=struct.pack('<I',values[line.split()[1]])
            else:
                _,offset,length=line.split(',');offset,length=int(offset),int(length);emitted+=self.body[offset:offset+length]
        expected=bytearray(self.body[first:last])
        for at,row in slots.items():struct.pack_into('<I',expected,at-self.base-first,values[row['provider']])
        self.assertEqual(emitted,expected)
        with self.assertRaisesRegex(ValueError,'crosses original incbin'):
            rewrite_ROM_incbin(f'.incbin "original-body.bin", {first}, 2',names,self.base)

    def test_same_value_resource_literals_cannot_gain_pointer_provenance(self):
        slots=self.slots();literal=0x217c90c
        self.assertNotIn(literal,slots)
        value=struct.unpack_from('<I',self.body,literal-self.base)[0]
        self.assertEqual(value,0x20384c0)
        pointers,unclassified=classify_ROM_matches(self.body,self.base,0x2000e54,0x2099016,{value:0x2396000},slots)
        self.assertNotIn(hex(literal),{r['address']for r in pointers})
        self.assertIn(hex(literal),{r['address']for r in unclassified})
        self.assertTrue(all(r['action']=='left_unchanged'for r in unclassified))

if __name__=='__main__':unittest.main()
