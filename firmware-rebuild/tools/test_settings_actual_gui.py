"""Migrate all 162 historical Settings GUI sequences to real GUI consumers.

Development runner on the immutable C1416 products. Input enumeration is
extracted from the original generator, not reduced to convenient passing cases.
Only generated-medium physical block I/O is a modeled implementation boundary.
"""
from pathlib import Path
import ast,collections,copy,gzip,hashlib,json,os,struct,sys
import messagebox_integration_harness as D
from gui_lifecycle_cases import initialize,U,W
from gui_lifecycle_natural import active_gui
from settings_gui_runtime import METHODS
from settings_actual_probe import probe,CODE,STATE
from alarm_actual_gui_commit import Trace
from timeout_observer import install
import settings_gui_fs_fixture as FS
from test_c_recovery import config
from test_system_c import RET

F=D.F
CREATE=0x270c000;SELECT=0x270c100

def original_gui_inputs():
    tree=ast.parse((F/'tools/settings_gui_scenarios.py').read_text())
    outer=copy.deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='raw_gui'))
    inner=next(n for n in outer.body if isinstance(n,ast.FunctionDef)and n.name=='sequence')
    inner.body=ast.parse("records.append(dict(index=index,messages=messages,label=label,confirm=confirm))").body
    module=ast.fix_missing_locations(ast.Module(body=[outer],type_ignores=[]))
    namespace={'collections':collections};exec(compile(module,'original GUI enumeration','exec'),namespace)
    rows=namespace['raw_gui']([],[],None)['cases'];assert len(rows)==162
    return rows

class SettingsTrace(Trace):
    def __init__(self,r):super().__init__(r);self.blocks={}
    def command(self,text):
        # Physical FS inputs use the generated FAT medium; all ordinary FS and
        # GUI instructions continue on the actual target. Inherit entry guards.
        if text!='c':return super().command(text)
        reply=self.remote.command(text)
        for _ in range(200000):
            assert reply.startswith(('T05','S05')),reply
            v=self.remote.regs();pc=v[16]
            assert pc not in self.negative,('recovered/unsafe body reached',hex(pc),v)
            if pc in self.blocks:
                value,event=self.blocks[pc](self.remote,v);self.owner.physical_events.append(event)
                v[4]=value;v[16]=RET;self.remote.setregs(v);reply=self.remote.command('c');continue
            if pc not in self.positive:return reply
            self.entries.append(dict(function=self.positive[pc],PC=pc,SP=v[18],args=v[6:10]))
            assert self.remote.command(f'z0,{pc:x},2')=='OK'
            assert self.remote.command('s').startswith(('T05','S05'))
            assert self.remote.command(f'Z0,{pc:x},2')=='OK'
            reply=self.remote.command('c')
        raise AssertionError('bounded Settings actual-entry observer exhausted')

def exercise(gs,ns,out,spec,*,modules=None):
    source_rows=original_gui_inputs();(out/'complete-original-GUI162-inputs.json').write_text(json.dumps(source_rows,indent=2)+'\n')
    limit=int(os.environ.get('BBK_SETTINGS_GUI_LIMIT','0'));selected=source_rows[:limit]if limit else source_rows
    values=[];observed=[]
    if modules is None:
        modules=[None,json.loads((F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    if len(modules)!=3 or modules[0]is not None:raise ValueError('actual Settings requires original/main/moved module identities')
    for i,g in enumerate(gs):
        g.initialized_data_module=modules[i];g.physical_events=[]
        remote=g.remote;watch=SettingsTrace(remote);watch.owner=g;g.remote=watch
        watch.negative.update((0x14,0x74,0x1584))
        if i:watch.negative.update(int(f['start'],0)for f in spec['functions'])
        for at in watch.negative:watch.add(at)
        for name in ns[i]:
            if name.startswith('native_settings_')or name in ('native_gui_InitGUI','native_gui_TerminateGUI','native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyMainWindow','native_gui_PostQuitMessage','native_gui_GetMessage','native_gui_MessageBox','native_gui_FocusRect','native_gui_PutSubImageArea'):
                watch.positive.setdefault(ns[i][name],name);watch.add(ns[i][name])
        for name,word in spec['imports'].items():
            at=int(word,0)
            if 0x2000e54<=at<0x2099016 and at not in watch.positive:watch.positive[at]='native-import:'+name;watch.add(at)
        for at in (FS.BLOCK_READ,FS.BLOCK_WRITE):
            assert all(not int(f['start'],0)<=at<int(f['end'],0)for f in spec['functions']);watch.add(at)
        rows=[];observer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:dict(implementation=i,completed=len(rows)))
        try:
            code,syms=probe(out/('application-'+str(i)),ns[i]);watch.write(CODE,code)
            g.void_entries.add(syms['settings_test_cleanup'])
            for number,case in enumerate(selected):
                n=ns[i];index=case['index'];label=case['label'];print('SETTINGS_ACTUAL_START',i,number,index,label,flush=True)
                initialize(g,n,spec,i);active_gui(g,n,i,spec,out,'actual-settings-'+str(number))
                watch.write(0x22f8554,watch.read(0x221099c,28));watch.write(0x22f8574,bytes(0x100));watch.write(0x238f138,bytes(0x40))
                watch.write(0x238f0dc,bytes(88));watch.write(0x22f863c,b'\0\x08\x3a')
                heap=watch.read(0x231a790,20)
                watch.blocks=FS.mount(g,watch.read(0x22f8554,28));watch.write(0x231a790,heap)
                watch.write(STATE,bytes(64));watch.write(STATE+8,W(case['confirm']));watch.write(CREATE,bytes(52));watch.write(SELECT,W(index))
                calls=[]
                def call(name,args):
                    (out/('current-call-'+str(i)+'.json')).write_text(json.dumps(dict(case=case,number=number,function=name,args=args,completed_calls=calls),indent=2)+'\n')
                    ret,events=g.run(n.get(name,syms.get(name)),[a&0xffffffff for a in args]);assert not events
                    calls.append(dict(function=name,args=args,return_value=ret));return ret
                parent=call('settings_test_setup',[]);assert parent not in (0,0xffffffff)
                assert U(watch,STATE+4)==n['native_gui_lifecycle_AcquireEvents']
                call('native_settings_RegisterSlider',[])
                call('native_settings_BuildOptions',[CREATE,parent,SELECT])
                assert U(watch,CREATE+24)==n['native_settings_OptionsProc']
                window=call('native_gui_CreateMainWindow',[CREATE]);assert window not in (0,0xffffffff)
                assert U(watch,window+116)==n['native_settings_OptionsProc']
                objects=[U(watch,0x238f14c)]if index in(0,1,3,4,5,6,8)else[]
                if index==4:objects.append(U(watch,0x238f150))
                for a in objects:
                    assert a and U(watch,U(watch,a)+116)==n['native_settings_SliderProc']
                    for j,short in enumerate(METHODS):assert U(watch,a+108+4*j)==n['native_settings_'+short]
                closed=False
                def shot():
                    # Live data/pixels are compared in full; code identities are
                    # exported by their exact verified producer slots above.
                    live=[]
                    for a in (()if closed else objects):
                        raw=bytearray(watch.read(a,228))
                        for j,short in enumerate(METHODS):
                            value=struct.unpack_from('<I',raw,108+4*j)[0]
                            assert value==n['native_settings_'+short]
                            struct.pack_into('<I',raw,108+4*j,ns[0]['native_settings_'+short])
                        live.append(dict(address=a,record=raw.hex()))
                    return dict(closed=closed,settings28=watch.read(0x22f8554,28).hex(),session=watch.read(0x22f8574,0x100).hex(),options=watch.read(0x238f138,0x40).hex(),sliders=live,front=watch.read(0x3c2580,9600).hex(),shadow=watch.read(0x3c0000,9600).hex(),heap20=watch.read(0x231a790,20).hex())
                states=[shot()]
                for operation in case['messages']:
                    target=window
                    if len(operation)==4:
                        destination,message,wp,lp=operation;target=U(watch,objects[0 if destination=='slider0' else 1])
                    else:message,wp,lp=operation
                    before_entries=len(watch.entries);call('native_gui_SendMessage',[target,message,wp,lp])
                    closed=closed or any(e['function']=='native_gui_PostQuitMessage'and e['args'][0]==window for e in watch.entries[before_entries:])
                    states.append(shot())
                # Dispose actual ownership through normal messages. A close
                # already issued by the scenario has destroyed the window.
                if not closed:call('native_gui_SendMessage',[window,0x66,0,0])
                (out/('raw-dead-heap-'+str(i)+'-'+str(number)+'.bin')).write_bytes(watch.read(0x2720000,0x10000))
                call('native_gui_ThrowAwayMessages',[window]);call('native_gui_MainWindowCleanup',[window])
                call('native_settings_UnregisterSlider',[]);call('settings_test_cleanup',[]);call('native_gui_TerminateGUI',[])
                product_names={f['name']for f in spec['functions']}
                product_calls=dict(collections.Counter(c['function']for c in calls if c['function']in product_names))
                # All input actions and normal cleanup are completed before
                # serializing a row; no mutable partial-call-list alias.
                rows.append(dict(index=index,label=label,messages=case['messages'],calls=list(calls),states=states,driver_calls=product_calls))
                (out/('partial-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
                print('SETTINGS_ACTUAL_PASS',i,number,index,label,flush=True)
            values.append(rows);observed.append(dict(collections.Counter(e['function']for e in watch.entries)))
        finally:
            with gzip.open(out/('actual-entry-trace-'+str(i)+'.json.gz'),'wt')as stream:json.dump(watch.entries,stream)
            (out/('physical-medium-'+str(i)+'.json')).write_text(json.dumps(g.physical_events,indent=2)+'\n')
            watch.close();observer.close();g.remote=remote
    if values[1:]!=values[:1]*2:
        for number,rows in enumerate(zip(*values)):
            if rows[1:]!=rows[:1]*2:
                (out/'first-difference.json').write_text(json.dumps(dict(number=number,values=rows),indent=2)+'\n');break
        raise AssertionError('actual Settings GUI state or pixels differ')
    report=dict(result='PASS_SETTINGS_ACTUAL_GUI_DEVELOPMENT_PREFIX'if limit else'PASS_SETTINGS_ACTUAL_GUI162',three_way_sequences=len(selected),full_original_input_sequences=len(source_rows),entry_counts=observed,whole_system_C_complete=False,actual_SDK_application_inputs=True,physical_device_tested=False,remaining_native_imports=[{k:v for k,v in c.items()if k.startswith('native-import:')}for c in observed])
    (out/'settings-actual-validation.json').write_text(json.dumps(report,indent=2)+'\n');return values[0]

if __name__=='__main__':D.exercise=exercise;D.main()
