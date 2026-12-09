"""Cold-boot the candidate without an SD card, using an isolated NAND copy.

This checks startup/A-volume regression only. QEMU has no TSW600 SD model.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import time

import config
from model_fixture import inject_loader

from verify_backlight_qemu import Remote
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME

ROOT=Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--qemu',type=Path,default=config.QEMU)
    p.add_argument('--kernel',type=Path,default=BUILD_DIR/(CANDIDATE_NAME+'.bin'))
    p.add_argument('--nand',type=Path,default=config.NAND)
    p.add_argument('--output-dir',type=Path)
    p.add_argument('--leave-card-pin',action='store_true',help='Leave the default card GPIO untouched')
    p.add_argument('--loader-fixture',action='store_true',help='Inject the captured loader signature for a controlled 600 branch boot')
    p.add_argument('--resets',type=int,default=0,choices=range(0,4),help='Additional QEMU warm reset observations')
    p.add_argument('--debug-ui',action='store_true',help='Exercise mode popup and native background scheduling with controller-only stubs')
    p.add_argument('--system-info-ui',action='store_true',help='Exercise the native system version page')
    p.add_argument('--runtime-settings-ui',action='store_true',help='Exercise extended settings and native boot media with a sector fixture')
    p.add_argument('--task-manager-ui',action='store_true',help='Exercise the native tools icon and task manager with Debug cleanup')
    p.add_argument('--manager-ui',action='store_true',help='Exercise the new builtin resource manager GUI and native input dialogs')
    p.add_argument('--theme-ui',action='store_true',help='Exercise XP-gray native start menu and shared control states')
    p.add_argument('--debug-touch-first',action='store_true',help='Diagnostic: reproduce unresolved QMP pen/menu reentry after remote stop in cycle1; requires --debug-ui')
    p.add_argument('--disk-task',action='store_true',help='Exercise real USB task wait/suspend/event reentry after boot')
    p.add_argument('--expect-disk-stall',action='store_true',help='Record the old resume-without-event stall')
    p.add_argument('--expect-suspend-stall',action='store_true',help='Record the alpha.8 bus-suspend-loop stall')
    p.add_argument('--skip-calibration-input',action='store_true',help='Observe cold startup without sending calibration taps')
    p.add_argument('--skip-launcher-probe',action='store_true',help='Keep an independent GUI guest on home; omit the unrelated Dictionary/A-volume launch probe')
    a=p.parse_args()
    if a.theme_ui and (a.runtime_settings_ui or a.task_manager_ui or a.debug_ui or a.manager_ui or a.system_info_ui or a.disk_task):
        p.error('Use an independent cold guest for --theme-ui')
    if a.runtime_settings_ui and (a.task_manager_ui or a.debug_ui or a.manager_ui or a.system_info_ui or a.disk_task):
        p.error('Use an independent cold guest for --runtime-settings-ui')
    if a.task_manager_ui and (a.debug_ui or a.manager_ui or a.system_info_ui or a.disk_task):
        p.error('Use an independent cold guest for --task-manager-ui: the other UI/USB fixtures alter native connection/input state')
    out=a.output_dir or a.kernel.parent;out.mkdir(parents=True,exist_ok=True)
    copy=out/'independent-test-nand.raw'
    if copy.resolve()==a.nand.resolve():raise ValueError('NAND input must not be the test copy')
    before=hashlib.sha256(a.nand.read_bytes()).hexdigest()
    shutil.copyfile(a.nand,copy)
    gp,qp=free_port(),free_port();r=None;qs=None
    env=dict(os.environ);env['PATH']=str(a.qemu.parent)+os.pathsep+env.get('PATH','')
    with (out/'boot-qemu.log').open('w') as log:
        q=subprocess.Popen([str(a.qemu),'-M',f'bbk9288s,nand-image={copy.as_posix()}',
                            '-kernel',str(a.kernel),'-cpu','c33l05,exit-on-halt=off',
                            '-S','-no-shutdown','-display','none','-serial','none','-monitor','none',
                            '-gdb',f'tcp:127.0.0.1:{gp}','-qmp',f'tcp:127.0.0.1:{qp},server=on,wait=off'],
                           stdout=subprocess.DEVNULL,stderr=log,env=env,
                           creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline=time.monotonic()+10
            while True:
                try:r=Remote(gp);qs=socket.create_connection(('127.0.0.1',qp),timeout=5);break
                except ConnectionRefusedError:
                    if q.poll() is not None or time.monotonic()>deadline:raise
                    time.sleep(.05)
            stream=qs.makefile('rwb',buffering=0);json.loads(stream.readline())
            def qmp(name,args=None):
                message={'execute':name}
                if args:message['arguments']=args
                stream.write(json.dumps(message).encode()+b'\n')
                while True:
                    response=json.loads(stream.readline())
                    if 'return'in response:return response['return']
                    if 'error'in response:raise RuntimeError(response)
            qmp('qmp_capabilities')
            if a.loader_fixture:inject_loader(r)
            if not a.leave_card_pin:r.write(0x300f46,b'\x04')
            qmp('cont');time.sleep(2)
            # Complete native first-boot three-point calibration via the
            # normal QEMU absolute-pointer input (no guest RAM injection).
            for x,y in (() if a.skip_calibration_input else ((16,24),(144,216),(80,120))):
                events=[{'type':'abs','data':{'axis':'x','value':x*32767//159}},
                        {'type':'abs','data':{'axis':'y','value':y*32767//239}},
                        {'type':'btn','data':{'button':'left','down':True}}]
                qmp('input-send-event',{'events':events});time.sleep(.4)
                qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]})
                time.sleep(.6)
            time.sleep(2)
            # Open Dictionary from the native launcher to exercise lazy
            # A-volume initialization/application loading after calibration.
            if not a.skip_launcher_probe:
                qmp('input-send-event',{'events':[
                    {'type':'abs','data':{'axis':'x','value':16*32767//159}},
                    {'type':'abs','data':{'axis':'y','value':36*32767//239}},
                    {'type':'btn','data':{'button':'left','down':True}}]})
                time.sleep(.4)
                qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]})
            time.sleep(3)
            if q.poll() is not None:raise RuntimeError(f'QEMU exited {q.returncode}; see {out}/boot-qemu.log')
            status=qmp('query-status');qmp('stop')
            ppm=out/'boot-no-card.ppm';qmp('screendump',{'filename':str(ppm.resolve())})
            disk_task=None
            if a.disk_task:
                from test_disk_task_runtime_qemu import exercise
                disk_task=exercise(r,qmp,out,a.kernel,a.expect_disk_stall,a.expect_suspend_stall)
            debug_ui=None
            manager_ui=None
            system_info_ui=None
            if a.system_info_ui:
                from test_system_info_runtime_qemu import exercise
                system_info_ui=exercise(r,qmp,out,a.kernel)
            if a.manager_ui:
                from test_manager_runtime_qemu import exercise
                manager_ui=exercise(r,qmp,out,a.kernel)
            if a.debug_ui:
                from test_debug_runtime_ui_qemu import exercise
                debug_ui=exercise(r,qmp,out,a.kernel,touch_first=a.debug_touch_first)
            if a.runtime_settings_ui:
                from test_runtime_settings_ui_qemu import exercise
                exercise(r,qmp,out,a.kernel)
            theme_ui=None
            if a.theme_ui:
                from test_theme_runtime_qemu import exercise
                theme_ui=exercise(r,qmp,out,a.kernel)
            task_manager_ui=None
            if a.task_manager_ui:
                from test_task_manager_runtime_qemu import exercise
                task_manager_ui=exercise(r,qmp,out,a.kernel,launcher_probe_skipped=a.skip_launcher_probe)
            regs=struct.unpack('<21I',bytes.fromhex(r.command('g')))
            state=r.read(0x2415000,32).hex()
            ready=struct.unpack('<I',r.read(0x2391888,4))[0]
            vector=struct.unpack('<I',r.read(0x2000000,4))[0]
            def word(address):return struct.unpack('<I',r.read(address,4))[0]
            task_base=word(0x22523f8)
            native_debug_profile={
                'task_base':hex(task_base),
                'task_aliases':[hex(word(addr))for addr in (0x2252428,0x2252430,0x225243c,0x2252440)],
                'current_task':hex(word(0x2319df8)),
                'task3':r.read(task_base+3*72,72).hex(),
                'task8':r.read(task_base+8*72,72).hex(),
                'tick_factor':word(0x22523f4),'tick_low':word(0x2319e08),
                'keyboard_vector':hex(word(0x20000a8)),'clock_vector':hex(word(0x2000098)),
                'timer_config':{hex(addr):r.read(addr,size).hex()for addr,size in (
                    (0x40149,1),(0x48192,2),(0x48196,1),(0x40273,1),(0x40278,1),
                    (0x40180,2),(0x40190,1),(0x300f20,1),(0x300f35,1),
                    (0x48133,1),(0x48132,1),(0x48124,1),(0x4812e,1))},
                'native_usb_ui':[hex(word(addr))for addr in (0x238f168,0x23807a4)],
                'native_usb_connected':r.read(0x238086c,1).hex(),
            }
            report={'scope':'cold boot + calibration, native NAND/RTOS; screenshot needs visual review','launcher_probe_skipped':a.skip_launcher_probe,
                    'card_pin':'untouched' if a.leave_card_pin else 'forced absent',
                    'captured_loader_fixture_injected':a.loader_fixture,
                    'cached_board':struct.unpack('<I',r.read(0x2415000+668,4))[0],
                    'kernel_sha256':hashlib.sha256(a.kernel.read_bytes()).hexdigest(),
                    'qemu_sha256':hashlib.sha256(a.qemu.read_bytes()).hexdigest(),
                    'nand_input_sha256':before,'A_ready':ready,'A_errno':word(0x2308aa0),'pc':hex(regs[16]),'state':state,'status':status,'task_manager_ui':task_manager_ui,
                    'screenshot':ppm.name,'native_debug_profile':native_debug_profile,'debug_ui':debug_ui,'disk_task':disk_task,'manager_ui':manager_ui,'system_info_ui':system_info_ui,'theme_ui':theme_ui}
            metadata=json.loads(a.kernel.with_suffix('.json').read_text())if a.kernel.with_suffix('.json').is_file()else{}
            symbols=metadata.get('symbols',{})
            report['usb_startup_state']={name:word(int(symbols[name],16))for name in
                ('debug_state','debug_error','debug_stop_requested','usb_disk_error','usb_disk_prepares','owner')if name in symbols}
            if 'owner'in symbols:
                report['usb_startup_state']['owner_error']=word(int(symbols['owner'],16)+4)
            if 'calibration_diagnostic'in metadata.get('symbols',{}):
                address=int(metadata['symbols']['calibration_diagnostic'],16)
                report['calibration_diagnostic']=list(struct.unpack('<11I',r.read(address,44)))
                report['calibration_sram']=r.read(0x3fcc,12).hex()
                report['calibration_input_sent']=not a.skip_calibration_input
            assert hashlib.sha256(a.nand.read_bytes()).hexdigest()==before,'original NAND changed'
            assert vector==0x200468a,report
            meta=json.loads(a.kernel.with_suffix('.json').read_text()) if a.kernel.with_suffix('.json').is_file() else {}
            if meta.get('target') in ('tsw600','auto'):
                assert r.read(0x2415000,4)==bytes(4),'B mounted during A-only boot'
            (out/'boot-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
            resets=[]
            for index in range(a.resets):
                qmp('system_reset');time.sleep(.2);qmp('cont');time.sleep(8)
                reset_status=qmp('query-status');qmp('stop')
                reset_vector=struct.unpack('<I',r.read(0x2000000,4))[0]
                reset_regs=struct.unpack('<21I',bytes.fromhex(r.command('g')))
                reset_ppm=out/f'warm-reset-{index+1}.ppm'
                qmp('screendump',{'filename':str(reset_ppm.resolve())})
                resets.append({'reset':index+1,'reset_vector':hex(reset_vector),
                    'pc':hex(reset_regs[16]),'status':reset_status,'screenshot':reset_ppm.name,
                    'acceptance':'observation only; not a physical warm-reset test. Board loader assigns initial PC during machine initialization, not QMP system_reset.'})
            report['warm_resets']=resets
            (out/'boot-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
            # A init is lazy and depends on launcher/application interaction.
            # Preserve its observed value; do not call a screenshot an A I/O test.
            print(f'Captured cold boot A_ready={ready}; visually inspect {ppm}; no A-file I/O acceptance')
        finally:
            if r:r.sock.close()
            if qs:qs.close()
            if q.poll() is None:q.terminate()
            q.wait(timeout=10)


if __name__=='__main__':main()
