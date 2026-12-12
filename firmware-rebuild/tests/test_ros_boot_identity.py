"""Only the verified Task3 USBTask entry may differ in cold-boot records."""
from pathlib import Path
import copy,struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from test_ros_boot import (USB_TASK_ORIGINAL,USB_TASK_TCB_ENTRY,
    validated_task3_usb_identity,compare_boot_observations)


class BootTask3IdentityTests(unittest.TestCase):
    target=0x23b01e4

    @classmethod
    def setUpClass(cls):
        cls.image=bytes(64+cls.target-0x2000000)+b'\x03\x02'

    def setUp(self):
        self.symbols={'native_usb_task':self.target,'legacy_native_usb_task':USB_TASK_ORIGINAL,
            'REF_native_usb_task':self.target,'.c_native_usb_task':self.target}
        self.identity=validated_task3_usb_identity(self.symbols,self.image)

    def records(self,registered=False):
        tcbs=bytearray(9*72);struct.pack_into('<I',tcbs,USB_TASK_TCB_ENTRY,USB_TASK_ORIGINAL)
        # An identical numeric value in another slot is not a mapped field.
        struct.pack_into('<I',tcbs,2*72+24,USB_TASK_ORIGINAL)
        frame=bytearray(80);struct.pack_into('<2I',frame,72,16,USB_TASK_ORIGINAL)
        original={'calls':[{'function':'native_ros_vcre_tsk','arguments':[3,USB_TASK_ORIGINAL,2,0x2401000]}],
            'TCBs_before_sys_sta':tcbs.hex(),'TCBs_after_first_restore':tcbs.hex(),
            'initial_frames':{'3':{'entry':hex(USB_TASK_ORIGINAL),'SP':'0x2400fb0','top':'0x2401000','frame':frame.hex()}},
            'ordinary_value':USB_TASK_ORIGINAL,'first_PC':'0x2009000','restored_registers':[1,2,3,16]}
        candidate=copy.deepcopy(original);candidate['calls'][0]['arguments'][1]=self.target
        for field in ['TCBs_before_sys_sta','TCBs_after_first_restore']:
            candidate[field]=self.word(candidate[field],USB_TASK_TCB_ENTRY,self.target)
        candidate['initial_frames']['3']['entry']=hex(self.target)
        candidate['initial_frames']['3']['frame']=self.word(candidate['initial_frames']['3']['frame'],76,self.target)
        if registered:
            field='TCBs_except_dormant_SP_and_scratch_condition_bits'
            original['registered_task_exit']={field:tcbs.hex(),'restored_registers':[7,8,16]}
            candidate['registered_task_exit']={field:self.word(tcbs.hex(),USB_TASK_TCB_ENTRY,self.target),'restored_registers':[7,8,16]}
        return original,candidate

    @staticmethod
    def word(raw,offset,value):
        data=bytearray.fromhex(raw);struct.pack_into('<I',data,offset,value);return data.hex()

    def test_normal_explicit_fields_and_raw_inputs_preserved(self):
        a,b=self.records();before=copy.deepcopy((a,b));result=compare_boot_observations(a,b,self.identity)
        self.assertTrue(result['equal']);self.assertFalse(result['raw_observations_equal'])
        self.assertEqual(len(result['explicit_field_identity_trace']),5);self.assertEqual((a,b),before)

    def test_registered_exit_maps_only_same_task_entry(self):
        a,b=self.records(True);result=compare_boot_observations(a,b,self.identity)
        self.assertTrue(result['equal']);self.assertEqual(len(result['explicit_field_identity_trace']),6)

    def test_old_kernel_remains_byte_exact(self):
        self.assertIsNone(validated_task3_usb_identity({},b''))
        a,_=self.records();self.assertTrue(compare_boot_observations(a,a,None)['equal'])
        b=copy.deepcopy(a);b['ordinary_value']=self.target
        self.assertFalse(compare_boot_observations(a,b,None)['equal'])

    def test_wrong_slot_with_same_pointer_number_not_normalized(self):
        a,b=self.records();b['TCBs_before_sys_sta']=self.word(b['TCBs_before_sys_sta'],2*72+24,self.target)
        self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])

    def test_wrong_tcb_field_not_normalized(self):
        a,b=self.records();a['TCBs_after_first_restore']=self.word(a['TCBs_after_first_restore'],USB_TASK_TCB_ENTRY+4,USB_TASK_ORIGINAL)
        b['TCBs_after_first_restore']=self.word(b['TCBs_after_first_restore'],USB_TASK_TCB_ENTRY+4,self.target)
        self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])

    def test_ordinary_value_not_normalized(self):
        a,b=self.records();b['ordinary_value']=self.target
        self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])

    def test_nonentry_creation_argument_not_normalized(self):
        a,b=self.records();a['calls'][0]['arguments'][2]=USB_TASK_ORIGINAL;b['calls'][0]['arguments'][2]=self.target
        self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])

    def test_wrong_task_create_rejected(self):
        a,b=self.records();b['calls'][0]['arguments'][0]=4
        with self.assertRaises(AssertionError):compare_boot_observations(a,b,self.identity)

    def test_duplicate_task_create_rejected(self):
        a,b=self.records();a['calls']*=2;b['calls']*=2
        with self.assertRaises(AssertionError):compare_boot_observations(a,b,self.identity)

    def test_wrong_entry_address_rejected(self):
        for field in ['calls','TCBs_before_sys_sta','frame','entry','registered']:
            with self.subTest(field=field):
                a,b=self.records(True)
                if field=='calls':b['calls'][0]['arguments'][1]=self.target+2
                elif field=='frame':b['initial_frames']['3']['frame']=self.word(b['initial_frames']['3']['frame'],76,self.target+2)
                elif field=='entry':b['initial_frames']['3']['entry']=hex(self.target+2)
                elif field=='registered':
                    name='TCBs_except_dormant_SP_and_scratch_condition_bits'
                    b['registered_task_exit'][name]=self.word(b['registered_task_exit'][name],USB_TASK_TCB_ENTRY,self.target+2)
                else:b[field]=self.word(b[field],USB_TASK_TCB_ENTRY,self.target+2)
                with self.assertRaises(AssertionError):compare_boot_observations(a,b,self.identity)

    def test_frame_psr_and_dispatch_registers_still_strict(self):
        for field in ['PSR','restored_registers','first_PC']:
            with self.subTest(field=field):
                a,b=self.records()
                if field=='PSR':b['initial_frames']['3']['frame']=self.word(b['initial_frames']['3']['frame'],72,17)
                elif field=='first_PC':b[field]='0x2009002'
                else:b[field][3]^=1
                self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])

    def test_registered_other_tcb_and_register_fields_still_strict(self):
        a,b=self.records(True);field='TCBs_except_dormant_SP_and_scratch_condition_bits'
        b['registered_task_exit'][field]=self.word(b['registered_task_exit'][field],8*72+24,self.target)
        self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])
        a,b=self.records(True);b['registered_task_exit']['restored_registers'][1]^=1
        self.assertFalse(compare_boot_observations(a,b,self.identity)['equal'])

    def test_metadata_symbol_identity_guards(self):
        for name,value in [('legacy_native_usb_task',USB_TASK_ORIGINAL+2),('REF_native_usb_task',self.target+2),
                ('.c_native_usb_task',self.target+2),('native_usb_task',0x20832be)]:
            with self.subTest(symbol=name):
                bad=dict(self.symbols);bad[name]=value
                with self.assertRaises(AssertionError):validated_task3_usb_identity(bad,self.image)
        with self.assertRaises(AssertionError):validated_task3_usb_identity(self.symbols,self.image[:-1])


if __name__=='__main__':unittest.main()
