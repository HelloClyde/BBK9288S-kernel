"""Guard the batch C linker, relocated API and explicit incomplete ledger."""
from pathlib import Path
import gzip,hashlib,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import source_tree
from typed_callback_expected import ORDINARY_CALLBACKS_90,GUI_LIFECYCLE_12,GAL_TRANSFER_15,IAL_EVENT_13
from native_flow import Image
from build_system_c import immediate_value,validated_ROM_pointer_slots,classify_ROM_matches
from test_system_c import validate_candidate,additional_GUI_batches
from audit_c_stack import own_frame,cpu_boundary
from link_c_module import validate_provider_imports
import config

class SystemCLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=ROOT/'firmware-rebuild/build/system-linked'
        path=cls.out/'system-C-build-validation.json'
        if not path.exists():raise unittest.SkipTest('run build_system_c.py first')
        cls.report=json.loads(path.read_text());cls.original=config.SOURCE.read_bytes();cls.binary=(cls.out/'kernel-system-C.bin').read_bytes()
        cls.symbols={n:int(a,16)for n,a in json.loads((cls.out/'kernel-system-C.json').read_text())['symbols'].items()}
        cls.spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
        with gzip.open(cls.out/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
        cls.native_memory=Image(cls.original[64:],0x2000000,0x2000e54,0x2099016,op)

    def test_native_bytes_change_only_at_audited_references(self):
        allowed={}
        for patch in self.report['relocations']:
            start=int(patch['address'],16)-0x2000000+64
            for at in range(start,start+patch['bytes']):allowed[at]=True
        self.assertEqual(self.binary[:20],self.original[:20]);self.assertEqual(self.binary[32:64],self.original[32:64])
        for at in range(64,len(self.original)):
            if self.original[at]!=self.binary[at]:self.assertIn(at,allowed)
        self.assertEqual(self.report['new_entry_trampolines'],0)
        self.assertTrue(self.report['old_implementations_retained']);self.assertFalse(self.report['whole_system_C_complete'])

    def test_ROM_relocations_require_exact_typed_slot_provenance(self):
        api=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
        slots=validated_ROM_pointer_slots(self.original[64:],0x2000000,self.spec,api,self.native_memory)
        self.assertEqual({key:len(self.spec.get(key,[]))for key in ('ROM_provider_slots','ROM_interrupt_vector_slots','ROM_builtin_app_slots','ROM_font_operation_slots','ROM_font_lifecycle_slots','ROM_gui_lifecycle_slots','ROM_gui_event_slots')},
            {'ROM_provider_slots':90,'ROM_interrupt_vector_slots':2,'ROM_builtin_app_slots':3,'ROM_font_operation_slots':29,'ROM_font_lifecycle_slots':2,'ROM_gui_lifecycle_slots':12,'ROM_gui_event_slots':13})
        # 562 fixed API/CRTL positions, 90 GAL/USB fields, 29 font-operation
        # fields, 2 charset-identity fields, 2 vectors, 3 builtin PFUN fields,
        # 12 VBF/IAL and 13 event fields with fixed ROM/RAM identities.
        self.assertEqual(len(slots),713)
        self.assertEqual({at:r['provider']for at,r in slots.items()if r['table_kind']in ('USB_bounded_state_callback','USB_standard_request_callback','GAL_GC_framebuffer_initialization')},ORDINARY_CALLBACKS_90)
        self.assertEqual({at:(r['provider'],int(r['native_consumer_proof']['initialized_RAM_address'],16))
            for at,r in slots.items()if r['table_kind']in ('VBF_operation_initialization','IAL_operation_initialization')},GUI_LIFECYCLE_12)
        self.assertEqual({at:(r['provider'],int(r['native_consumer_proof']['initialized_RAM_address'],16))
            for at,r in slots.items()if r['table_kind']=='IAL_event_operation_initialization'},IAL_EVENT_13)
        self.assertEqual({at:(slots[at]['provider'],int(slots[at]['native_consumer_proof']['initialized_RAM_address'],16))
            for at in GAL_TRANSFER_15},GAL_TRANSFER_15)
        font_fields={
            0x2252b48:'native_gui_text_RawCharWidth',0x2252b4c:'native_gui_text_RawStringWidth',
            0x2252b50:'native_gui_text_RawWidth',0x2252b54:'native_gui_text_RawWidth',
            0x2252b58:'native_gui_text_RawHeight',0x2252b5c:'native_gui_text_RawSize',
            0x2252b60:'native_gui_text_RawHeight',0x2252b64:'native_gui_text_RawDescent',
            0x2252b68:'native_gui_text_RawBitmapSize',0x2252b6c:'native_gui_text_RawMaxBitmapSize',
            0x2252b70:'native_gui_text_RawBitmap',0x2252ab4:'native_gui_text_ISOCharLength',
            0x2252ab8:'native_gui_text_ISOCharOffset',0x2252abc:'native_gui_text_ISOCharCount',
            0x2252ae4:'native_gui_text_GB2312CharLength',0x2252ae8:'native_gui_text_GB2312CharOffset',
            0x2252aec:'native_gui_text_DBCSCharCount',0x2252b14:'native_gui_text_GBKCharLength',
            0x2252b18:'native_gui_text_GBKCharOffset',0x2252b1c:'native_gui_text_DBCSCharCount'}
        font_fields.update({
            0x2252ac4:'native_gui_text_ISOSubstring',0x2252ac8:'native_gui_text_ISONextWord',0x2252acc:'native_gui_text_ISOPosition',
            0x2252af4:'native_gui_text_GB2312Substring',0x2252af8:'native_gui_text_DBCSNextWord',0x2252afc:'native_gui_text_GB2312Position',
            0x2252b24:'native_gui_text_GBKSubstring',0x2252b28:'native_gui_text_DBCSNextWord',0x2252b2c:'native_gui_text_GBKPosition'})
        self.assertEqual({at:row['provider']for at,row in slots.items()if row['table_kind']in ('Font_operation_initialization','Charset_operation_initialization')},font_fields)
        self.assertEqual({at:row['provider']for at,row in slots.items()if row['table_kind']=='Charset_identity_initialization'},
            {0x2252ac0:'native_gui_font_ISOMatches',0x2252b20:'native_gui_font_GBKMatches'})
        recorded={int(p['address'],16):p for p in self.report['ROM_pointer_provenance']}
        actual={int(p['address'],16)for p in self.report['relocations']if p['kind']=='ROM_pointer'}
        recovered={int(f['start'],16)for f in self.spec['functions']}
        expected={at for at,pointer in slots.items()if int(pointer['original_target'],16)in recovered}
        self.assertEqual(set(recorded),actual);self.assertEqual(actual,expected)
        self.assertEqual(len(actual),476) # Prior 445 + 28 callback fields + 3 public API fields
        added_API={0x2000734:'native_gui_FillBoxWithBitmap',0x20007a0:'native_gui_font_SetDefaultCharset',
            0x20007b4:'native_gui_CreateLogFont',0x20007b8:'native_gui_CreateLogFontIndirect',
            0x20007bc:'native_gui_DestroyLogFont',0x200081c:'native_gui_DrawTextEx',0x2000868:'native_gui_SetHdcFont',
            0x200032c:'native_gui_InitGUI',0x2000330:'native_gui_TerminateGUI',
            0x20007a4:'native_gui_GetSysCharWidth',0x20007ac:'native_gui_GetSysCharHeight',
            0x20009d0:'native_gui_event_AlarmValue'}
        owners={int(f['start'],16):f['name']for f in self.spec['functions']}
        self.assertEqual({at:owners[int(recorded[at]['original_target'],16)]for at in added_API},added_API)
        self.assertEqual(self.report['ROM_pointer_slots_validated'],len(slots))
        for at,pointer in recorded.items():
            self.assertEqual({k:pointer[k]for k in slots[at]},slots[at])
        damaged=bytearray(self.original[64:]);damaged[min(slots)-0x2000000]^=1
        with self.assertRaises(ValueError):validated_ROM_pointer_slots(damaged,0x2000000,self.spec,api,self.native_memory)
        callbacks={at:row for at,row in slots.items()if 'provider'in row}
        self.assertEqual(len(callbacks),146) # 90 GAL/USB + 29 font + 2 charset + 12 VBF/IAL + 13 event fields
        self.assertEqual({kind:sum(r['table_kind']==kind for r in recorded.values())for kind in
            ('USB_hardware_interrupt_vector','CRTL','fs_API','gui_API','ros_API','builtin_AppEntry_PFUN','USB_bounded_state_callback','USB_standard_request_callback','GAL_GC_framebuffer_initialization','Charset_operation_initialization','Font_operation_initialization','Charset_identity_initialization','VBF_operation_initialization','IAL_operation_initialization','IAL_event_operation_initialization')},
            {'USB_hardware_interrupt_vector':2,'CRTL':5,'fs_API':30,'gui_API':233,'ros_API':57,'builtin_AppEntry_PFUN':3,'USB_bounded_state_callback':18,'USB_standard_request_callback':13,'GAL_GC_framebuffer_initialization':59,'Charset_operation_initialization':18,'Font_operation_initialization':11,'Charset_identity_initialization':2,'VBF_operation_initialization':11,'IAL_operation_initialization':1,'IAL_event_operation_initialization':13})
        emitted=self.report.get('typed_ROM_callback_assembly_symbol_references',[])
        self.assertEqual({int(row['address'],16)for row in emitted},set(callbacks))
        self.assertEqual(len(emitted),len(callbacks))
        for at,row in callbacks.items():
            self.assertEqual(struct.unpack_from('<I',self.binary,64+at-0x2000000)[0],self.symbols[row['provider']])
            self.assertTrue(row['native_consumer_proof']['actual_native_CFG_verified'])

    def test_numeric_imports_cannot_bypass_recovered_C_providers(self):
        import copy
        validate_provider_imports(self.spec)
        for namespace in ('imports','bindings'):
            for at in ['0x20337aa','0x20337ac']:
                altered=copy.deepcopy(self.spec)
                altered[namespace]['different_name_same_native_body']=at
                with self.assertRaisesRegex(ValueError,'bypasses recovered C provider'):
                    validate_provider_imports(altered)
        altered=copy.deepcopy(self.spec)
        altered['bindings']['different_name_same_C_provider']='native_gui_EmptyClipRgn'
        validate_provider_imports(altered)

    def test_GUI_sequence_records_and_intentional_differences_are_not_inflated(self):
        import tempfile,types
        from unittest.mock import patch
        name='native_gui_caption_alloc'
        differences=[{'factory':1,'linked':2,'moved':2,'reason':'known boundary'}]*2
        result={'result':'NARROW_EQUALITY_PASSED_WITH_INTENTIONAL_DIFFERENCES',
            'cases':[{'function':name,'label':'two calls in one sequence','digest':'test aggregation only'}],
            'case_count':1,'function_calls':2,'per_function':{name:2},'intentional_differences':differences}
        module=types.SimpleNamespace(FAMILY_FUNCTIONS=(name,),VOID_CONTRACTS=(),EXTRA_EXERCISES=(),
            EXPECTED_COUNTS={'exercise':{'cases':1,'function_calls':2,'intentional_differences':2}},
            exercise=lambda *args:result)
        spec={'functions':[{'name':name,'source':'gui_caption_pool.c','return':'unsigned'}]}
        with tempfile.TemporaryDirectory(prefix='gui-counter-proof-')as directory:
            with patch('test_system_c.importlib.import_module',return_value=module):
                batch=additional_GUI_batches([None]*3,[{}]*3,Path(directory),spec)['GUI_captions']
            self.assertEqual(batch['case_count'],1);self.assertEqual(batch['function_calls'],2)
            self.assertEqual(batch['intentional_differences'],differences)
            saved=json.loads((Path(directory)/'test_gui_caption_pool/exercise/exercise-validation.json').read_text())
            self.assertEqual(saved['intentional_differences'],differences)

    def test_GUI_oracle_cannot_silently_discard_a_defined_return(self):
        import tempfile,types
        from unittest.mock import patch
        name='native_gui_caption_alloc'
        module=types.SimpleNamespace(FAMILY_FUNCTIONS=(name,),VOID_CONTRACTS=(name,))
        spec={'functions':[{'name':name,'source':'gui_caption_pool.c','return':'unsigned'}]}
        with tempfile.TemporaryDirectory(prefix='gui-return-proof-')as directory:
            with patch('test_system_c.importlib.import_module',return_value=module):
                with self.assertRaisesRegex(ValueError,'void contract disagrees'):
                    additional_GUI_batches([None]*3,[{}]*3,Path(directory),spec)

    def test_resource_words_equal_to_code_addresses_are_preserved(self):
        api=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
        slots=validated_ROM_pointer_slots(self.original[64:],0x2000000,self.spec,api,self.native_memory)
        # Real resource collisions: KillTimer now; default_120_13f when recovered.
        literals={0x217c90c:0x20384c0,0x20dc668:0x202fa02,0x20dcae8:0x202fa02,0x21879e4:0x202fa02}
        for at,value in literals.items():
            offset=at-0x2000000+64
            self.assertNotIn(at,slots)
            self.assertEqual(struct.unpack_from('<I',self.original,offset)[0],value)
            self.assertEqual(self.binary[offset:offset+4],self.original[offset:offset+4])
        _,unclassified=classify_ROM_matches(self.original[64:],0x2000000,0x2000e54,0x2099016,
            {v:0x2396000 for v in literals.values()},slots)
        matches={int(p['address'],16)for p in unclassified}
        self.assertTrue(set(literals)<=matches)
        self.assertTrue(all(p['action']=='left_unchanged'for p in unclassified))
        raw=self.report['ROM_raw_non_slot_matches']
        self.assertEqual({int(x['address'],16):int(x['original_word'],16) for x in raw},literals)
        pixels=self.report['ROM_GBK16_pixel_matches']
        self.assertEqual(len(pixels),4)
        self.assertEqual({int(x['address'],16) for x in pixels},set(literals))
        self.assertFalse(self.report['unclassified_ROM_value_matches_unchanged'])
        self.assertFalse(self.report['unclassified_ROM_matches_require_semantic_audit_before_completion'])
        from typed_dictionary_api import partition_font_matches
        report=self.report['dictionary_API_link_and_GBK_resource_proof']
        candidate=dict(raw[0],address='0x20dc664')
        resolved,left=partition_font_matches([candidate],report,self.binary[64:],0x2000000,slots)
        self.assertEqual((resolved,left),([],[candidate]))
        with self.assertRaises(ValueError):
            partition_font_matches(raw,report,self.binary[64:],0x2000000,set(slots)|{0x217c90c})
        with self.assertRaises(ValueError):
            partition_font_matches(raw+[raw[0]],report,self.binary[64:],0x2000000,slots)

    def test_CPU_boundaries_are_minimal_and_call_real_C_bodies(self):
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
        memory=Image(self.binary[64:],0x2000000,0x2396000,0x2400000,op)
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256'])
        boundaries=[r for r in proof['functions']if 'CPU_assembly_bytes'in r]
        sizes={'queue_psr':38,'service_reti':24,'service_reti_arg5':32,'system_start':16,
            'cpu_lock':18,'cpu_unlock':18,'schedule_entry':26,'schedule_save':12,'schedule_restore':50,
            'irq_entry':28,'irq_finish':104,'clock_psr':30,'irq_enter':124,
            'integer_divmod_signed_registers':42,'integer_divmod_unsigned_registers':40,'soft_register_frame':42,
            'usb_irq_register_frame':24,'usb_task_register_frame':34,
            'usb_halt3':8,'usb_ie_set':12,'usb_ie_clear':12}
        CPU_only_kinds={'usb_halt3','usb_ie_set','usb_ie_clear'}
        CPU_only={f['name']:f for f in self.spec['functions']if f.get('cpu_boundary',{}).get('kind')in CPU_only_kinds}
        self.assertEqual(proof.get('entries_with_necessary_CPU_assembly_only',0),len(CPU_only))
        types={row['entry']:row for row in proof.get('necessary_CPU_only_actual_C_type_contracts',[])}
        self.assertEqual(set(types),set(CPU_only))
        for name,row in types.items():
            self.assertTrue(row['actual_C_Naked_attribute'])
            self.assertFalse(row['actual_C_noreturn'])
            self.assertTrue(row['no_C_body'])
            self.assertEqual(row['kind'],CPU_only[name]['cpu_boundary']['kind'])
        expected=[f['cpu_boundary']['kind']for f in self.spec['functions']if f.get('cpu_boundary')]
        self.assertEqual(len(boundaries),len(expected))
        self.assertEqual(proof['CPU_assembly_boundary_bytes'],sum(sizes[k]for k in expected)+
            sum(sizes[f['kind']]for f in self.spec.get('cpu_support',[])))
        for row in boundaries:
            self.assertEqual(row['code_section_bytes'],sizes[row['kind']])
            at=int(row['address'],16)
            if row['kind']in CPU_only_kinds:
                self.assertTrue(row['CPU_assembly_only_no_C_body'])
                self.assertNotIn('compiled_C_body',row)
                cpu_boundary(memory,at,at+row['code_section_bytes'],row['kind'],None,self.symbols)
                self.assertFalse(row['business_logic_in_boundary'])
                continue
            body=int(row['compiled_C_body']['address'],16)
            cpu_boundary(memory,at,at+row['code_section_bytes'],row['kind'],body,self.symbols)
            self.assertGreater(row['compiled_C_body']['code_section_bytes'],2)
            self.assertFalse(row['business_logic_in_boundary'])
            with self.assertRaises(ValueError):cpu_boundary(memory,at,at+row['code_section_bytes']+2,row['kind'],body,self.symbols)
            with self.assertRaises(ValueError):cpu_boundary(memory,at,at+row['code_section_bytes'],row['kind'],body+2,self.symbols)

    def test_scheduler_shared_entry_references_are_all_relocated(self):
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
        memory=Image(self.original[64:],0x2000000,0x2000e54,0x2099016,op)
        entries={0x2094ea6:'native_ros_schedule',0x2094ec2:'native_ros_schedule_save_context',0x2094ed2:'native_ros_schedule_select'}
        patches={int(p['address'],16):int(p['new_target'],16)for p in self.report['relocations']}
        found={};at=memory.start
        while at<memory.end:
            try:ins=memory.decode(at)
            except ValueError:at+=2;continue
            target=ins.target if ins.relative else immediate_value(ins)
            if target is not None and 0x2094ea6<=target<0x2094f34 and not 0x2094ea6<=at<0x2094f34:
                self.assertIn(target,entries);self.assertEqual(patches[at],self.symbols[entries[target]]);found[at]=target
            at=ins.end
        self.assertEqual(len(found),30)
        ROM_refs=[]
        for offset in range(0,len(self.original)-67,4):
            target=struct.unpack_from('<I',self.original,64+offset)[0];at=0x2000000+offset
            if 0x2094ea6<=target<0x2094f34 and not memory.start<=at<memory.end:ROM_refs.append((at,target))
        self.assertEqual(ROM_refs,[])
        for at,target in [(0x209310e,0x2094ed2),(0x2094fba,0x2094ec2),(0x2094fc2,0x2094ed2)]:
            self.assertEqual(found[at],target)
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        row=next(r for r in proof['functions']if r['name']=='native_ros_schedule')
        memory=Image(self.binary[64:],0x2000000,0x2396000,0x2400000,op);wrong=dict(self.symbols)
        wrong['native_ros_schedule_save_context']=0x2094ec2
        with self.assertRaises(ValueError):cpu_boundary(memory,int(row['address'],16),int(row['address'],16)+row['code_section_bytes'],
            row['kind'],int(row['compiled_C_body']['address'],16),wrong)

    def test_scheduler_executes_real_normal_IRQ_and_idle_context_paths(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json').read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertEqual(proof['ROS_scheduler_cases'],300)
        scope=proof['ROS_scheduler_scope'];self.assertFalse(scope['context_switch_fixtures'])
        for name in ['normal_and_full_IRQ_frames_restored','ALR_AHR_checked','shared_interrupt_entry_paths_executed',
                'idle_stopped_at_real_loop','all_live_frame_TCB_global_bytes_equal']:self.assertTrue(scope[name])
        for name,count in [('native_ros_schedule',208),('native_ros_schedule_save_context',48),('native_ros_schedule_select',44)]:
            self.assertEqual(proof['per_function'][name],count)

    def test_IRQ_shared_CPU_restore_and_terminal_API_contracts(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256'])
        self.assertEqual(len(proof['CPU_support_audited']),1)
        row=proof['CPU_support_audited'][0];self.assertEqual(row['name'],'native_ros_irq_finish')
        self.assertEqual(row['code_section_bytes'],104);self.assertEqual(row['machine_own_frame_max_bytes'],72)
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
        memory=Image(self.binary[64:],0x2000000,0x2396000,0x2400000,op);at=int(row['address'],16)
        cpu_boundary(memory,at,at+104,'irq_finish',None,self.symbols)
        wrong=dict(self.symbols);wrong['native_ros_schedule_save_context']=0x2094ec2
        with self.assertRaises(ValueError):cpu_boundary(memory,at,at+104,'irq_finish',None,wrong)
        reference=json.loads((ROOT/'firmware-rebuild/profiles/gui-sdk-abi-reference.json').read_text())
        self.assertIn('RT_table/RT_OS.h',reference['sdk_headers'])
        by_name={f['name']:f for f in self.spec['functions']}
        for name in reference['context_transfer_entries']:self.assertEqual(by_name[name]['return'],'context_transfer')

    def test_IRQ_callback_oracle_executes_RETI_and_factory_rearm_quirk(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json').read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256']);self.assertEqual(proof['ROS_IRQ_cases'],255)
        scope=proof['ROS_IRQ_scope'];self.assertFalse(scope['context_switch_fixtures']);self.assertFalse(scope['queue_or_timer_traps'])
        for name in ['actual_RETI_callback_entry_and_ret_tmr_exit','restored_IRQ_registers_ALR_AHR_SP_PSR_checked',
                'period_epoch_carry_factory_quirk_preserved']:self.assertTrue(scope[name])
        self.assertFalse(scope['callback_test_code']['part_of_firmware'])
        self.assertEqual(scope['callback_test_code']['source_sha256'],hashlib.sha256((ROOT/'firmware-rebuild/tests/fixtures/irq_callback_probe.c').read_bytes()).hexdigest())
        for name,count in [('native_ros_callback_insert',18),('native_ros_ret_int',150),('native_ros_ret_tmr',87)]:
            self.assertEqual(proof['per_function'][name],count)

    def test_clock_and_IRQ_entry_boundaries_preserve_native_frames(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256']);rows={f['name']:f for f in proof['functions']}
        clock=rows['native_ros_sys_clk'];entry=rows['native_ros_ent_int']
        self.assertEqual(clock['code_section_bytes'],30);self.assertEqual(clock['machine_own_frame_max_bytes'],28)
        self.assertEqual(entry['code_section_bytes'],124);self.assertEqual(entry['context_frame_contract']['task_stack_scratch_bytes'],8)
        self.assertTrue(entry['context_frame_contract']['C_call_uses_IRQ_bank_with_IE_disabled'])
        self.assertEqual(entry['compiled_C_body']['machine_own_frame_max_bytes'],0)
        self.assertEqual(clock['compiled_C_body']['machine_own_frame_max_bytes'],0)
        reference=json.loads((ROOT/'firmware-rebuild/profiles/gui-sdk-abi-reference.json').read_text())
        self.assertIn('native_ros_ent_int',reference['context_setup_entries'])
        self.assertEqual(next(f['return']for f in self.spec['functions']if f['name']=='native_ros_ent_int'),'interrupt_setup')
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
        body=bytearray(self.binary[64:]);start=int(entry['address'],16);memory=Image(bytes(body),0x2000000,0x2396000,0x2400000,op)
        at=start;flags=[]
        while at<start+entry['code_section_bytes']:
            ins=memory.decode(at)
            if ins.word==0x7305 and not ins.ext:flags.append(at)
            at=ins.end
        self.assertEqual(len(flags),1);struct.pack_into('<H',body,flags[0]-0x2000000,0x73e5)
        memory=Image(bytes(body),0x2000000,0x2396000,0x2400000,op)
        with self.assertRaises(ValueError):cpu_boundary(memory,start,start+entry['code_section_bytes'],'irq_enter',
            int(entry['compiled_C_body']['address'],16),self.symbols)

    def test_clock_oracle_covers_deadline_inequality_and_full_epoch_carry(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json';proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256']);self.assertEqual(proof['ROS_clock_cases'],348)
        self.assertEqual(proof['per_function']['native_ros_sys_clk'],163);self.assertEqual(proof['per_function']['native_ros_ent_int'],185)
        scope=proof['ROS_clock_scope'];self.assertFalse(scope['clock_queue_or_context_fixtures'])
        for name in ['clock_task_strict_and_callback_inclusive_boundary_checked','untruncated_epoch_carry_checked',
                'entry_all_live_registers_and_68_byte_frame_checked','real_entry_exit_round_trip_checked']:self.assertTrue(scope[name])
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function']in ('native_ros_sys_clk','native_ros_ent_int')}
        self.assertIn('equal-deadlines-have-different-task-callback-semantics',labels)
        self.assertIn('epoch-register-carry-is-not-truncated',labels)
        self.assertIn('IRQ-entry-exit-pair-255',labels)

    def test_wait_services_have_typed_SDK_contracts_and_audited_CPU_frames(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256']);rows={f['name']:f for f in proof['functions']}
        for short in ['set_tim','get_tim','dly_tsk','tslp_tsk','wup_tsk','can_wup']:
            row=rows['native_ros_'+short]
            self.assertEqual(row['kind'],'service_reti');self.assertEqual(row['code_section_bytes'],24)
            self.assertGreater(row['compiled_C_body']['code_section_bytes'],2)
        reference=json.loads((ROOT/'firmware-rebuild/profiles/gui-sdk-abi-reference.json').read_text())
        contracts=reference['time_and_wait_services'];self.assertEqual(contracts['SYSTIME_bytes'],8)
        self.assertEqual(contracts['SYSTIME_tick_offset'],4);self.assertEqual(contracts['TCB_wakeup_count_offset'],58)
        self.assertEqual(contracts['can_wup_arguments'],['INT *p_wupcnt','ID tskid'])
        self.assertEqual(contracts['DLYTIME'],'signed 32-bit TMO')

    def test_wait_oracle_checks_error_precedence_counters_aliases_and_deadlines(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json';proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256']);self.assertEqual(proof['ROS_wait_cases'],590)
        scope=proof['ROS_wait_scope'];self.assertTrue(scope['scheduler_return_fixture']);self.assertFalse(scope['queue_or_timer_fixtures'])
        self.assertTrue(scope['TCB68_PSR_exact']);self.assertTrue(scope['outer_PSR_callee_saved_and_SP_exact'])
        self.assertTrue(scope['time_and_wakeup_output_alias_order_checked']);self.assertFalse(scope['actual_suspended_task_resumption_tested'])
        for short,count in [('set_tim',44),('get_tim',44),('dly_tsk',124),('tslp_tsk',136),('wup_tsk',99),('can_wup',143)]:
            self.assertEqual(proof['per_function']['native_ros_'+short],count)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function'].startswith('native_ros_')}
        for label in ['queued-wakeup-before-poll-tslp_tsk-65535','blocked-dly_tsk-7-65535-4294967295--85',
                'wake-sleeper-2-0-True','cancel-output-alias-231a420-65535','get-alias-2319e08']:
            self.assertIn(label,labels)

    def test_task_controls_keep_CPU_boundaries_and_native_word_ABI(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256']);rows={f['name']:f for f in proof['functions']}
        names=['dis_dsp','ena_dsp','chg_pri','rot_rdq','rel_wai','get_tid','task_clear_current','task_query','sus_tsk','rsm_tsk']
        for short in names:
            row=rows['native_ros_'+short];self.assertEqual(row['kind'],'service_reti');self.assertEqual(row['code_section_bytes'],24)
            self.assertGreater(row['compiled_C_body']['code_section_bytes'],2)
        reference=json.loads((ROOT/'firmware-rebuild/profiles/gui-sdk-abi-reference.json').read_text())['task_control_services']
        self.assertEqual(reference['task_query_bytes'],8);self.assertEqual(reference['priority_state_word_offset'],60)
        self.assertEqual(reference['get_tid_multiply'],'low 32-bit product, arithmetic shift 3, add 1')
        self.assertEqual(reference['internal_not_public_ROS_slots'],['native_ros_task_clear_current','native_ros_task_query'])

    def test_task_controls_cover_state_guards_aliases_and_real_terminal_transfer(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json';proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256']);self.assertEqual(proof['ROS_task_control_cases'],1020)
        scope=proof['ROS_task_control_scope'];self.assertTrue(scope['scheduler_return_fixture']);self.assertFalse(scope['queue_fixtures'])
        for key in ['TCB68_PSR_exact','outer_PSR_callee_saved_and_SP_exact','dispatch_exact_status_three_guard_checked',
                'get_tid_low_product_and_fallthrough_checked','get_tid_ALR_AHR_exact','output_alias_order_checked',
                'signed_priority_and_all_low_state_bits_checked']:self.assertTrue(scope[key])
        self.assertEqual(scope['real_clear_current_transfer_cases'],32);self.assertFalse(scope['clear_current_transfer_context_fixtures'])
        self.assertEqual(len(scope['clear_current_transfer_exclusions']),2)
        for short,count in [('dis_dsp',63),('ena_dsp',144),('chg_pri',161),('rot_rdq',36),('rel_wai',167),
                ('sus_tsk',109),('rsm_tsk',129),('get_tid',44),('task_query',72),('task_clear_current',95)]:
            self.assertEqual(proof['per_function']['native_ros_'+short],count)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function'].startswith('native_ros_')}
        for label in ['dispatch-dis_dsp-0-3-0','dispatch-ena_dsp-0-7-255','rotate-current-signed-priority--128',
                'get-ID-output-alias-2319df8-1','query-output-alias-231a424','clear-current-real-transfer-True-7-1823-1']:
            self.assertIn(label,labels)

    def test_lifecycle_and_fifth_argument_CPU_contracts_are_explicit(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256']);rows={f['name']:f for f in proof['functions']}
        row=rows['native_ros_sys_sta'];self.assertEqual(row['kind'],'system_start');self.assertEqual(row['code_section_bytes'],16)
        self.assertTrue(row['context_frame_contract']['IRQ_stack_top_is_entry_SP_before_C_call'])
        self.assertTrue(row['context_frame_contract']['shared_select_CALL_stack_shape_preserved'])
        self.assertEqual(row['compiled_C_body']['machine_own_frame_max_bytes'],0)
        self.assertNotIn('cpu_boundary',next(f for f in self.spec['functions']if f['name']=='native_ros_vcre_tsk'))
        arg5=rows['native_ros_twai_flg'];self.assertEqual(arg5['kind'],'service_reti_arg5')
        self.assertEqual(arg5['code_section_bytes'],32);self.assertEqual(arg5['machine_own_frame_max_bytes'],8)
        self.assertTrue(arg5['context_frame_contract']['fifth_argument_forwarded_from_original_caller_SP_plus_4'])
        for name,value in [('native_ros_loc_cpu',0),('native_ros_unl_cpu',1)]:
            self.assertTrue(rows[name]['context_frame_contract']['normal_RET'])
            self.assertEqual(rows[name]['context_frame_contract']['changes_IE_to'],value)
        abi=json.loads((ROOT/'firmware-rebuild/profiles/gui-sdk-abi-reference.json').read_text())['task_lifecycle']
        self.assertEqual(abi['TCB_stack_top_offset'],20);self.assertEqual(abi['TCB_initial_priority_offset'],61)
        self.assertEqual(abi['initial_frame_bytes'],80);self.assertFalse(abi['initial_ALR_AHR_words_written'])
        self.assertFalse(abi['start_code_used'])

    def test_lifecycle_oracle_limits_condition_masks_to_private_scratch(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json').read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256']);self.assertEqual(proof['ROS_task_lifecycle_cases'],804)
        s=proof['ROS_task_lifecycle_scope'];self.assertTrue(s['service_outer_PSR_and_callee_saved_SP_exact'])
        self.assertTrue(s['initial_frame_ALR_AHR_preserved_and_GP_words_zeroed'])
        self.assertTrue(s['microcase_all_bytes_except_ext_scratch_condition_bits_exact'])
        self.assertEqual(s['ext_scratch_PSR_condition_mask'],15);self.assertTrue(s['ext_scratch_PSR_noncondition_bits_exact'])
        samples=s['ext_raw_scratch_PSR_observations'];self.assertEqual(len(samples),146)
        values=[[int(v,16)for v in r['raw_saved_PSR']]for r in samples]
        self.assertTrue(all(len(v)==3 and len({n&~15 for n in v})==1 for v in values))
        self.assertTrue(any(len(set(v))>1 for v in values))
        self.assertEqual(s['real_ext_tsk_transfers'],32);self.assertEqual(s['real_sys_sta_restore_or_idle'],80)
        self.assertFalse(s['real_transfer_scheduler_context_fixtures'])
        # Native ROS direct TCB+68 accesses are the four critical helpers'
        # stores/restores. This bounded check is not a whole-image alias proof.
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
        memory=Image(self.original[64:],0x2000000,0x2000e54,0x2099016,op);at=0x20924ae;found=[]
        while at<0x2095212:
            ins=memory.decode(at)
            if ins.ext==(68,)and '['in ins.text:found.append(at)
            at=ins.end
        self.assertEqual(found,[0x2092a62,0x2092a9c,0x2092ab0,0x2092adc,0x2092af0,0x2092b54,0x2092b68,0x2092be6])

    def test_real_reset_and_registered_test_task_exit_use_the_C_lifecycle(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/ros-first-dispatch/ROS-first-dispatch-validation.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256']);self.assertEqual(len(proof['reports']),2)
        self.assertTrue(proof['normal_and_registered_exit_equal']);self.assertTrue(proof['no_task_queue_scheduler_context_return_fixtures'])
        self.assertFalse(proof['NAND_opened']);self.assertFalse(proof['physical_device'])
        self.assertEqual(proof['registered_task_source_sha256'],hashlib.sha256((ROOT/'firmware-rebuild/tests/fixtures/task_exit_runtime_probe.c').read_bytes()).hexdigest())
        for report in proof['reports']:
            self.assertTrue(report['all_TCB_and_initial_frame_bytes_equal'])
            self.assertTrue(report['real_first_task_registers_PSR_SP_ALR_AHR_checked'])
            self.assertTrue(report['legacy_entries_not_executed_in_C_guest'])
        self.assertFalse(proof['reports'][0]['registered_test_task_exit_executed'])
        self.assertTrue(proof['reports'][1]['registered_test_task_exit_executed'])
        task=proof['reports'][1]['observation']['registered_task_exit']
        self.assertEqual(task['task_id'],8);self.assertEqual(task['entry_count'],1);self.assertFalse(task['normal_return_executed'])
        self.assertTrue(task['stack_guard_preserved'])

    def test_ROS_export_slots_references_and_family_proofs_cover_the_core(self):
        proof=json.loads((ROOT/'firmware-rebuild/build/ros-core-audit/ROS-core-recovery-audit.json').read_text())
        self.assertEqual(proof['kernel_sha256'],self.report['output_sha256'])
        self.assertEqual(proof['C_functions_in_core'],81);self.assertEqual(proof['ROS_export_slots_verified'],57)
        self.assertEqual(proof['existing_C_provider_API_slots_rolled_back_to_native'],0)
        for key in ['uncovered_reference_targets','unclassified_cross_function_interior_targets','direct_outgoing_or_external_code_constructors','register_call_or_jump_in_core']:
            self.assertFalse(proof[key])
        self.assertEqual(proof['entry_references_checked_in_linked_image'],334)
        self.assertFalse(proof['all_original_ROS_bytes_eliminated']);self.assertFalse(proof['whole_system_C_complete'])
        differential=json.loads((ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json').read_text())
        for family,cases in [('flags_mailboxes',1171),('timer_services',946),('init_cpu',1224),('memory_pools',232),('message_buffers',988),('misc_services',722)]:
            self.assertEqual(differential['ROS_'+family+'_cases'],cases)
        self.assertTrue(differential['ROS_init_cpu_scope']['public_PSR_bits4_to31_exact'])
        self.assertTrue(differential['ROS_memory_pools_scope']['only_current_TCB_private_saved_PSR_CCR_low4_normalized'])
        self.assertEqual(differential['ROS_init_cpu_scope']['real_native_deferred_scheduler_cases'],20)

    def test_ROS_sync_oracle_covers_PSR_ordering_waits_and_wakes(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        proof=json.loads(path.read_text());self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertEqual(proof['ROS_sync_cases'],598)
        scope=proof['ROS_sync_scope'];self.assertTrue(scope['outer_PSR_and_callee_saved_SP_exact'])
        self.assertTrue(scope['context_switch_fixture']);self.assertFalse(scope['queue_helper_fixtures'])
        self.assertTrue(scope['TCB68_PSR_exact'])
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function'].startswith('native_ros_')}
        self.assertIn('wake--128-0-True',labels)
        self.assertIn('wake-127-255-False',labels)
        self.assertIn('wait-block-7-4294967295-65535--85',labels)
        self.assertIn('wait-validation-4--2-0-1',labels)

    def test_all_relocated_calls_and_ROM_pointers_reach_linked_targets(self):
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
        memory=Image(self.binary[64:],0x2000000,0x2000e54,0x209a000,op)
        for patch in self.report['relocations']:
            at=int(patch['address'],16);expected=int(patch['new_target'],16)
            if patch['kind']=='relative_transfer':self.assertEqual(memory.decode(at).target,expected)
            elif patch['kind']=='ROM_pointer':self.assertEqual(struct.unpack_from('<I',self.binary,at-0x2000000+64)[0],expected)
            elif patch['kind']=='code_address_constructor':self.assertEqual(immediate_value(memory.decode(at)),expected)
        self.assertGreater(self.report['relocation_counts']['relative_transfer'],300)

    def test_public_slots_stay_fixed_while_C_entries_can_grow(self):
        profile=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
        from typed_api_adapters import validated_API_adapter_slots
        adapters=validated_API_adapter_slots(self.original[64:],0x2000000,self.spec,profile)
        replaced={int(f['start'],16):self.symbols[f['name']]for f in self.spec['functions']}
        seen=set()
        for table in profile['api_tables']:
            address=int(table['address'],16)
            for e in table['entries']:
                slot=address+int(e['offset'],16)
                old=int(e['address'],16);actual=struct.unpack_from('<I',self.binary,64+slot-0x2000000)[0]
                if slot in adapters:
                    selected=adapters[slot];seen.add(slot)
                    self.assertEqual(old,int(selected['original_target'],16))
                    self.assertNotEqual(self.symbols[selected['provider']],self.symbols[selected['owning_provider']])
                    self.assertEqual(actual,self.symbols[selected['provider']])
                else:self.assertEqual(actual,replaced.get(old,old))
        self.assertEqual(seen,set(adapters))
        self.assertGreaterEqual(min(replaced.values()),0x2396000)
        self.assertLess(0x2000000+len(self.binary)-64,0x2400000)
        self.assertEqual(self.report['native_initialized_RAM_end'],'0x2395978')

    def test_emitted_far_call_relocations_are_verified_against_symbols(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/moved/C-probe.relocations.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text());self.assertGreater(proof['corrected'],0)
        for r in proof['records']:self.assertEqual(r['symbol_target'],r['corrected_target'])

    def test_ledger_does_not_claim_candidate_count_as_full_C_recovery(self):
        path=ROOT/'firmware-rebuild/build/system-inventory/system-recovery-status.json'
        if not path.exists():self.skipTest('run inventory_system.py first')
        r=json.loads(path.read_text());self.assertIsNone(r['total_native_function_count']);self.assertIsNone(r['C_recovery_percentage'])
        self.assertFalse(r['whole_system_C_recovery_complete'])
        self.assertEqual(r['C_functions_implemented'],len(self.spec['functions']))

    def test_dispatch_sources_and_header_layout_are_bound_to_build(self):
        self.assertIn('gui_dispatch.c',self.report['C_sources_sha256'])
        for name,expected in self.report['C_sources_sha256'].items():
            self.assertEqual(hashlib.sha256((source_tree.sources(ROOT/'firmware-rebuild/src').file(name)).read_bytes()).hexdigest(),expected)
        for name,expected in self.report['C_headers_sha256'].items():
            self.assertEqual(hashlib.sha256((source_tree.sources(ROOT/'firmware-rebuild/src').file(name)).read_bytes()).hexdigest(),expected)
        for name,expected in self.report.get('C_data_sources_sha256',{}).items():
            self.assertEqual(hashlib.sha256((source_tree.sources(ROOT/'firmware-rebuild/src').file(name)).read_bytes()).hexdigest(),expected)
        for name in ['SendMessage','DispatchMessage','PostMessage','PostQuitMessage','SendNotifyMessage','PeekPostMessage','HavePendingMessage']:
            self.assertGreaterEqual(self.symbols['native_gui_'+name],0x2396000)

    def test_message_producer_consumer_and_callback_cases_have_oracle_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        counts=proof['per_function']
        self.assertGreaterEqual(counts['native_gui_PostMessage'],900)
        self.assertGreaterEqual(counts['native_gui_PeekPostMessage'],600)
        self.assertGreaterEqual(counts['native_gui_HavePendingMessage'],400)
        self.assertGreaterEqual(counts['native_gui_SendNotifyMessage'],100)
        self.assertEqual(proof['C_functions_verified'],len(self.spec['functions']))

    def test_GetMessage_pool_and_all_timer_slots_have_three_way_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        for name,count in [('GetMessage',461),('internal_FindPaintWindow',16),('block_alloc',232),('block_free',66)]:
            self.assertGreaterEqual(proof['per_function']['native_gui_'+name],count)
        self.assertGreaterEqual(proof['message_consumer_pool_cases'],775)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function']=='native_gui_GetMessage'}
        for slot in range(16):
            self.assertIn(f'timer-{slot}-0',labels)
        self.assertIn('output aliases ring slot',labels)
        self.assertIn('missing queue',labels)

    def test_compiler_generated_helpers_and_read_only_data_are_in_C_image(self):
        # Outlined helpers/constant tables must survive both module and final
        # links, and must not be silently discarded or placed in mutable BSS.
        module=json.loads((self.out/'C/C-probe.json').read_text())
        code=(self.out/'C/C-probe.bin').read_bytes();start=int(module['address'],16)
        self.assertEqual(self.binary[64+start-0x2000000:],code)
        self.assertIn('.c_support', (self.out/'system-C.map').read_text())
        self.assertIn('timer_clear_masks',(self.out/'system-C.map').read_text())
        self.assertLess(start+len(code),0x2400000)
        self.assertIn('gui_get_message.c',self.report['C_sources_sha256'])
        self.assertIn('gui_block_pool.c',self.report['C_sources_sha256'])

    def test_window_queue_lifecycle_has_failure_and_callback_oracle_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertGreaterEqual(proof['window_queue_lifecycle_cases'],504)
        for name,minimum in [('CreateMainWindow',264),('DestroyMainWindow',28),('MainWindowCleanup',16),
                ('internal_InitQueue',18),('internal_CleanupQueue',15),('ThrowAwayMessages',118)]:
            self.assertGreaterEqual(proof['per_function']['native_gui_'+name],minimum)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function']=='native_gui_CreateMainWindow'}
        for failure in ['calloc','malloc','create','created']:
            self.assertIn('create-0-0-'+failure,labels)
        self.assertIn('create-private-cleanup-61',labels)
        self.assertIn('create-private-cleanup-60',labels)
        self.assertIn('gui_main_window.c',self.report['C_sources_sha256'])
        self.assertIn('gui_queue_lifecycle.c',self.report['C_sources_sha256'])

    def test_control_lifecycle_has_stack_argument_and_failure_oracle_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertGreaterEqual(proof['control_lifecycle_cases'],527)
        self.assertGreaterEqual(proof['per_function']['native_gui_CreateWindowEx'],143)
        self.assertGreaterEqual(proof['per_function']['native_gui_DestroyControl'],195)
        self.assertGreaterEqual(proof['per_function']['native_gui_IsWindowVisible'],84)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function']=='native_gui_CreateWindowEx'}
        for label in ['create-control missing class','create-control invalid parent','create-control null caption',
                'create-control-malloc-32-1','create-control-malloc-32-2','create-control-0-0-0-create','create-control-0-0-0-created']:
            self.assertIn(label,labels)
        self.assertIn('gui_control.c',self.report['C_sources_sha256'])

    def test_stale_candidate_or_profile_is_rejected_before_oracle_execution(self):
        inputs={'kernel':self.report['output_sha256'],'profile':self.report['C_profile_sha256'],
            'sources':self.report['C_sources_sha256'],'headers':self.report['C_headers_sha256'],
            'data_sources':self.report.get('C_data_sources_sha256',{})}
        kernel=self.out/'kernel-system-C.bin'
        validate_candidate(kernel,self.spec,inputs)
        missing={'functions':self.spec['functions']+[{'name':'native_gui_missing_from_candidate'}]}
        with self.assertRaisesRegex(ValueError,'lacks linked C entry'):validate_candidate(kernel,missing,inputs)
        with self.assertRaisesRegex(ValueError,'stale'):validate_candidate(kernel,self.spec,{**inputs,'profile':'0'*64})
        with self.assertRaisesRegex(ValueError,'stale'):
            validate_candidate(kernel,self.spec,{**inputs,'data_sources':{'native_runtime_table.c':'0'*64}})

    def test_keyboard_lookup_data_matches_original_and_KNL_alignment(self):
        tables=self.spec['recovered_data']['keyboard_tables']
        self.assertEqual(sum(row['bytes']for row in tables),200)
        for table in tables:
            at=int(table['address'],16)-0x2000000+64;data=self.original[at:at+table['bytes']]
            self.assertEqual(hashlib.sha256(data).hexdigest(),table['sha256'])
            new=self.symbols[table['name']]-0x2000000+64
            self.assertEqual(self.binary[new:new+table['bytes']],data)
        self.assertEqual((len(self.binary)-64)%4,0)
        self.assertEqual(len((self.out/'C/C-probe.bin').read_bytes())%4,0)

    def test_default_routing_and_character_translation_have_oracle_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertGreaterEqual(proof['default_procedure_key_cases'],3290)
        for name,minimum in [('native_gui_DefaultMainWinProc',414),('native_gui_DefaultControlProc',414),
                ('native_runtime_isalpha',768),('native_gui_internal_KeyToChar',1413),('native_gui_TranslateMessage',280)]:
            self.assertGreaterEqual(proof['per_function'][name],minimum)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        labels={c['label']for c in cases if c['function']=='native_gui_DefaultControlProc'}
        self.assertIn('route-134',labels)
        self.assertIn('route-7fe',labels)
        self.assertIn('coordinates-1-80008000',labels)

    def test_modal_failures_owner_restore_and_void_ABI_have_oracle_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text())
        self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        reference=json.loads((ROOT/'firmware-rebuild/profiles/gui-sdk-abi-reference.json').read_text())
        self.assertEqual(set(proof['void_return_entries']),{f['name']for f in self.spec['functions']if f['return']=='void'})
        declarations={f['name']:f['return']for f in self.spec['functions']}
        for name in reference['recovered_void_entries']:self.assertEqual(declarations[name],'void')
        self.assertGreaterEqual(proof['dialog_modal_cases'],697)
        for name,minimum in [('CreateMainWindowIndirect',49),('DestroyMainWindowIndirect',2),
                ('DialogBoxIndirectParam',112),('GetNextDlgTabItem',393),('EndDialog',9),
                ('DestroyAllControls',12),('EnableWindow',32)]:
            self.assertGreaterEqual(proof['per_function']['native_gui_'+name],minimum)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as stream:cases=json.load(stream)
        by_name={}
        for row in cases:by_name.setdefault(row['function'],set()).add(row['label'])
        self.assertIn('end missing queue still succeeds',by_name['native_gui_EndDialog'])
        self.assertIn('destroy indirect ignores veto-0',by_name['native_gui_DestroyMainWindowIndirect'])
        self.assertIn('modal main allocation fails-0',by_name['native_gui_DialogBoxIndirectParam'])
        self.assertIn('indirect no controls pointer',by_name['native_gui_CreateMainWindowIndirect'])

    def test_default_dialog_focus_and_show_have_original_and_relocated_oracles(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text());self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertGreaterEqual(proof['focus_default_dialog_cases'],816)
        for name,count in [('DefaultDialogProc',294),('GetNextDlgGroupItem',259),('ShowWindow',56),('SetFocus',54),
                ('GetFocus',9),('GetFocusChild',9),('IncludeWindowStyle',60),('ExcludeWindowStyle',60)]:
            self.assertGreaterEqual(proof['per_function']['native_gui_'+name],count)

    def test_stack_accounting_includes_pushn_omitted_by_compiler_su(self):
        path=ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json'
        if not path.exists():self.skipTest('run audit_c_stack.py first')
        r=json.loads(path.read_text());self.assertEqual(r['kernel_sha256'],self.report['output_sha256'])
        self.assertEqual(r['profile_sha256'],self.report['C_profile_sha256'])
        self.assertEqual(r['C_functions_audited'],len(self.spec['functions']))
        self.assertTrue(r['stack_report_objects_identical_to_linked_objects'])
        self.assertFalse(r['complete_system_stack_bound_proven'])
        rows={f['name']:f for f in r['functions']}
        dialog=rows['native_gui_DefaultDialogProc']
        self.assertEqual(dialog['compiler_reported_local_bytes'],36)
        self.assertEqual(dialog['machine_own_frame_max_bytes'],52)
        verified=r['explicit_C_noreturn_contracts']
        self.assertEqual(set(verified),{f['name']for f in self.spec['functions']if f.get('noreturn')})
        self.assertTrue(all(v['actual_C_NoReturn_attribute']for v in verified.values()))
        for name,row in rows.items():
            if name in verified:
                self.assertEqual(row['balanced_exit_paths'],0,name)
                self.assertFalse(row['returning_ABI_for_nonreturning_paths_claimed'])
                self.assertTrue(row['closed_nonreturning_loop_states']or row['explicit_nonreturning_terminals'],name)
            else:self.assertGreater(row['balanced_exit_paths'],0,name)

    def test_stack_audit_rejects_a_mismatched_save_restore(self):
        path=ROOT/'firmware-rebuild/build/c-stack-audit/C-own-stack-audit.json'
        if not path.exists():self.skipTest('run audit_c_stack.py first')
        r=json.loads(path.read_text());row=next(f for f in r['functions']if f['name']=='native_gui_DefaultDialogProc')
        at=int(row['address'],16);body=bytearray(self.binary[64:]);off=at-0x2000000
        self.assertEqual(struct.unpack_from('<H',body,off)[0],0x0203)
        struct.pack_into('<H',body,off,0x0202)
        with gzip.open(self.out/'native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
        memory=Image(bytes(body),0x2000000,0x2396000,0x2000000+len(body),op)
        with self.assertRaisesRegex(ValueError,'below caller|unbalanced'):
            own_frame(memory,at,at+row['code_section_bytes'])

    def test_CRTL_table_keeps_root_slots_and_void_free_ABI(self):
        names=['native_runtime_malloc','native_runtime_free','native_runtime_calloc','native_runtime_realloc','native_heap_init']
        self.assertEqual(self.symbols['native_runtime_table'],0x200021c)
        self.assertEqual(struct.unpack_from('<I',self.binary,64+0x210)[0],0x200021c)
        entries=list(struct.unpack_from('<6I',self.binary,64+0x21c))
        self.assertEqual(entries,[self.symbols[n]for n in names]+[0])
        self.assertEqual(self.binary[64+0x210:64+0x214],self.original[64+0x210:64+0x214])
        self.assertEqual(self.report['CRTL_API_slots_compiled_from_typed_C'],6)
        self.assertIn('.native_runtime_table',(self.out/'system-C.map').read_text())
        self.assertIn('native_runtime_table.c',self.report['C_data_sources_sha256'])

    def test_allocator_coalescing_and_string_quirks_have_native_oracle_evidence(self):
        path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
        if not path.exists():self.skipTest('run test_system_c.py first')
        proof=json.loads(path.read_text());self.assertEqual(proof['C_kernel_sha256'],self.report['output_sha256'])
        self.assertGreaterEqual(proof['heap_runtime_cases'],1753)
        sequences=proof['heap_stateful_sequences'];self.assertEqual(len(sequences),22)
        self.assertTrue(all(s['all_live_allocations_released']for s in sequences))
        self.assertTrue(proof['zero_count_unbounded_internal_loops_not_executed'])
        self.assertTrue(proof['heap_unbounded_cases_not_executed'])
        for name,minimum in [('native_heap_allocate',132),('native_heap_release',44),('native_heap_block_size',52),
                ('native_runtime_realloc',45),('native_runtime_memmove',51),('native_runtime_strstr',81)]:
            self.assertGreaterEqual(proof['per_function'][name],minimum)
        with gzip.open(path.with_name('gui-cases.json.gz'),'rt',encoding='utf-8')as f:cases=json.load(f)
        labels={row['label']for row in cases}
        self.assertIn('unused-descriptor-lookup-80000011 step-0',labels)
        self.assertIn('substring-6161616162-61616162 step-0',labels)

if __name__=='__main__':unittest.main()
