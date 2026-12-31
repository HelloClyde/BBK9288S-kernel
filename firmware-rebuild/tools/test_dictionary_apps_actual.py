"""Actual GUI construction/close and failed AppEntry allocation, three images.

No ordinary function return is supplied. The SDK caller's idle callback posts
normal close input only. Dictionary data and successful lookup are separate
unfinished domains; malloc-failure entry coverage is not whole-app acceptance.
"""
import source_tree
from pathlib import Path
import argparse,ast,collections,hashlib,json,os,re,struct,subprocess,sys
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
from test_stock_usb_application_actual import exhaust
from guest_cleanup import cleanup_resources,finish_cleanup
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from oracle_module_ownership import _topology,_expected_namespace,static_plan
from timeout_observer import install
from c33_assembly import symbols
from c33_link_relocations import repair
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
import settings_gui_fs_fixture as FS
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
U=lambda r,a:int.from_bytes(r.read(a,4),'little')
CODE=0x27c0000;STATE=0x270b000;CREATE=0x270b100;TEXT=0x270b200
APPS=['native_search_engine','native_longman_contemporary','native_longman_bilingual','native_longman_100k','native_new_english_chinese','native_modern_chinese','native_idiom_dictionary','native_phrase_dictionary','native_new_words','native_modern_chinese_english','native_classical_chinese']
SUBJECTS=APPS+['native_dictionary_SetContextText','native_dictionary_BuildWindow','native_dictionary_WindowProc','native_dictionary_Run','native_dictionary_OpenDownloaded','native_dictionary_SearchMain']

def full_image_identity(gs,images,modules,ns,spec,*,initial):
    rows=[];profile_sha=hashlib.sha256((D.F/'profiles/system-c-recovery-9288s.json').read_bytes()).hexdigest()
    static_plan(modules[1],modules[2])
    original_bytes=images[0].stat().st_size-64
    for i,(g,image,module,n)in enumerate(zip(gs,images,modules,ns)):
        row=_topology(g,image,D.config.QEMU)
        assert n==_expected_namespace(spec,module),'provider namespace differs'
        raw=image.read_bytes();body=raw[64:]
        assert g.remote.read(0x2000000,len(body)if initial else original_bytes)==body[:len(body)if initial else original_bytes]
        digest=hashlib.sha256(raw).hexdigest()
        if module:
            assert digest==json.loads(image.with_suffix('.json').read_text())['output_sha256']
            assert module['profile_sha256']==profile_sha
            base=int(module['address'],16);payload=(image.parent/'C/C-probe.bin').read_bytes()
            assert len(payload)==module['bytes']and hashlib.sha256(payload).hexdigest()==module['sha256']
            assert body[base-0x2000000:base-0x2000000+len(payload)]==payload
            assert g.remote.read(base,len(payload))==payload
        else:assert digest==spec['source_sha256']
        rows.append(dict(**row,role=i,kernel_sha256=digest,module_sha256=module['sha256']if module else None,module_address=module['address']if module else None,complete_initial_image_compared=initial,original_code_and_C_module_compared=True,ROM_or_module_written=False))
    assert len({r['PID']for r in rows})==3 and len({tuple(r['RSP_peer'])for r in rows})==3
    return dict(result='PASS_THREE_PRELOADED_FULL_IMAGE_IDENTITIES',stage='initial'if initial else'after-exercise',processes=rows,profile_sha256=profile_sha,physical_memory_or_stack_acceptance=False)

def application(out,n):
    out.mkdir();F=D.F;tc=D.config.TOOLCHAIN
    prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf-8')).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
    header=out/'SDK.h';header.write_text(prefix+'\n#include "gui/guiMsg.h"\n#undef FN\n',encoding='utf-8')
    source=F/'tools/dictionary_application_probe.c';obj=out/'application.o'
    p=subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes,'-include',str(header),'-c',str(source),'-o',str(obj)],capture_output=True)
    (out/'compile.log').write_bytes(p.stdout+p.stderr);assert not p.returncode,p.stderr.decode(errors='replace')
    names=APPS+['native_gui_GetActiveWindow','native_gui_PostMessage']
    script=out/'application.ld';script.write_text('ENTRY(dictionary_app_test_PFUN) SECTIONS { . = '+hex(CODE)+'; .text : {*(.text*) *(.rodata*)} .other : {*(.data*) *(.bss*)} ASSERT(SIZEOF(.other)==0,"no test writable globals") /DISCARD/ : {*(.comment*) *(.note*) *(.llvm_addrsig)}}\n'+'\n'.join(name+' = '+hex(n[name])+';'for name in names)+'\n',encoding='utf-8')
    elf=out/'application.elf';binary=out/'application.bin'
    p=subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],capture_output=True);(out/'link.log').write_bytes(p.stdout+p.stderr);assert not p.returncode,p.stderr.decode(errors='replace')
    repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True,capture_output=True)
    return binary.read_bytes(),symbols(elf,tc/'llvm-readelf.exe')

class Trace(NaturalRemote):
    def command(self,text):
        if text!='c':return self.remote.command(text)
        result=self.remote.command(text)
        while True:
            v=self.remote.regs();pc=v[16]
            if pc in getattr(self,'blocks',{}):
                value,event=self.blocks[pc](self.remote,v);self.owner.physical_events.append(event)
                v[4]=value;v[16]=0x27ff020;self.remote.setregs(v);result=self.remote.command('c');continue
            if pc in self.negative:
                self.failure.write_text(json.dumps(dict(result='PROHIBITED_OLD_OR_UNCLOSED_ENTRY',PC=hex(pc),registers=v,stack128=self.remote.read(v[18],128).hex(),tail=self.real_entries[-40:]),indent=2)+'\n')
                raise AssertionError(('guarded entry',hex(pc)))
            if pc not in self.positive:return result
            if pc==self.idle and U(self.remote,STATE)>24:raise AssertionError('bounded idle close input did not terminate')
            if pc==0x2005a04:assert (U(self.remote,v[18]+12)+3)//4<=72,'original PutBox capacity domain'
            self.real_entries.append(dict(function=self.positive[pc],PC=pc,SP=v[18],args=v[6:10]))
            assert self.remote.command(f'z0,{pc:x},2')=='OK'
            assert self.remote.command('s').startswith(('T05','S05'))
            assert self.remote.command(f'Z0,{pc:x},2')=='OK';result=self.remote.command('c')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='dictionary-apps-actual-r2');a=parser.parse_args()
    out=D.A/a.out;out.mkdir();F=D.F
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf-8'))
    services=[f['name']for f in spec['functions']if f['source']in('dictionary_state_services.c','dictionary_open_methods.c','dictionary_source_dispatch.c','dictionary_search_rows.c','dictionary_external_source.c')]
    data_services=any(f['source']=='dictionary_external_source.c'for f in spec['functions'])
    images=[D.config.SOURCE,F/'build/system-linked/kernel-system-C.bin',F/'build/system-moved/kernel-system-C.bin']
    modules=[None,*[json.loads((p.parent/'C/C-probe.json').read_text(encoding='utf-8'))for p in images[1:]]]
    ns=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})})for m in modules[1:]]]
    ns=[expand_provider_aliases(spec,n)for n in ns]
    gs=[];handles=[];owner=None;values=[];traces=[];observers=[]
    try:
        for i,(image,name)in enumerate(zip(images,('original','linked','moved'))):gs.append(D.OracleGuest(image,out,name,qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/(name+'-IRQ.log')))))
        (out/'module-ownership-before.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=True),indent=2)+'\n')
        for i,g in enumerate(gs):
            g.void_entries={ns[i][f['name']]for f in spec['functions']if f.get('return')=='void'}
            g.initialized_data_module=modules[i];old=g.remote;watch=Trace(old);observers.append(watch);g.remote=watch;watch.owner=g;watch.failure=out/f'entry-failure-{i}.json';watch.idle=None
            handles.append(install(g,out/'timeout-state',str(i),implementation=i))
            if i:watch.guards({int(f['start'],16)for f in spec['functions']})
            for pc in(0x14,0x74,0x1584,0x20063f2,0x20092ca,0x200947a,0x20046f0,0x2009d00):watch.negative.add(pc);watch.add(pc)
            for name in SUBJECTS+services+['native_gui_CreateMainWindow','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_gui_PostQuitMessage','native_gui_GetMessage','native_gui_DefaultMainWinProc','native_gui_GetClientDC','native_gui_ReleaseDC','native_runtime_malloc','native_runtime_free']:
                watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
            if not i:watch.positive[0x2005a04]='native_gui_packed2_PutBox';watch.add(0x2005a04)
            initialize(g,ns[i],spec,0 if i==0 else 1);active_gui(g,ns[i],i,spec,out,'dictionary-actual')
            raw,app=application(out/f'application-{i}',ns[i]);watch.write(CODE,raw);watch.write(STATE,bytes(32));watch.write(TEXT,b'A:\\synthetic.edt\0')
            watch.idle=app['dictionary_app_test_idle'];watch.positive[watch.idle]='test:idle';watch.add(watch.idle)
            previous=g.run(app['dictionary_app_test_install'],[])[0]
            rows=[]
            # Actual constructor/syscolor and actual callback/default lifecycle.
            watch.write(CREATE,bytes([0xa5])*52)
            assert g.run(ns[i]['native_dictionary_BuildWindow'],[CREATE])[1]==[]
            record=list(struct.unpack('<13I',watch.read(CREATE,52)));assert record[6]==ns[i]['native_dictionary_WindowProc'];record[6]='native_dictionary_WindowProc'
            rows.append(dict(label='create-template',record=record))
            for text in(0,TEXT,0x2205a98):
                assert g.run(ns[i]['native_dictionary_SetContextText'],[text])[1]==[]
                rows.append(dict(label='context-text',input=text,stored=U(watch,0x22f5c78)))
            hwnd,events=g.run(ns[i]['native_gui_CreateMainWindow'],[CREATE]);assert hwnd not in(0,0xffffffff)and not events
            watch.write(0x2387b20,W(hwnd))
            assert g.run(ns[i]['native_gui_SendMessage'],[hwnd,0xb0,0,0])[0]==0
            assert g.run(ns[i]['native_gui_SendMessage'],[hwnd,0x66,0,0])[0]==0
            assert not g.run(ns[i]['native_gui_MainWindowCleanup'],[hwnd])[1]
            rows.append(dict(label='real-main-window-callback-close',window=hwnd,heap=watch.read(0x231a790,20).hex()))
            # Restore the real queue after quit before allocation-only cases.
            g.run(ns[i]['native_gui_TerminateGUI'],[])
            initialize(g,ns[i],spec,0 if i==0 else 1);active_gui(g,ns[i],i,spec,out,'dictionary-malloc')
            baseline=watch.read(0x231a790,20);owned=exhaust(g,ns[i]);before=len(watch.real_entries)
            for index,name in enumerate(APPS):
                for parent in(0,0x89abcdef):
                    result,events=g.run(app['dictionary_app_test_PFUN'],[index,parent]);assert not events and result==0
                    rows.append(dict(label='genuine-PFUN-malloc-failure',function=name,parent=parent,result=result,kind=watch.read(0x2386d7c,1).hex(),recent=watch.read(0x22e9520,1).hex(),window=U(watch,0x2387b20)))
            for name,args,expected in [('native_dictionary_Run',[0,TEXT],0),('native_dictionary_Run',[9,TEXT],0),('native_dictionary_OpenDownloaded',[TEXT,0x89abcdef],0xffffffff),('native_dictionary_SearchMain',[],0)]:
                result,events=g.run(ns[i][name],args);assert not events and result==expected
                rows.append(dict(label='direct-application-malloc-failure',function=name,result=result))
            for pointer in reversed(owned):g.run(ns[i]['native_runtime_free'],[pointer])
            assert watch.read(0x231a790,20)==baseline
            g.run(ns[i]['native_gui_TerminateGUI'],[])
            assert U(watch,0x231a7a0)==0
            rows.append(dict(label='final-heap',bytes=watch.read(0x231a790,20).hex()))
            # Missing dictionary files are real FAT/path/stream behavior. Only
            # hardware block transfer is supplied; no business result hook.
            initialize(g,ns[i],spec,0 if i==0 else 1);active_gui(g,ns[i],i,spec,out,'dictionary-empty-FAT')
            g.physical_events=[];watch.blocks=FS.mount(g,bytes(28))
            assert not set(watch.blocks)&watch.negative
            for pc in watch.blocks:watch.add(pc)
            watch.write(STATE,bytes(32));watch.write(TEXT,b'test\0')
            previous=g.run(app['dictionary_app_test_install'],[])[0]
            result,events=g.run(ns[i]['native_dictionary_Run'],[0,TEXT]);assert not events and result==0xffff
            rows.append(dict(label='real-missing-dictionary-file',result=result,idle_count=U(watch,STATE),physical_blocks=list(g.physical_events),front=watch.read(0x3c2580,9600).hex()))
            watch.write(0x2293144,W(previous));g.run(ns[i]['native_gui_TerminateGUI'],[])
            assert U(watch,0x231a7a0)==0,'real failure cleanup left heap owners'
            if services:
                initialize(g,ns[i],spec,0 if i==0 else 1);active_gui(g,ns[i],i,spec,out,'dictionary-services')
                g.physical_events=[];watch.blocks=FS.mount(g,bytes(28))
                for pc in watch.blocks:watch.add(pc)
                from dictionary_services_actual import exercise
                rows+=exercise(g,ns[i],watch,out,i,app)
                if data_services:
                    from dictionary_data_actual import exercise as exercise_data
                    rows+=exercise_data(g,ns[i],watch,out,i)
                g.run(ns[i]['native_gui_TerminateGUI'],[])
                assert U(watch,0x231a7a0)==0,'service cases left heap owners'
            counts=collections.Counter(e['function']for e in watch.real_entries)
            assert all(counts[n]for n in SUBJECTS),counts
            assert all(counts[n]for n in services),('new service entry not actually executed',counts)
            (out/f'implementation-{i}.json').write_text(json.dumps(rows,indent=2)+'\n')
            (out/f'entries-{i}.json').write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            values.append(rows);traces.append(dict(counts));g.remote=old
            print('DICTIONARY_APPLICATION_ACTUAL',i,len(rows),'PASS_EXECUTION',flush=True)
        assert values[0]==values[1]==values[2],'actual constructor/callback/PFUN failure state differs'
        (out/'module-ownership-after.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=False),indent=2)+'\n')
        report=dict(result='PASS_ACTUAL_GUI_11_APPENTRY_FAILURES_AND_REAL_MISSING_FILE',case_count=len(values[0]),three_whole_images=True,actual_public_SDK_PFUN_callers=True,no_substitute_ordinary_function_results=True,only_explicit_FAT_physical_blocks_supplied=True,subject_entries_per_implementation=traces,successful_dictionary_lookup_verified=False,whole_dictionary_application_C_complete=False,whole_system_C_complete=False)
        if services:report.update(actual_dictionary_service_entries=len(services),
            existing_and_missing_files_tested=True,actual_typed_table_dispatch_tested=True,
            synthetic_empty_files_are_not_valid_dictionary_archives=True,
            raw_physical_observations_retained_separately=True)
        if data_services:report.update(actual_rows_and_external_decoder=True,
            real_successful_row_malloc_and_iteration=True,original_external_failure_leaks_tested=True,
            malformed_unsafe_domains_excluded=True,synthetic_safe_headers_do_not_prove_word_lookup=True)
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    finally:
        errors=[]
        for i,watch in enumerate(observers):
            (out/f'last-entries-{i}.json').write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for pc in tuple(watch.owned):
                try:watch.unown(pc)
                except BaseException as e:errors.append(dict(kind='observer-cleanup',index=i,error=repr(e)));break
        errors+=cleanup_resources(ownership=owner,handles=handles,guests=gs)
        finish_cleanup(errors,sys.exc_info()[1])
    logs=[out/(n+'-IRQ.log')for n in('original','linked','moved')];assert all(p.read_bytes()==b''for p in logs)
    (out/'IRQ-LOGS.json').write_text(json.dumps(dict(result='PASS_ZERO_IRQ_AFTER_CLEANUP'),indent=2)+'\n')
if __name__=='__main__':main()
