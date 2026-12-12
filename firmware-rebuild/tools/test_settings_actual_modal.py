"""Preserve all31 modal inputs; execute them using real SDK queue callbacks.

The development selector permits inspecting an incomplete part of the matrix;
it never changes the retained31 inputs or marks the full family accepted.
"""
from pathlib import Path
import ast,collections,copy,gzip,hashlib,json,os,struct
import messagebox_integration_harness as D
from test_settings_actual_gui import SettingsTrace
from settings_modal_probe import probe,CODE,STATE
from gui_lifecycle_cases import initialize,U,W
from gui_lifecycle_natural import active_gui
from timeout_observer import install
import settings_gui_fs_fixture as FS
F=D.F;SELECT=0x270c100

def original_modal_inputs():
    tree=ast.parse((F/'tools/settings_gui_scenarios.py').read_text())
    outer=copy.deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='raw_modal'))
    inner=next(n for n in outer.body if isinstance(n,ast.FunctionDef)and n.name=='sequence')
    inner.body=ast.parse('records.append(dict(kind=kind,index=index,reply=reply,change=change))').body
    module=ast.fix_missing_locations(ast.Module(body=[outer],type_ignores=[]));namespace={}
    exec(compile(module,'original modal inputs','exec'),namespace)
    rows=namespace['raw_modal']([],[],None)['cases'];assert len(rows)==31;return rows

def exercise(gs,ns,out,spec):
    all_inputs=original_modal_inputs();(out/'original-modal31-inputs.json').write_text(json.dumps(all_inputs,indent=2)+'\n')
    pick=os.environ.get('BBK_SETTINGS_MODAL_PICK','all')
    selected=all_inputs if pick=='all'else[r for r in all_inputs if r['kind']==pick]
    if os.environ.get('BBK_SETTINGS_MODAL_FIRST')=='1':selected=selected[:1]
    assert selected
    modules=[None,json.loads((F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    values=[];counts=[]
    for i,g in enumerate(gs):
        g.initialized_data_module=modules[i];g.physical_events=[]
        raw_remote=g.remote;watch=SettingsTrace(raw_remote);watch.owner=g;g.remote=watch
        # Exact unresolved calibration/low-RAM domains must not be executed.
        watch.negative.update((0x14,0x74,0x1584,0x20092ca))
        if i:watch.negative.update(int(f['start'],0)for f in spec['functions'])
        for name,word in spec['imports'].items():
            at=int(word,0)
            if 0x2000e54<=at<0x2099016:
                watch.positive[at]='native-import:'+name
                # Brightness is the specifically audited existing component
                # dependency. Other ordinary unknown imports stop before use.
                if at!=0x2039c80:watch.negative.add(at)
        for at in watch.negative:watch.add(at)
        for name in ns[i]:
            if name.startswith(('native_settings_','native_audio_'))or name in('native_gui_InitGUI','native_gui_TerminateGUI','native_gui_GetMessage','native_gui_PostMessage','native_gui_DispatchMessage','native_gui_MessageBox','native_gui_messagebox_Proc','native_gui_CreateMainWindow','native_gui_DestroyMainWindow','native_home_proc','native_launcher_select_entry'):
                watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
        for at in(FS.BLOCK_READ,FS.BLOCK_WRITE):
            assert all(not int(f['start'],0)<=at<int(f['end'],0)for f in spec['functions']);watch.negative.discard(at);watch.add(at)
        rows=[];observer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:dict(implementation=i,completed=len(rows)))
        try:
            code,syms=probe(out/('application-'+str(i)),ns[i]);watch.write(CODE,code)
            g.void_entries.update(syms[name]for name in('settings_test_cleanup','settings_modal_install'))
            for number,case in enumerate(selected):
                print('SETTINGS_MODAL_START',i,number,case,flush=True)
                initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,'modal-'+str(number))
                watch.write(0x22f8554,watch.read(0x221099c,28));watch.write(0x22f8574,bytes(0x100));watch.write(0x238f138,bytes(0x40));watch.write(0x238f0dc,bytes(88));watch.write(0x22f863c,b'\0\x08\x3a')
                heap=watch.read(0x231a790,20);watch.blocks=FS.mount(g,watch.read(0x22f8554,28));watch.write(0x231a790,heap)
                watch.write(STATE,bytes(64));watch.write(STATE+8,W(case['reply']));watch.write(STATE+40,W(1 if case['kind']in('main-option','main-screen-action')else 0,case['index'],int(case['change'])))
                watch.write(SELECT,W(case['index']));calls=[]
                def call(name,args):
                    (out/('current-call-'+str(i)+'.json')).write_text(json.dumps(dict(case=case,number=number,function=name,args=args),indent=2)+'\n')
                    ret,events=g.run(ns[i].get(name,syms.get(name)),[x&0xffffffff for x in args]);assert not events;calls.append(dict(function=name,args=args,return_value=ret));return ret
                parent=call('settings_test_setup',[]);assert parent not in(0,0xffffffff)
                call('settings_modal_install',[]);call('native_settings_RegisterSlider',[])
                before=len(watch.entries)
                if case['kind']=='option':result=call('native_settings_RunOptions',[parent,SELECT])
                elif case['kind']in('main','main-option','main-screen-action'):result=call('native_settings_RunMain',[parent])
                elif case['kind']=='home':
                    # A typed AppEntry input, matching the historical case.
                    # Only its PFUN word is projected; the real selector copies
                    # the remaining344B record and Home invokes it normally.
                    entry=0x21e8758;original=watch.read(entry,344)
                    try:
                        watch.write(entry+4,W(ns[i]['native_settings_RunMain']))
                        assert watch.read(entry,4)+watch.read(entry+8,336)==original[:4]+original[8:]
                        watch.write(37226704,W(entry));call('native_launcher_select_entry',[9<<16,0])
                        assert watch.read(36334640,344)==watch.read(entry,344)
                        for address,value in((37226088,parent),(37226092,parent),(36334620,0),(36324004,0),(37226408,0),(37226308,0),(37226312,0)):
                            watch.write(address,W(value))
                        result=call('native_home_proc',[parent,2038,0,0])
                    finally:
                        watch.write(entry+4,original[4:8]);assert watch.read(entry,344)==original
                else:raise AssertionError(case)
                assert result==0
                idle=list(struct.unpack('<16I',watch.read(STATE,64)));assert idle[3]and idle[8]==0,idle
                entries=watch.entries[before:];assert any(e['function']=='native_gui_GetMessage'for e in entries)
                if case['kind']in('option','main-option'):
                    assert g.fs_model.model['counters']['write']>0,('no actual FS persistence',case)
                    assert call('native_settings_ReadRecord',[FS.BASE+0x3000])==1
                    assert watch.read(FS.BASE+0x3000,28)==watch.read(0x22f8554,28)
                state=dict(settings28=watch.read(0x22f8554,28).hex(),session=watch.read(0x22f8574,0x100).hex(),options=watch.read(0x238f138,0x40).hex(),audio=watch.read(0x2319a34,0xa4).hex(),front=watch.read(0x3c2580,9600).hex(),shadow=watch.read(0x3c0000,9600).hex(),heap20=watch.read(0x231a790,20).hex(),heap_statistics8=watch.read(0x22f8510,8).hex(),idle_count=idle[3],ordinary_confirmations=idle[15],FS=FS.snapshot(g))
                if case['kind']in('option','main-option'):assert state['FS']['record_on_disk']==state['settings28']
                call('native_settings_UnregisterSlider',[]);call('settings_test_cleanup',[]);call('native_gui_TerminateGUI',[])
                rows.append(dict(input=case,calls=calls,state=state));(out/('partial-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n');print('SETTINGS_MODAL_PASS',i,number,flush=True)
            values.append(rows);counts.append(dict(collections.Counter(e['function']for e in watch.entries)))
        finally:
            with gzip.open(out/('actual-trace-'+str(i)+'.json.gz'),'wt')as stream:json.dump(watch.entries,stream)
            (out/('physical-medium-'+str(i)+'.json')).write_text(json.dumps(g.physical_events,indent=2)+'\n');watch.close();observer.close();g.remote=raw_remote
    if values[1:]!=values[:1]*2:
        (out/'first-difference.json').write_text(json.dumps(dict(values=values),indent=2)+'\n');raise AssertionError('actual modal state/FS/pixels differ')
    report=dict(result='PASS_MODAL_DEVELOPMENT_SELECTED_INPUTS_NOT_FULL31',tested=len(selected),preserved_original31=len(all_inputs),actual_SDK_OnIdle_used=True,CPU_PC_frame_or_GetMessage_result_injection=False,entry_counts=counts,whole_system_C_complete=False,full_settings_accepted=False)
    (out/'modal-validation.json').write_text(json.dumps(report,indent=2)+'\n');return values[0]

if __name__=='__main__':D.exercise=exercise;D.main()
