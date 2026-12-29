# SPDX-License-Identifier: Apache-2.0
"""Observe the old speech flag across reset and the first two ROS tasks.

Use a private guest with no NAND. Seed only IRAM and the retained fields.
No ROM edits, callback stubs, direct GUI invocations or task queue writes.
Start after boot handoff, or invoke WarmRestart from an initialized
idle-audio session. Record an early USB self-test stop separately from
an observed input reset. No claim about concurrent
speech, NAND boot code, or the physical power transition is implied.
"""
from pathlib import Path
import argparse
import json
import struct
import subprocess
from overlay_cycle import (locations, readmem, config, pin, digest,
    SPEECH, WAKE, INSTALLED, ENTRY, COPY, DECODE, GUI, TIMER, TOUCH,
    RESET, MARKER, RESTART, CLOCK_FORMAT, Guest, STOP)

COLD = 'native_system_ResetEntry'
WARM = 'native_system_WarmRestart'
WORKER = 'native_audio_Worker'
START = 'native_system_StartTasks'
WAIT = 'native_ros_twai_flg'
USB_TEST='native_usb_register_test'
USB_STOP='native_usb_halt3'
STARTUP=('native_usb_init',USB_TEST,'native_ros_sys_ini','native_ros_vcre_tsk','native_ros_sta_tsk','native_system_UnmaskInterrupts','native_ros_sys_sta','native_ros_schedule_select')
OTHER=('native_system_IdleTask','native_usb_task','native_usb_halt3','native_runtime_StopForever')
WATCH = (COLD,WARM,WORKER,START,WAIT,*STARTUP,*OTHER)
OPTIONS = ('-cpu','c33l05,exit-on-halt=off','-no-user-config','-nodefaults','-rtc',
           'base=2024-02-29T05:34:12,clock=vm','-icount','shift=0,align=off,sleep=off')

def run_case(kernel, out, loc, payload, marker, warm):
    first, end, offset = SPEECH
    low, high, source = WAKE
    stale = bytearray(payload[offset:offset+end-first])
    stale[low-first:high-first] = payload[source:source+high-low]
    assert len(stale)==10644
    guest = Guest(kernel,out,'warm' if warm else f'reset-{marker:02x}',qemu_args=OPTIONS)
    try:
        r=guest.remote
        r.sock.settimeout(18)
        vector,=struct.unpack('<I',r.read(0x2000000,4))
        assert vector==loc[COLD]
        if warm:
            # The restart command expects the stream table and worker to
            # be initialized. Start a real idle-audio session beforehand.
            gui=loc[GUI]
            assert r.command(f'Z0,{gui:x},2')=='OK'
            assert r.regs()[16]==vector
            assert r.command('c').startswith(('T05','S05'))
            assert r.regs()[16]==gui and r.regs()[18]==0x2280280
            assert r.command(f'z0,{gui:x},2')=='OK'
        for i in range(0,len(stale),192):
            r.write(first+i,bytes(stale[i:i+192]))
        r.write(MARKER,bytes([marker]))
        r.write(CLOCK_FORMAT,b'\x24')
        r.write(RESTART,b'\x55')
        r.write(INSTALLED,b'\x01')
        regs=r.regs()
        if warm:
            regs[16]=loc[WARM]
            regs[18]-=4
            r.write(regs[18],struct.pack('<I',STOP))
        else:
            regs[16]=vector
        r.setregs(regs)
        order=((COLD,) if warm else ())+ (START,*STARTUP,WORKER,WAIT,GUI,TIMER,RESET,TOUCH)
        guards=(ENTRY,COPY,DECODE,*OTHER)
        points=[loc[name] for name in (*order,*guards)]
        assert len(set(points))==len(points)
        for pc in points:
            assert r.command(f'Z0,{pc:x},2')=='OK'
        events=[]
        for key in order:
            pc=loc[key]
            try:event=r.command('c')
            except TimeoutError as exc:raise RuntimeError((warm,marker,key))from exc
            after=r.regs()
            if warm and key=='native_ros_sys_ini' and after[16]==loc[USB_STOP]:
                assert event.startswith(('T05','S05')) and after[6]==2
                reg,fifo=struct.unpack('<II',r.read(0x2319600,8))
                assert (reg,fifo) in ((0,1),(1,1))
                assert r.read(INSTALLED,1)==b'\x01'
                return dict(warm=True,initial_marker=marker,events=events,staged=digest(stale),
                            stop=USB_STOP,reason=2,register_errors=reg,fifo_errors=fifo,
                            gui_reached_after_restart=False)
            assert event.startswith(('T05','S05')) and after[16]==pc,(key,event,hex(pc),hex(after[16]))
            assert r.command(f'z0,{pc:x},2')=='OK'
            boot=r.read(MARKER,1)[0]
            flag=r.read(INSTALLED,1)[0]
            restart=r.read(RESTART,1)[0]
            clock=r.read(CLOCK_FORMAT,1)[0]
            assert boot==(0xaa if warm else marker),(key,boot)
            assert flag==(0 if key==TOUCH else 1),(key,flag)
            assert restart==(0 if key==TOUCH else 0x55),(key,restart)
            assert clock==(0xc0 if boot!=0xaa and key in (TIMER,RESET,TOUCH) else 0x24),(key,clock)
            if key==USB_TEST:
                assert after[6]==0 and r.read(0x2319600,8)==bytes(8)
            if key==WORKER:assert after[18]==0x2286280
            if key==GUI:assert after[18]==0x2280280
            if key==WAIT:
                # R6 holds the output pointer. The fifth argument follows the return PC.
                assert after[18]<after[6]<=0x2286280-4 and after[6]%4==0
                assert after[7:10]==[7,128,2] and r.read(after[18]+4,4)==bytes([255])*4
            assert readmem(r,first,end-first)==stale,key
            events.append(dict(entry=key,installed=flag,marker=boot,restart=restart,clock=clock,sp=after[18]))
        return dict(warm=warm,initial_marker=marker,events=events,staged=digest(stale),
                    stop=TOUCH,gui_reached_after_restart=True)
    finally:
        guest.close()

def run(kernel,elf,out):
    loc=locations(elf,kernel,extra=WATCH)
    payload=kernel.read_bytes()[64:]
    if elf is not None:
        assert subprocess.check_output([config.TOOLCHAIN/'llvm-objcopy.exe','-O','binary',elf,'-'])==payload
    out.mkdir(parents=True,exist_ok=False)
    rows=[run_case(kernel,out,loc,payload,m,w)for m,w in [(0x55,False),(0xaa,False),(0x55,True)]]
    assert all(row['stop']==TOUCH for row in rows[:2])
    warm_complete=rows[2]['gui_reached_after_restart']
    if warm_complete:assert rows[1]['events']==rows[2]['events'][1:]
    status='PASS_RESET_AND_RESTART' if warm_complete else 'REVIEW_WARM_USB_SELF_TEST'
    report=dict(result=status,image=pin(kernel),elf=pin(elf)if elf else None,locations=loc,
                observations=rows,driver=pin(Path(__file__)),emulator=pin(config.QEMU),
                nand_handoff=False,actual_power_cycle=False,hardware=False)
    with (out/'result.json').open('x',encoding='utf8')as f:json.dump(report,f,indent=2)
    print(status,report['image'],len(rows))

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,required=True)
    parser.add_argument('--elf',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    run(args.kernel,args.elf,args.out)
