"""Original and two complete linked images; real GUI/FS/modal consumers.

Only explicit FAT physical blocks are supplied. PEN has an empty context;
the GUI dispatch word is a declared component input, not LoadFile provenance.
"""
from pathlib import Path
import argparse,collections,hashlib,inspect,json,struct,sys
import messagebox_integration_harness as D
from test_settings_actual_gui import SettingsTrace
from gui_lifecycle_cases import initialize,U,W
from gui_lifecycle_natural import active_gui
from menu_popup_probe import probe as menu_probe,CODE,STATE
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from timeout_observer import install
from guest_cleanup import cleanup_resources,finish_cleanup
import settings_gui_fs_fixture as FS
from test_c_recovery import STOP
RET=0x27ff020
def sha(b):return hashlib.sha256(b).hexdigest()
class FontTrace(SettingsTrace):
    def command(self,text):
        if text!='c':return self.remote.command(text)
        reply=self.remote.command(text)
        for _ in range(200000):
            v=self.remote.regs();pc=v[16]
            if pc in self.negative:
                self.failure.write_text(json.dumps(dict(result='OPEN_OR_PROHIBITED_ENTRY',PC=hex(pc),registers=v,stack128=self.read(v[18],128).hex()),indent=2)+'\n');raise AssertionError(('unclosed entry',hex(pc)))
            if pc in self.blocks:
                value,event=self.blocks[pc](self.remote,v);self.owner.physical_events.append(event);v[4]=value;v[16]=RET;self.remote.setregs(v);reply=self.remote.command('c');continue
            if pc not in self.positive:return reply
            if pc==0x2005a04:
                stride=U(self.remote,v[18]+12);assert (stride+3)//4<=72,('original PutBox capacity guard',stride)
            self.entries.append(dict(function=self.positive[pc],PC=pc,SP=v[18],args=v[6:10]))
            assert self.remote.command(f'z0,{pc:x},2')=='OK';assert self.remote.command('s').startswith(('T05','S05'));assert self.remote.command(f'Z0,{pc:x},2')=='OK';reply=self.remote.command('c')
        raise AssertionError('bounded font caller observer exceeded')
def application(out,n):
    source=inspect.getsource(menu_probe).replace('menu_popup_application.c','font_reload_application.c').replace('ENTRY(menu_test_setup)','ENTRY(font_reload_test_setup)').replace('(?:gui|runtime)','(?:gui|runtime|launcher|fs|pen)')
    namespace=dict(menu_probe.__globals__);exec(compile(source,__file__,'exec'),namespace);return namespace['probe'](out,n)
def mount(g,font,pen):
    blocks=FS.mount(g,bytes(28));disk=g.fs_model.model['disk'];fat=bytearray(512);fat[:3]=bytes.fromhex('f0ffff')
    for c in(2,3,4,5):
        at=c*3//2
        if c&1:fat[at]=(fat[at]&15)|240;fat[at+1]=255
        else:fat[at]=255;fat[at+1]=(fat[at+1]&240)|15
    disk[20]=bytes(fat)
    root=FS.short(b'\xcf\xb5\xcd\xb3       ',16,2,0);disk[40]=root+bytes(512-len(root))
    directory=FS.short(b'.          ',16,2,0)+FS.short(b'..         ',16,0,0)+FS.short(b'\xca\xfd\xbe\xdd       ',16,3,0);disk[42]=directory+bytes(512-len(directory))
    directory=FS.short(b'.          ',16,3,0)+FS.short(b'..         ',16,2,0)
    if font:directory+=FS.short(b'HZK_LIB BIN',32,4,512)
    if pen:directory+=FS.short(b'PEN     LIB',32,5,512)
    disk[43]=directory+bytes(512-len(directory));disk[44]=bytes([0x54])*512;disk[45]=bytes([0x50])*512
    return blocks
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='font-reload-r1');args=parser.parse_args();out=D.A/args.out;out.mkdir()
    F=D.F;spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());images=[D.config.SOURCE,F/'build/system-linked/kernel-system-C.bin',F/'build/system-moved/kernel-system-C.bin']
    modules=[None,*[json.loads((p.parent/'C/C-probe.json').read_text())for p in images[1:]]]
    ns=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('C_support',{}),**m.get('CPU_labels',{})})for m in modules[1:]]];ns=[expand_provider_aliases(spec,n)for n in ns]
    cases=[dict(font=f,pen=p,old=o,dispatch=s)for f,p,o,s in((1,1,0,0),(1,1,1,1),(0,1,0,0),(1,0,0,0),(1,0,1,1),(0,0,0,0),(0,0,0,0xffffffff))]
    (out/'inputs.json').write_text(json.dumps(cases,indent=2)+'\n');gs=[];observers=[];values=[];ownership=[]
    try:
        for i,(image,module,n)in enumerate(zip(images,modules,ns)):
            g=D.OracleGuest(image,out,('original','linked','moved')[i],qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/f'IRQ-{i}.log')));gs.append(g);g.remote.sock.settimeout(60)
            body=image.read_bytes()[64:];assert g.remote.read(0x2000000,len(body))==body
            if module:assert sha(image.read_bytes())==json.loads(image.with_suffix('.json').read_text())['output_sha256']and int(module['address'],0)==(0x2396000 if i==1 else 0x2397000)
            else:assert sha(image.read_bytes())==spec['source_sha256']
            ownership.append(dict(role=i,PID=g.process.pid,kernel=str(image),kernel_sha256=sha(image.read_bytes()),module_address=module['address']if module else None,complete_initial_image_equal=True,ROM_or_module_written=False))
            g.initialized_data_module=module;g.physical_events=[];watch=FontTrace(g.remote);watch.owner=g;watch.failure=out/f'guard-{i}.json';g.remote=watch
            if i:watch.negative.update(int(f['start'],0)for f in spec['functions'])
            watch.negative.update((0x20063f2,0x14,0x74,0x1584,0x20092ca))
            for name,at in spec['imports'].items():
                at=int(at,0)
                if 0x2000e54<=at<0x2099016 and at not in(FS.BLOCK_READ,FS.BLOCK_WRITE):watch.negative.add(at)
            for at in watch.negative:watch.add(at)
            observe=('native_launcher_ReloadFontAndPen','native_pen_UnloadFile','native_fs_fopen','native_fs_fclose','native_fs_access','native_gui_MessageBox','native_gui_messagebox_Proc','native_gui_GetMessage','native_gui_PostMessage','native_gui_CreateMainWindow','native_gui_DestroyMainWindow','native_runtime_malloc','native_runtime_free')
            for name in observe:watch.positive[n[name]]=name;watch.add(n[name])
            for at in(FS.BLOCK_READ,FS.BLOCK_WRITE):watch.add(at)
            if not i:watch.positive[0x2005a04]='native_gui_packed2_PutBox';watch.add(0x2005a04)
            g.void_entries={n[f['name']]for f in spec['functions']if f['return']=='void'}
            observers.append(install(g,out/'timeout-state',str(i),implementation=i))
            raw,app=application(out/f'application-{i}',n);watch.write(CODE,raw);g.void_entries.update(app[name]for name in('font_reload_test_call','font_reload_test_cleanup'))
            rows=[]
            for number,case in enumerate(cases):
                print('FONT_RELOAD_START',i,number,case,flush=True)
                # A full moved image is another linked initializer source;
                # mode1 performs no ROM source fixture or RAM output repair.
                initialize(g,n,spec,0 if not i else 1);active_gui(g,n,i,spec,out,f'case-{number}')
                watch.blocks=mount(g,case['font'],case['pen']);watch.write(STATE,bytes(64))
                assert U(watch,0x2305f70)==0,'only empty PEN-context domain is selected'
                watch.write(0x2380730,W(case['dispatch']))
                before=watch.read(0x231a790,20).hex()
                h,events=g.run(app['font_reload_test_setup'],[]);assert h not in(0,0xffffffff)and not events
                if case['old']:assert g.run(app['font_reload_test_open_old'],[])[0]
                prior=len(watch.entries);result,events=g.run(app['font_reload_test_call'],[h]);assert result is None and not events
                entries=watch.entries[prior:];counts=collections.Counter(e['function']for e in entries);assert counts['native_launcher_ReloadFontAndPen']==1
                assert counts['native_gui_MessageBox']==int(not case['font'])+int(not case['pen'])
                assert counts['native_pen_UnloadFile']==int(not case['pen']and not case['dispatch'])
                handle=U(watch,0x2380488);assert bool(handle)==bool(case['font'])
                status=U(watch,0x2380730);assert status==(0xffffffff if not case['pen']and not case['dispatch']else case['dispatch'])
                idle=list(struct.unpack('<8I',watch.read(STATE,32)))
                value=dict(input=case,font_open=bool(handle),font_file=watch.read(handle,80).hex()if handle else None,pen_dispatch=status,pen_loaded=U(watch,0x2305f70),modal_calls=counts['native_gui_MessageBox'],unload_calls=counts['native_pen_UnloadFile'],caller_completed=idle[7],front=watch.read(0x3c2580,9600).hex(),disk={str(k):sha(v)for k,v in sorted(g.fs_model.model['disk'].items())},physical_block_events=list(g.physical_events))
                g.run(app['font_reload_test_cleanup'],[]);value['heap_before_parent']=before;value['cleanup_heap']=watch.read(0x231a790,20).hex();value['cleanup_raw_equal_pre_parent']=value['cleanup_heap']==before
                g.run(n['native_gui_TerminateGUI'],[]);value['shutdown_heap']=watch.read(0x231a790,20).hex();rows.append(value)
                (out/f'implementation-{i}.json').write_text(json.dumps(rows,indent=2)+'\n');(out/f'entries-{i}-{number}.json').write_text(json.dumps(entries,indent=2)+'\n')
                assert U(watch,0x231a7a0)==0,'TerminateGUI retains an unproven owner; do not reset this live heap'
                print('FONT_RELOAD_PASS_EXECUTION',i,number,flush=True)
            values.append(rows)
            assert watch.read(0x2000000,images[0].stat().st_size-64)==body[:images[0].stat().st_size-64]
            if module:assert sha(watch.read(int(module['address'],0),module['bytes']))==module['sha256']
        if values[0]!=values[1]or values[0]!=values[2]:
            serial=next(j for j,v in enumerate(zip(*values))if v[1:]!=v[:1]*2);(out/'first-difference.json').write_text(json.dumps(dict(serial=serial,outputs=[v[serial]for v in values]),indent=2)+'\n');raise AssertionError('font caller state differs')
        (out/'ownership.json').write_text(json.dumps(ownership,indent=2)+'\n')
        report=dict(result='PASS_SCOPED_FONT_RELOAD_REAL_GUI_FS_EMPTY_PEN_CONTEXT',case_count=len(cases),ordinary_caller_new_entry='0x2068582',existing_Unload_supplier_reused=True,actual_three_full_images=True,physical_FS_blocks_only_supplied=True,ordinary_function_results_or_CPU_backfilled=False,dispatch_word_component_inputs_not_LoadFile_provenance=True,loaded_PEN_model_and_complete_USB_exit_not_verified=True,whole_system_C_complete=False)
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:
        for observer in reversed(observers):observer.close()
        finish_cleanup(cleanup_resources(guests=gs),sys.exc_info()[1])
    assert all((out/f'IRQ-{i}.log').read_bytes()==b''for i in range(3));(out/'IRQ-LOGS.json').write_text(json.dumps(dict(result='PASS_ZERO_IRQ_AFTER_OWNED_PROCESS_CLEANUP'),indent=2)+'\n')
if __name__=='__main__':main()
