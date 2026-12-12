"""Pinned real USB IRQ bytes and adversarial nonreturning frame contracts."""
from pathlib import Path
import copy,gzip,json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from test_c_recovery import config
from native_flow import Image,Instruction
from audit_c_stack import cpu_boundary,own_frame,verified_noreturn_providers,verified_USB_CPU_C_types
from link_c_module import CPU_body_provider

class USB_CPU_FrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as stream:cls.op=json.load(stream)['entries']
        cls.raw=config.SOURCE.read_bytes()[64:]
    def memory(self,raw=None):return Image(self.raw if raw is None else raw,0x2000000,0x2000e54,0x2099016,self.op)
    def test_all_five_real_original_frames_have_exact_save_call_restore_contract(self):
        for first,last,body in [(0x2083956,0x208396e,0x2085bee),(0x208396e,0x2083986,0x2084118),
                (0x2083986,0x208399e,0x2084118),(0x20839c0,0x20839d8,0x2083f8a),(0x208399e,0x20839c0,0x20832bc)]:
            kind='usb_task_register_frame'if first==0x208399e else'usb_irq_register_frame'
            proof=cpu_boundary(self.memory(),first,last,kind,body,call_encoding='native')
            self.assertEqual(proof['CPU_assembly_bytes'],last-first);self.assertEqual(proof['machine_own_frame_max_bytes'],72)
            self.assertTrue(proof['RETI_restores_saved_PSR_and_caller_PC'])
            with self.assertRaises(ValueError):cpu_boundary(self.memory(),first,last,kind,body+2,call_encoding='native')
        changed=bytearray(self.raw);at=0x208395a-0x2000000;changed[at:at+2]=(0xa430).to_bytes(2,'little')
        with self.assertRaises(ValueError):cpu_boundary(self.memory(changed),0x2083956,0x208396e,'usb_irq_register_frame',0x2085bee,call_encoding='native')
        changed=bytearray(self.raw);at=0x208395e-0x2000000;changed[at]^=1
        # This EXT bit does not change the decoded target. It still exceeds
        # the pinned CPU-only frame's exact canonical CALL contract.
        self.assertEqual(self.memory(changed).decode(0x208395e).target,0x2085bee)
        with self.assertRaises(ValueError):cpu_boundary(self.memory(changed),0x2083956,0x208396e,'usb_irq_register_frame',0x2085bee,call_encoding='native')
        changed=bytearray(self.raw);at=0x20839a2-0x2000000;changed[at:at+2]=(0x7300).to_bytes(2,'little')
        with self.assertRaises(ValueError):cpu_boundary(self.memory(changed),0x208399e,0x20839c0,'usb_task_register_frame',0x20832bc,call_encoding='native')
        # Native encoding clears overlapping EXT bits; the pinned C linker
        # repeats the signed displacement there. Both policies remain exact.
        changed=bytearray(self.raw);call=self.memory().decode(0x20839b0);delta=call.target-call.pc
        at=call.address-0x2000000;changed[at:at+2]=(0xc000|((delta>>19)&8191)).to_bytes(2,'little')
        cpu_boundary(self.memory(changed),0x208399e,0x20839c0,'usb_task_register_frame',0x20832bc)
        with self.assertRaises(ValueError):cpu_boundary(self.memory(changed),0x208399e,0x20839c0,'usb_task_register_frame',0x20832bc,call_encoding='native')

    def test_body_provider_is_separate_and_never_adds_another_body_section(self):
        f={'name':'irq','cpu_boundary':{'kind':'usb_irq_register_frame','body_provider':'ordinary'}}
        self.assertEqual(CPU_body_provider(f,[f,{'name':'ordinary'}]),'ordinary')
        for change in [{'body_section':'.c_ordinary'},{'body_provider':'irq'},{'kind':'unproved_frame'}]:
            bad=copy.deepcopy(f);bad['cpu_boundary'].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):CPU_body_provider(bad,[bad,{'name':'ordinary'}])

    def test_closed_task_loop_is_counted_without_inventing_a_balanced_return(self):
        class Memory:
            def decode(self,at):
                return {0:Instruction(0,0,2,0x8401,(),'sub %sp, 1'),2:Instruction(2,2,4,0x1e00,(),'jp 0')}[at]
        with self.assertRaisesRegex(ValueError,'no balanced'):own_frame(Memory(),0,4)
        result=own_frame(Memory(),0,4,allow_closed_loops=True)
        self.assertEqual(result['balanced_exit_paths'],0);self.assertEqual(result['machine_own_frame_max_bytes'],4)
        self.assertFalse(result['returning_ABI_for_nonreturning_paths_claimed'])
        class Returns:
            def decode(self,at):return Instruction(0,0,2,0x640,(),'ret')
        with self.assertRaisesRegex(ValueError,'reachable RET'):own_frame(Returns(),0,2,allow_closed_loops=True)

    def test_actual_C_attributes_and_types_are_required_for_noreturn_and_CPU_body(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);path=root/'one.c';out=root/'types'
            path.write_text('__attribute__((naked)) void irq(void){}\n__attribute__((noreturn)) void task(void){for(;;){}}\n')
            spec={'functions':[{'name':'irq','source':'one.c','cpu_boundary':{'kind':'usb_task_register_frame','body_provider':'task'}},
                {'name':'task','source':'one.c','noreturn':True}]}
            self.assertEqual(set(verified_noreturn_providers(spec,root,out)),{'task'})
            self.assertEqual(len(verified_USB_CPU_C_types(spec,root,out)),1)
            path.write_text('void irq(void){}\nvoid task(void){}\n')
            with self.assertRaises(ValueError):verified_noreturn_providers(spec,root,out)
            with self.assertRaises(ValueError):verified_USB_CPU_C_types(spec,root,out)
            path.write_text('__attribute__((naked)) void irq(void){}\nvoid task(int value){}\n')
            with self.assertRaises(ValueError):verified_USB_CPU_C_types(spec,root,out)

if __name__=='__main__':unittest.main()
