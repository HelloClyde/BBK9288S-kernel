"""Real window and API-produced Task3 state while dispatch is explicitly deferred.

No codec supplier, worker progress or physical host session is substituted.
The scheduler is deliberately locked by sys_ini's real bootstrap producer;
both allocation failure and normal close execute. The real font/PEN reload
uses explicit FAT physical blocks and an empty PEN context. This is not
actual Task3 execution or a physical USB host session.
"""
import inspect,json,struct,hashlib,collections
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from gui_lifecycle_cases import initialize,HEAP,HEAP_BYTES
from gui_lifecycle_natural import active_gui
from menu_popup_probe import probe as menu_probe,CODE,STATE
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from timeout_observer import install
from test_font_reload_actual import mount
import settings_gui_fs_fixture as FS
RET_BLOCK=0x27ff020
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
U=lambda r,a:int.from_bytes(r.read(a,4),'little')
TASK_ROOT=0x231a2c8
class OpenStockUSBFontReload(RuntimeError):pass
class USBRemote(NaturalRemote):
    def command(self,text):
        result=self.remote.command(text)
        if text!='c':return result
        while True:
            regs=self.remote.regs();pc=regs[16]
            if pc in getattr(self,'blocks',{}):
                value,event=self.blocks[pc](self.remote,regs);self.owner.physical_events.append(event);regs[4]=value;regs[16]=RET_BLOCK;self.remote.setregs(regs);result=self.remote.command('c');continue
            if pc==0x2068582 and not self.allow_font_reload:
                self.failure.with_name(self.failure.stem+'-font-reload-open.json').write_text(json.dumps(dict(result='OPEN_REAL_FONT_RELOAD_FIRST_OPCODE_NOT_EXECUTED',PC=hex(pc),registers=regs,stack128=self.remote.read(regs[18],128).hex(),state=self.remote.read(STATE,32).hex(),USB_window=hex(U(self.remote,0x23807a4)),Task3=self.remote.read(TASK_ROOT+3*72,72).hex(),tail=self.real_entries[-80:]),indent=2)+'\n');raise OpenStockUSBFontReload('normal close reached unclosed font/PEN reload')
            if pc in self.negative:
                self.failure.write_text(json.dumps(dict(PC=hex(pc),registers=regs,stack128=self.remote.read(regs[18],128).hex()),indent=2)+'\n');raise AssertionError(('unclosed or old body reached',hex(pc)))
            if pc not in self.positive:return result
            if self.positive[pc]=='test:idle'and U(self.remote,STATE)>32:
                self.failure.write_text(json.dumps(dict(result='FAIL_BOUNDED_NORMAL_IDLE_DID_NOT_CLOSE_USB',registers=regs,state=self.remote.read(STATE,32).hex(),USB_window=hex(U(self.remote,0x23807a4)),tail=self.real_entries[-50:]),indent=2)+'\n');raise AssertionError('bounded USB idle callback count exceeded')
            if pc==0x2005a04:
                stride=U(self.remote,regs[18]+12)
                assert (stride+3)//4<=72,('prohibited original PutBox stride',stride)
            self.real_entries.append(dict(function=self.positive[pc],PC=pc,SP=regs[18],args=regs[6:10]))
            assert self.remote.command(f'z0,{pc:x},2')=='OK';assert self.remote.command('s').startswith(('T05','S05'));assert self.remote.command(f'Z0,{pc:x},2')=='OK';result=self.remote.command('c')
def application(out,n):
    source=inspect.getsource(menu_probe).replace('menu_popup_application.c','stock_usb_application_probe.c').replace('ENTRY(menu_test_setup)','ENTRY(stock_usb_test_run)').replace('(?:gui|runtime)','(?:gui|runtime|usb)')
    namespace=dict(menu_probe.__globals__);exec(compile(source,__file__,'exec'),namespace)
    return namespace['probe'](out,n)
def exhaust(g,n):
    r=g.remote;owned=[]
    # Consume genuine free holes first, then the tail. Do not reset a live heap.
    while True:
        count=U(r,0x231a7a0);high=U(r,0x231a794)
        free=[(U(r,high-8*(i+1)+4),U(r,high-8*(i+1)))for i in range(count)]
        holes=[(flags&~1,ptr)for flags,ptr in free if not flags&1]
        if not holes:break
        size=max(holes)[0];ptr,events=g.run(n['native_runtime_malloc'],[size]);assert ptr and not events;owned.append(ptr)
    available=U(r,0x231a79c)-U(r,0x231a798)
    if available>8:
        ptr,events=g.run(n['native_runtime_malloc'],[available-8]);assert ptr and not events;owned.append(ptr)
    assert U(r,0x231a79c)-U(r,0x231a798)==0
    return owned
def exercise(gs,ns,out,spec):
    all_values=[]
    for i,g in enumerate(gs):
        g.remote.sock.settimeout(60);old=g.remote;watch=USBRemote(old);watch.owner=g;watch.allow_font_reload='native_launcher_ReloadFontAndPen'in ns[i];assert watch.allow_font_reload;watch.failure=out/f'entry-failure-{i}.json';g.remote=watch
        observer=install(g,out/'timeout-state',str(i),implementation=i);values=[]
        try:
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            for pc in(0x20063f2,0x14,0x74,0x1584,0x20092ca,0x200947a,0x20046f0,0x2009d00):watch.negative.add(pc);watch.add(pc)
            watch.negative.add(ns[i]['native_usb_task']);watch.add(ns[i]['native_usb_task'])
            observe=('native_usb_disk','native_audio_GetStatus','native_audio_CloseAll','native_ros_sys_ini','native_ros_vcre_tsk','native_ros_sta_tsk','native_ros_rsm_tsk','native_ros_sus_tsk','native_ros_schedule','native_gui_InitGUI','native_gui_TerminateGUI','native_gui_CreateMainWindow','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_gui_PostMessage','native_gui_GetMessage','native_gui_SendMessage','native_launcher_usb_panel_proc','native_runtime_malloc','native_runtime_free','native_launcher_ReloadFontAndPen','native_pen_UnloadFile','native_fs_fopen','native_fs_fclose','native_fs_access')
            for name in observe:watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
            for name,at in spec['imports'].items():
                at=int(at,0)
                if 0x2000e54<=at<0x2099016 and at not in(FS.BLOCK_READ,FS.BLOCK_WRITE)and at not in watch.positive:watch.positive[at]='native-import:'+name;watch.add(at)
            if not i:watch.positive[0x2005a04]='native_gui_packed2_PutBox';watch.add(0x2005a04)
            g.initialized_data_module=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())][i]
            watch.add(0x2068582)
            for at in(FS.BLOCK_READ,FS.BLOCK_WRITE):watch.add(at)
            for mode in('malloc-failure','normal-exit'):
                initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,mode)
                # Mount inputs before sys_ini produces all ROS state. The
                # fixture's legacy reset span includes the TCB arena.
                g.physical_events=[];watch.blocks=mount(g,True,True)
                assert U(watch,0x2305f70)==0,'PEN context must be genuinely empty in this scope'
                raw,app=application(out/f'app-{i}-{mode}',ns[i]);watch.write(CODE,raw);watch.write(STATE,bytes(32))
                watch.positive[app['stock_usb_test_idle']]='test:idle';watch.add(app['stock_usb_test_idle'])
                # Produce both real TCBs, initial frames and suspended Task3
                # exclusively through the real ROS APIs while sys_ini defers
                # dispatch. No TCB/current/frame values are written by Python.
                g.run(ns[i]['native_ros_sys_ini'],[])
                for ident,entry in((3,ns[i]['native_usb_task']),(1,app['stock_usb_test_run'])):
                    assert g.run(ns[i]['native_ros_vcre_tsk'],[ident,entry,8,0x2740000+ident*0x4000])[0]==0
                    assert g.run(ns[i]['native_ros_sta_tsk'],[ident,0])[0]==0
                assert g.run(ns[i]['native_ros_sus_tsk'],[3])[0]==0
                assert watch.read(0x2319e01,1)==b'\3' and watch.read(TASK_ROOT+3*72+63,1)==b'\13'
                # Empty records are declared component inputs, not AudioOpen.
                streams=bytearray(640)
                for slot in range(10):struct.pack_into('<I',streams,slot*64+4,0xffffffff)
                watch.write(0x231962c,streams);watch.write(0x23198ac,W(0xffffffff));watch.write(0x22f8b74,bytes(44));watch.write(0x238086c,b'\0')
                previous=g.run(app['stock_usb_test_install'],[])[0]
                baseline=watch.read(0x231a790,20).hex();pad=exhaust(g,ns[i])if mode=='malloc-failure'else[]
                before=len(watch.real_entries);open_reload=False
                try:result,events=g.run(app['stock_usb_test_run'],[]);assert not events
                except OpenStockUSBFontReload:
                    assert mode=='normal-exit';result=None;open_reload=True
                trace=watch.real_entries[before:];assert any(e['function']=='native_usb_disk'for e in trace)
                remaining=[e for e in trace if e['function'].startswith('native-import:')];assert not remaining,remaining
                idle=list(struct.unpack('<5I',watch.read(STATE,20)))
                if mode=='normal-exit':
                    assert not open_reload and result==0 and idle[0] and idle[2]==ns[i]['native_launcher_usb_panel_proc']
                    assert U(watch,0x23807a4)==0 and watch.read(0x2380009,1)==b'\1' and watch.read(0x2380000,1)==b'\1'
                    assert sum(e['function']=='native_launcher_ReloadFontAndPen'for e in trace)==1
                else:
                    assert result==0xffffffff and not idle[0]
                    assert U(watch,0x23807a4)==0xffffffff and watch.read(0x2380009,1)==b'\0' and watch.read(0x2380000,1)==b'\0'
                assert watch.read(TASK_ROOT+3*72+63,1)==b'\13'
                tcb=watch.read(TASK_ROOT+3*72,72);assert U(watch,TASK_ROOT+3*72+24)==ns[i]['native_usb_task']
                for ptr in reversed(pad):g.run(ns[i]['native_runtime_free'],[ptr])
                if mode=='malloc-failure':assert watch.read(0x231a790,20).hex()==baseline
                if not open_reload:watch.write(0x2293144,W(previous))
                value=dict(mode=mode,result=result,idle_count=idle[0],actual_USB_proc_witness=bool(idle[2])if mode=='normal-exit'else False,task3_state=tcb[63],standby=watch.read(0x2380009,1).hex(),alarm=watch.read(0x2380000,1).hex(),heap_before=baseline,heap_after_product=watch.read(0x231a790,20).hex(),physical_blocks=list(g.physical_events),empty_PEN_context=U(watch,0x2305f70)==0,front=watch.read(0x3c2580,9600).hex(),providers=dict(collections.Counter(e['function']for e in trace)))
                # The font handle is a legitimate product owner after return.
                # Capture it before separate test teardown closes it via C.
                handle=U(watch,0x2380488);value['font_owner_after_return']=bool(handle)
                if handle:
                    g.run(ns[i]['native_fs_fclose'],[handle]);watch.write(0x2380488,W(0))
                value['font_owner_released_only_by_test_teardown']=bool(handle)
                if not open_reload:g.run(ns[i]['native_gui_TerminateGUI'],[])
                assert U(watch,0x231a7a0)==0,'cannot reset a live GUI/font heap'
                value['normal_close_stopped_before_unrestored_font_reload']=open_reload
                value['shutdown_heap']=watch.read(0x231a790,20).hex()if not open_reload else None;values.append(value)
                (out/f'implementation-{i}.json').write_text(json.dumps(values,indent=2)+'\n');(out/f'entries-{i}-{mode}.json').write_text(json.dumps(trace,indent=2)+'\n')
                print('STOCK_USB',i,mode,'EXECUTED',flush=True)
            all_values.append(values)
        finally:
            observer.close();g.remote=old
    semantic=[[{k:v for k,v in row.items()if k!='providers'}for row in values]for values in all_values]
    assert semantic[0]==semantic[1]==semantic[2],'USB application scoped state/pixels differ; raw traces retained separately'
    report=dict(result='PASS_STOCK_USB_MALLOC_FAILURE_AND_NORMAL_GUI_EXIT_EMPTY_PEN_COMPONENT',case_count=2,closed_cases=2,normal_exit_open_at=None,font_reload_first_opcode_executed=True,all_three_implementations=True,actual_ROS_TCB_and_frame_producers=True,actual_task3_execution_or_USB_host_session=False,dispatch_deferred_by_real_sys_ini=True,active_audio_or_codec_domain_verified=False,loaded_PEN_model_verified=False,physical_block_suppliers_restored=False,allocation_failure_preserves_original_disabled_standby_alarm_quirk=True,whole_system_C_complete=False)
    (out/'stock-USB-validation.json').write_text(json.dumps(report,indent=2)+'\n');return all_values[0]
if __name__=='__main__':
    import sys
    D.exercise=exercise;D.main(guest_options_for_guest=lambda out,name:dict(qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/(name+'-IRQ.log')))))
    leaf=sys.argv[sys.argv.index('--out')+1]if '--out'in sys.argv else'oracle-first'
    logs=[D.A/leaf/(name+'-IRQ.log')for name in('original','linked','moved')]
    assert all(p.read_bytes()==b''for p in logs)
    (D.A/leaf/'IRQ-LOGS.json').write_text(json.dumps(dict(result='PASS_ZERO_IRQ_AFTER_OWNED_PROCESS_CLEANUP'),indent=2)+'\n')
