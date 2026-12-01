"""Local-only native GUI/task acceptance with USB wire/controller calls stubbed.

Use smoke_sd_boot_qemu.py --debug-ui --nand <local NAND copy/source>.
No native ROS, GUI, heap, input queue, clock or task scheduling is replaced.
This is deliberately separate from the production controller/ownership models.
"""
import json,struct,time
from pathlib import Path

def exercise(r,qmp,out,kernel):
    meta=json.loads(kernel.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()}
    def word(addr):return struct.unpack('<I',r.read(addr,4))[0]
    pen_down=False
    def release_pen():
        nonlocal pen_down
        if pen_down and qmp('query-status')['running']:
            qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]})
            pen_down=False
    def click(x,y):
        nonlocal pen_down
        qmp('input-send-event',{'events':[
            {'type':'abs','data':{'axis':'x','value':x*32767//159}},
            {'type':'abs','data':{'axis':'y','value':y*32767//239}},
            {'type':'btn','data':{'button':'left','down':True}}]})
        pen_down=True;time.sleep(.2);release_pen();time.sleep(.5)
    def shot(name):
        qmp('stop');qmp('screendump',{'filename':str((out/(name+'.ppm')).resolve())})
        from PIL import Image
        Image.open(out/(name+'.ppm')).save(out/(name+'.png'))
    stubs=['usb_platform_claim','usb_platform_check','usb_platform_get_state',
           'usb_platform_release','usb_start','usb_attach','usb_poll','usb_get_dtr',
           'usb_get_session','usb_stop','usb_receive']
    for name in stubs:r.write(s[name],bytes.fromhex('046c4006')) # R4=0; RET, native ABI
    # Real native ROS delay proof remains in place (64 ticks >=250ms).
    base=word(0x22523f8);task=base+8*72;initial_keyboard=r.read(0x20000a8,4)
    records=[];context=None
    # The controller-free test stops before the original native disk dialog.
    r.write(0x2043408,bytes.fromhex('046c4006'))
    entry,done=0x2037a6e,0x27ff000
    assert r.command(f'Z0,{done:x},2')=='OK'
    def begin_menu():
        assert r.command(f'Z0,{entry:x},2')=='OK'
        qmp('cont');time.sleep(.1);release_pen()
        if qmp('query-status')['running']:
            qmp('send-key',{'keys':[{'type':'qcode','data':'a'}],'hold-time':80})
        time.sleep(.5);qmp('stop')
        saved=list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
        assert saved[16]==entry and word(0x2319df8)==base+72,([hex(x)for x in saved],hex(word(0x2319df8)))
        assert r.command(f'z0,{entry:x},2')=='OK'
        old_stack=r.read(saved[18]-4,4)
        regs=list(saved);regs[16]=s['usb_mode_menu'];regs[18]-=4;regs[6:10]=[0]*4
        r.write(regs[18],struct.pack('<I',done))
        assert r.command('G'+struct.pack('<21I',*regs).hex())=='OK'
        qmp('cont');time.sleep(.4)
        return saved,old_stack
    def end_menu(saved,old_stack):
        qmp('stop');regs=struct.unpack('<21I',bytes.fromhex(r.command('g')))
        assert regs[16]==done,[hex(x)for x in regs]
        r.write(saved[18]-4,old_stack)
        assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
        qmp('cont');release_pen();time.sleep(.3);qmp('stop')
    for cycle in range(3):
        saved,stack=begin_menu()
        if not cycle:shot('usb-mode-menu');qmp('cont')
        click(45,83);time.sleep(3);qmp('stop')
        state,error=word(s['debug_state']),word(s['debug_error'])
        assert state==2 and error==0,(cycle,state,hex(error),r.read(task,72).hex())
        assert word(0x22932e4)!=0,'file service did not acquire the native desktop hook'
        current=word(s['debug_context'])
        if context is None:context=current
        assert current==context,'restarting Debug leaked/replaced its context'
        polls=word(s['debug_polls']);assert polls>0
        end_menu(saved,stack)
        assert word(s['debug_polls'])>polls,'background service did not run after the menu returned'
        if not cycle:shot('usb-debug-running')
        records.append({'cycle':cycle+1,'start':'RUNNING','polls':word(s['debug_polls']),
            'task8_priority':r.read(task+61,1)[0]+1,'context':hex(context)})
        saved,stack=begin_menu();click(45,67);time.sleep(1);qmp('stop')
        state,error=word(s['debug_state']),word(s['debug_error'])
        assert state==4 and error==0,(cycle,state,hex(error),r.read(task,72).hex())
        assert word(0x22932e4)==0,'file service left its native desktop hook installed'
        assert r.read(task+63,1)[0]&16,'native ext_tsk did not leave task8 dormant'
        end_menu(saved,stack)
        assert r.read(0x20000a8,4)==initial_keyboard
        records.append({'cycle':cycle+1,'disk_choice':'STOPPED','task8':'native dormant',
            'keyboard_vector_unchanged':True})
    assert r.command(f'z0,{done:x},2')=='OK'
    report={'scope':__doc__,'controller_only_stubs':stubs,
        'other_fixture':'GUI call injected at GetMessage return; native disk dialog replaced by return-zero after Debug stop',
        'cases':records,'screenshot':'usb-mode-menu.png','task8':r.read(task,72).hex()}
    (out/'debug-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
