"""Local-only native GUI/task acceptance with USB wire/controller calls stubbed.

Use smoke_sd_boot_qemu.py --debug-ui --nand <local NAND copy/source>.
No native ROS, GUI, heap, input queue, clock or task scheduling is replaced.
This is deliberately separate from the production controller/ownership models.
"""
import json,struct,time
from pathlib import Path

def exercise(r,qmp,out,kernel,touch_first=False):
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
    stubs=['usb_platform_claim','usb_platform_check',
           'usb_platform_release','usb_start','usb_attach','usb_poll','usb_get_dtr',
           'usb_get_session','usb_stop','usb_receive']
    for name in stubs:r.write(s[name],bytes.fromhex('046c4006')) # R4=0; RET, native ABI
    # Real native ROS delay proof remains in place (64 ticks >=250ms).
    base=word(0x22523f8);task=base+8*72;initial_keyboard=r.read(0x20000a8,4)
    records=[];context=None;touch_records=[];dialog_records=[];dialog_touch_records=[]
    # The controller-free test stops before the original native disk dialog.
    r.write(0x2043408,bytes.fromhex('046c4006'))
    entry,done=0x2037a6e,0x27ff000
    pen_done=done+16
    assert r.command(f'Z0,{done:x},2')=='OK'
    assert r.command(f'Z0,{pen_done:x},2')=='OK'
    def begin_native(function,args=(0,0,0,0)):
        assert r.command(f'Z0,{entry:x},2')=='OK'
        qmp('cont');time.sleep(.1);release_pen()
        if qmp('query-status')['running']:
            qmp('send-key',{'keys':[{'type':'qcode','data':'a'}],'hold-time':80})
        time.sleep(.5);qmp('stop')
        saved=list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
        assert saved[16]==entry and word(0x2319df8)==base+72,([hex(x)for x in saved],hex(word(0x2319df8)))
        assert r.command(f'z0,{entry:x},2')=='OK'
        old_stack=r.read(saved[18]-4,4)
        regs=list(saved);regs[16]=function;regs[18]-=4;regs[6:10]=list(args)
        r.write(regs[18],struct.pack('<I',done))
        assert r.command('G'+struct.pack('<21I',*regs).hex())=='OK'
        qmp('cont');time.sleep(.4)
        return saved,old_stack
    def begin_menu():return begin_native(s['usb_mode_menu'])
    def end_menu(saved,old_stack):
        qmp('stop');regs=struct.unpack('<21I',bytes.fromhex(r.command('g')))
        assert regs[16]==done,[hex(x)for x in regs]
        r.write(saved[18]-4,old_stack)
        assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
        qmp('cont');release_pen();time.sleep(.3);qmp('stop')
    def remote_input(function,args,after_accept=None):
        # Invoke only the producer (no locks/ROS calls); delivery is left to
        # the actual background task8 and native GUI1 after registers restore.
        qmp('stop')
        # Park the live worker at a real instruction boundary, not in the
        # native idle task's HALT (masking IRQs there would keep it asleep).
        park=s['d88_input_poll']
        assert r.command(f'Z0,{park:x},2')=='OK'
        qmp('cont');time.sleep(.1);qmp('stop')
        assert struct.unpack('<21I',bytes.fromhex(r.command('g')))[16]==park
        assert r.command(f'z0,{park:x},2')=='OK'
        saved=list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
        old_stack=r.read(saved[18]-4,4)
        regs=list(saved);regs[16]=s[function];regs[18]-=4
        # The producer is pure bounded RAM/code validation and scalar stores.
        # Mask IRQs only for this injected call so an RTOS switch cannot make
        # the debugger restore one task's registers into another task's TCB.
        regs[17]=0
        regs[6:10]=list(args)+[0]*(4-len(args))
        r.write(regs[18],struct.pack('<I',pen_done))
        assert r.command('G'+struct.pack('<21I',*regs).hex())=='OK'
        qmp('cont');time.sleep(.1);qmp('stop')
        returned=struct.unpack('<21I',bytes.fromhex(r.command('g')))
        assert returned[16]==pen_done and returned[4]==0,([hex(v)for v in returned],function,args)
        if after_accept:after_accept()
        r.write(saved[18]-4,old_stack)
        assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
        qmp('cont');time.sleep(.3);qmp('stop')
    def remote_pen(action,x,y):
        remote_input('d88_input_touch',(action,x,y))
        touch_records.append({'action':action,'x':x,'y':y,'accepted':True,
            'native_desktop_delivery':True})
    def check_file_dialogs():
        # Real firmware FileDialog/controls and GUI/ROS; no application loader
        # or A-file success is needed for cancellation. RAM info mirrors GB,
        # recorder and translation filters from the supplied reproduction.
        info=0x027e8000;directory=info+0x80;filter_text=info+0x100
        init=word(0x02000324+0x5bc)
        for label,pattern in [('GB','*.gb|*.gbc||'),('recorder','*.wav||'),('translation','*.txt||')]:
            saved,stack=begin_native(init);end_menu(saved,stack)
            r.write(directory,b'A:\\\0');r.write(filter_text,pattern.encode()+b'\0')
            r.write(info,struct.pack('<8I',1,1,0,255,directory,filter_text,0,0))
            saved,stack=begin_native(s['gui_file_dialog'],(0,info,0,0));qmp('stop')
            dialog=word(0x022931dc);focus=word(dialog+0xc4)
            assert dialog and focus and dialog!=focus
            assert struct.unpack('<HH',r.read(dialog,4))==(1,0x11)
            shot('escape-'+label+'-before')
            def old_focus_route():
                # Replay only the old target choice, then let the delivered
                # input module validate/post both messages on the live worker.
                for name,value in [('target',focus),('target_owner',dialog),
                                   ('target_queue',word(dialog+0xdc)),('target_kind',0x12),('target_set',1)]:
                    r.write(s[name],struct.pack('<I',value))
            remote_input('d88_input_queue',(1,),old_focus_route)
            assert word(s['stage'])==0 and word(s['last_error'])==0
            assert word(0x022931dc)==dialog,'old focus-route replay unexpectedly closed FileDialog'
            remote_input('d88_input_queue',(1,))
            for _ in range(30):
                if struct.unpack('<21I',bytes.fromhex(r.command('g')))[16]==done:break
                qmp('cont');time.sleep(.1);qmp('stop')
            returned=struct.unpack('<21I',bytes.fromhex(r.command('g')))
            assert returned[16]==done and returned[4]==2,([hex(v)for v in returned],label)
            assert word(0x022931dc)!=dialog
            assert word(s['target'])==dialog,'Escape was not addressed to the dialog'
            dialog_records.append({'filter':pattern,'scenario':label,
                'old_focus_route':'DOWN+UP completed; dialog stayed open',
                'fixed_route':'validated active main; native IDCANCEL=2',
                'dialog':hex(dialog),'focus':hex(focus),'last_error':word(s['last_error'])})
            end_menu(saved,stack)
            shot('escape-'+label+'-after')
        # Screenshot-point cancellation remains independent of key routing.
        r.write(filter_text,b'*.gb|*.gbc||\0')
        r.write(info,struct.pack('<8I',1,1,0,255,directory,filter_text,0,0))
        saved,stack=begin_native(s['gui_file_dialog'],(0,info,0,0));qmp('stop')
        dialog=word(0x022931dc)
        remote_input('d88_input_touch',(1,120,210))
        returned=struct.unpack('<21I',bytes.fromhex(r.command('g')))
        returned_on_down=returned[16]==done
        if returned_on_down:
            assert returned[4]==2
            end_menu(saved,stack)
        remote_input('d88_input_touch',(3,120,210))
        if not returned_on_down:
            for _ in range(30):
                if struct.unpack('<21I',bytes.fromhex(r.command('g')))[16]==done:break
                qmp('cont');time.sleep(.1);qmp('stop')
            returned=struct.unpack('<21I',bytes.fromhex(r.command('g')))
            assert returned[16]==done and returned[4]==2,[hex(v)for v in returned]
            end_menu(saved,stack)
        assert word(0x022931dc)!=dialog
        assert word(s['touch_down'])==word(s['touch_stage'])==0
        shot('file-dialog-touch-after')
        dialog_touch_records.append({'filter':'*.gb|*.gbc||','point':[120,210],
            'native_return':2,'touch_released':True,'method':'DOWN/UP to desktop; native Cancel hit testing'})
    # Exercise the user's first disk choice with real debug_stop and owner
    # getters, before any Debug worker/context has ever been created.
    assert word(s['debug_state'])==word(s['owner'])==word(s['debug_context'])==0
    saved,stack=begin_menu();click(45,67);qmp('stop')
    assert word(s['debug_state'])==word(s['owner'])==word(s['debug_context'])==0
    assert word(s['debug_error'])==0
    end_menu(saved,stack)
    first_disk={'Debug_started':False,'CDC_owner':0,'native_disk_boundary':'return-zero fixture'}
    for cycle in range(3):
        saved,stack=begin_menu()
        if not cycle:shot('usb-mode-menu');qmp('cont')
        click(45,83);time.sleep(3);qmp('stop')
        state,error=word(s['debug_state']),word(s['debug_error'])
        if state!=2 or error:
            shot(f'failed-start-{cycle}')
            (out/f'failed-start-{cycle}.json').write_text(json.dumps({
                'state':state,'error':error,'menu_diagnostic':r.read(s['usb_menu_diagnostic'],24).hex(),
                'pen':{hex(a):hex(word(a))for a in (0x22931dc,0x22931e0,0x22931ec,0x2380688,0x238068c,0x2380690)},
                'touch_down':word(s['touch_down']),'touch_stage':word(s['touch_stage'])},indent=2))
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
        if cycle==(0 if touch_first else 2):
            # Blank desktop: hold and move through native GUI1 without a
            # control ending the gesture on its DOWN handler.
            remote_pen(1,70,150)
            assert word(s['touch_down'])==1 and word(s['touch_stage'])==0
            remote_pen(2,80,151)
            assert word(s['touch_down'])==1 and word(s['touch_stage'])==0
            remote_pen(3,80,151)
            assert word(s['touch_down'])==word(s['touch_stage'])==0
            check_file_dialogs()
        saved,stack=begin_menu()
        if cycle==(0 if touch_first else 2):
            # This native popup activates on DOWN. Its handler stops Debug
            # before a PC UP can arrive, so worker cleanup must synthesize UP.
            remote_pen(1,45,67)
            assert word(s['touch_down'])==word(s['touch_stage'])==0
        else:click(45,67)
        # Never continue through the outer synthetic return marker: it is
        # intentionally not executable guest code. Wait only while still in
        # the native menu/stop path, then restore its caller via end_menu.
        for _ in range(30):
            if struct.unpack('<21I',bytes.fromhex(r.command('g')))[16]==done:break
            qmp('cont');time.sleep(.1);qmp('stop')
        state,error=word(s['debug_state']),word(s['debug_error'])
        assert state==4 and error==0,(cycle,state,hex(error),r.read(task,72).hex())
        assert word(0x22932e4)==0,'file service left its native desktop hook installed'
        assert r.read(task+63,1)[0]&16,'native ext_tsk did not leave task8 dormant'
        end_menu(saved,stack)
        assert r.read(0x20000a8,4)==initial_keyboard
        records.append({'cycle':cycle+1,'disk_choice':'STOPPED','task8':'native dormant',
            'keyboard_vector_unchanged':True})
    assert r.command(f'z0,{done:x},2')=='OK'
    assert r.command(f'z0,{pen_done:x},2')=='OK'
    report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],'controller_only_stubs':stubs,'first_disk_selection':first_disk,
        'other_fixture':'GUI call injected at GetMessage return; native disk dialog replaced by return-zero after Debug stop',
        'cases':records,'touch':touch_records,'touch_cycle':1 if touch_first else 3,
        'escape_file_dialogs':dialog_records,
        'file_dialog_touch':dialog_touch_records,
        'touch_acceptance':'remote desktop DOWN/MOVE/UP delivered by task8/GUI1; remote DOWN selected native popup item, original handler stopped Debug and cleanup released held pen',
        'touch_reentry_limit':{
            'status':'not accepted; physical device pending',
            'observation':'Historical alpha.12 attempt injecting remote stop in cycle1 left the next QMP physical-pen menu click unaccepted, with STOPPED/error0 and touch_down=touch_stage=0; the menu stayed open. Not reaccepted in this release.',
            'fixture':'Native menu is injected at GetMessage; the producer is injected at the worker poll boundary. The accepted three-cycle run performs remote touch in the last cycle only.',
            'conclusion':'GUI delivery and queued release are covered; mixed physical-pen input after remote-triggered stop remains unresolved and is not covered by this PASS.'},
        'screenshot':'usb-mode-menu.png','task8':r.read(task,72).hex()}
    (out/'debug-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
