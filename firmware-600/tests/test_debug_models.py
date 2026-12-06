"""Production CDC, USB ownership and conservative detach-time model checks."""
import ctypes as C
import _ctypes
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


def compiler():
    path=os.environ.get('BBK_NATIVE_GCC')or shutil.which('gcc')
    if not path:
        path=next((str(p)for p in (Path('C:/msys64/ucrt64/bin/gcc.exe'),Path('C:/mingw64/bin/gcc.exe'))if p.is_file()),None)
    if not path:raise RuntimeError('GCC is required for debug ownership/CDC model verification')
    return str(path)


def build(source,target,flags=()):
    cc=compiler();env=dict(os.environ);env['PATH']=str(Path(cc).parent)+os.pathsep+env.get('PATH','')
    result=subprocess.run([cc,'-std=c99','-O2','-Wall','-Wextra','-Werror',*flags,str(source),'-o',str(target)],
                          capture_output=True,text=True,env=env,timeout=60)
    if result.returncode:raise RuntimeError(result.stderr)
    return env


class CDCModelTests(unittest.TestCase):
    def test_controller_protocol_with_native_keyboard_timer(self):
        with tempfile.TemporaryDirectory()as folder:
            for enabled,keyboard in ((0,0),(1,0),(1,1)):
                target=Path(folder)/f'cdc-{enabled}-{keyboard}.exe'
                env=build(ROOT/'vendor/9288-debug/tests/usb_cdc_model.c',target,
                          [f'-DD9288_USB_PLATFORM_VERIFIED={enabled}',f'-DD9288S_TIMER_IS_KEYBOARD={keyboard}'])
                result=subprocess.run([str(target)],capture_output=True,text=True,env=env,timeout=30)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('PASS',result.stdout)


class SharedModel(unittest.TestCase):
    model=None
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();target=Path(cls.tmp.name)/(cls.model+'.dll')
        build(ROOT/'tests/debug_models'/(cls.model+'.c'),target,['-shared'])
        cls.lib=C.CDLL(str(target))
        cls.lib.model_write8.argtypes=(C.c_uint,C.c_uint)
        cls.lib.model_write32.argtypes=(C.c_uint,C.c_uint)
    @classmethod
    def tearDownClass(cls):
        if hasattr(cls,'lib'):
            if os.name=='nt':_ctypes.FreeLibrary(cls.lib._handle)
            else:_ctypes.dlclose(cls.lib._handle)
            del cls.lib
        cls.tmp.cleanup()
    def setUp(self):self.lib.model_reset()


class OwnershipTests(SharedModel):
    model='usb_platform_model'
    TASK=0x231a310+3*72
    def restored(self,state=7):
        l=self.lib
        self.assertEqual(l.usb_platform_get_state(),0)
        self.assertEqual(l.model_read8(0x300f20),0x27)
        self.assertEqual(l.model_read8(0x40273),0x44)
        self.assertEqual(l.model_read32(0x20000a8),0x200947a)
        self.assertEqual(l.model_read8(self.TASK+63),state)
        self.assertEqual(l.model_read8(0x402a6)&0x40,0x40)
        self.assertEqual(l.model_lock_depth(),0)
        self.assertEqual(l.model_nested_locks(),0)
        self.assertEqual(l.model_misc_ignored(),0)
        self.assertEqual(l.model_powerup_violations(),0)
    def test_claim_and_restore_preserves_keyboard_irq_and_sram(self):
        l=self.lib;l.model_write8(0x40283,0x44)
        self.assertEqual(l.usb_platform_claim(),0)
        self.assertEqual(l.model_read8(self.TASK+63),15)
        self.assertEqual(l.model_read8(0x40273),0x44)
        self.assertEqual(l.model_read32(0x20000a8),0x200947a)
        self.assertEqual(l.usb_platform_check(),0)
        l.model_modify_cdc()
        self.assertEqual(l.usb_platform_release(),0)
        self.restored()
        self.assertEqual(l.model_read8(0x40283),0x44,'keyboard pending event was cleared')
        self.assertEqual(l.model_sram_restored(),1)
    def test_already_suspended_task_stays_suspended_after_stop(self):
        l=self.lib;l.model_write8(self.TASK+63,8)
        self.assertEqual(l.usb_platform_claim(),0)
        self.assertEqual(l.model_calls(3),0)
        self.assertEqual(l.usb_platform_release(),0)
        self.restored(8);self.assertEqual(l.model_calls(4),0)
    def test_high_vbus_requires_detach_interval_before_restore(self):
        l=self.lib;l.model_write8(0x1000022,0x80)
        self.assertEqual(l.usb_platform_claim(),0)
        self.assertEqual(l.usb_platform_release(),1)
        self.assertEqual(l.usb_platform_finish_release(249),1)
        self.assertEqual(l.usb_platform_finish_release(250),0)
        self.restored()
    def test_three_debug_disk_cycles_keep_keyboard_live(self):
        l=self.lib
        for _ in range(3):
            self.assertEqual(l.usb_platform_claim(),0)
            self.assertEqual(l.usb_platform_check(),0)
            self.assertEqual(l.usb_platform_release(),0)
            self.restored()
    def test_active_disk_ui_refused_before_controller_writes(self):
        l=self.lib
        for address,value in ((0x238f168,1),(0x23807a4,0x2500000),(0x238086c,1)):
            with self.subTest(address=hex(address)):
                l.model_reset();l.model_write32(address,value)
                self.assertEqual(l.usb_platform_claim(),-31)
                self.assertEqual(l.model_usb_writes(),0);self.assertEqual(l.model_calls(3),0)
    def test_wrong_timer_vector_is_not_replaced(self):
        l=self.lib;l.model_write32(0x20000a8,0x2500000)
        self.assertEqual(l.usb_platform_claim(),-30)
        self.assertEqual(l.model_read32(0x20000a8),0x2500000)
        self.assertEqual(l.model_usb_writes(),0)
    def test_controller_irq_loss_is_reported(self):
        l=self.lib;self.assertEqual(l.usb_platform_claim(),0)
        l.model_write8(0x402a6,0x40)
        self.assertEqual(l.usb_platform_check(),-36)
    def test_failed_resume_keeps_usb_paused_and_keyboard_intact(self):
        l=self.lib;self.assertEqual(l.usb_platform_claim(),0)
        l.model_fail_operation(4)
        self.assertEqual(l.usb_platform_release(),-37)
        self.assertEqual(l.model_read8(0x402a6)&0x40,0)
        self.assertEqual(l.model_read8(0x40273),0x44)
        self.assertEqual(l.model_read32(0x20000a8),0x200947a)
        self.assertEqual(l.usb_platform_get_state(),5)


    def disk_paused(self):
        self.lib.model_write8(self.TASK+63,15)
        self.lib.model_write8(0x402a6,8)
    def test_disk_clock_settles_before_leaving_snooze_without_cdc_ownership(self):
        l=self.lib;self.disk_paused()
        self.assertEqual(l.usb_platform_disk_clock(),0)
        self.assertEqual(l.model_powerup_calls(),1)
        self.assertEqual(l.model_powerup_violations(),0)
        self.assertEqual(l.model_powerup_usb_reads(),0)
        self.assertEqual(l.model_usb_writes(),0)
        self.assertEqual(l.model_read8(0x300f20),0x17)
        self.assertEqual(l.usb_platform_get_state(),0)
        self.assertEqual(l.model_read8(self.TASK+63),15)
        self.assertEqual(l.model_read8(0x402a6),8)
        self.assertEqual(l.model_read8(0x40273),0x44)
        self.assertEqual(l.usb_platform_disk_clock(),0)
        self.assertEqual(l.model_powerup_calls(),2)
    def test_disk_clock_requires_exclusive_native_pause(self):
        l=self.lib
        self.assertEqual(l.usb_platform_disk_clock(),-31)
        self.assertEqual(l.model_writes(),0)
        self.disk_paused();l.model_write8(0x48124,0)
        self.assertEqual(l.usb_platform_disk_clock(),-34)
        self.assertEqual(l.model_writes(),0)
    def test_disk_clock_retry_repeats_full_wait_after_interruption(self):
        l=self.lib;self.disk_paused();l.model_powerup_failure(-204)
        self.assertEqual(l.usb_platform_disk_clock(),-204)
        self.assertEqual(l.model_read8(0x300f20),0x37)
        self.assertEqual(l.usb_platform_get_state(),0)
        self.assertEqual(l.model_usb_writes(),0)
        l.model_powerup_failure(0)
        self.assertEqual(l.usb_platform_disk_clock(),0)
        self.assertEqual(l.model_powerup_calls(),2)
        self.assertEqual(l.model_read8(0x300f20),0x17)


class DelayTests(SharedModel):
    model='usb_delay_model'
    def test_proven_delay_and_native_tick_advance(self):
        l=self.lib
        self.assertEqual(l.d88_usb_detach_delay(),0)
        self.assertEqual(l.model_last_ticks(),64)
        self.assertGreater(63*292*4096/48000000,.250)
    def test_early_wake_or_changed_clock_is_rejected(self):
        l=self.lib;l.model_set_advance(1)
        self.assertEqual(l.d88_usb_detach_delay(),-204)
        l.model_reset();l.model_mutate_during_wait(0x40190,1,1)
        self.assertEqual(l.d88_usb_detach_delay(),-204)
    def test_native_profile_or_task_context_loss_prevents_wait(self):
        l=self.lib
        for address in (0x2000200,0x2000098,0x22523f4):
            l.model_reset();l.model_write32(address,0)
            self.assertEqual(l.d88_usb_detach_delay(),-201)
            self.assertEqual(l.model_waits(),0)
        l.model_reset();l.model_set_psr(0)
        self.assertEqual(l.d88_usb_detach_delay(),-202)
        self.assertEqual(l.model_waits(),0)


if __name__=='__main__':unittest.main()
