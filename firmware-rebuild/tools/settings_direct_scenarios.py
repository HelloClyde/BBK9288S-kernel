"""Direct subjects missing from the original settings80 scenario accounting.

Each record has exactly one explicit g.run(subject_address,...). Setup and
cleanup use real providers but never enter the per_function subject counter.
"""
from pathlib import Path
import collections,gzip,hashlib,json,struct
import settings_gui_runtime as R
import settings_gui_fixture as F
import settings_gui_fs_fixture as FS
from test_c_recovery import STACK

DIRECT_FUNCTIONS=tuple('native_settings_'+name for name in (
 'BuildMain','DrawOptionBitmap','EnsureFile','GetPrimaryEnabled','GetSecondaryEnabled','LoadSettings','MainProc',
 'OptionInit','OptionsProc','SetPrimaryEnabled','SetSecondaryEnabled','SliderDown','SliderKey','SliderMove',
 'SliderPaint','SliderProc','SliderUp','WriteDefaultRecord','WriteRecord'))
RECIPES=[(name,'default')for name in DIRECT_FUNCTIONS]
RECIPES += [('native_settings_SetPrimaryEnabled','persist'),('native_settings_SetSecondaryEnabled','persist'),
            ('native_settings_DrawOptionBitmap','explicit-dimensions')]
EXPECTED_CASES=len(RECIPES)
TRUE_VOID_SETUP={'native_gui_ReleaseDC','native_gui_MainWindowCleanup','native_gui_ClientToScreen'}

def validate_lookup(lookup):
    if len(lookup)!=3:raise ValueError('direct settings requires three caller-owned guests')
    for i,mapping in enumerate(lookup):
        for name in DIRECT_FUNCTIONS:
            if name not in mapping:raise ValueError('direct subject missing: '+name)
            if i and mapping[name]==lookup[0][name]:raise ValueError('direct subject remains factory body: '+name)

def exercise(guests,lookup,out):
    import test_runtime_system_settings as frontdoor
    validate_lookup(lookup)
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    with frontdoor.receivers(guests,lookup,out,rtc=True)as adapters:
        for name,variant in RECIPES:
            R.initialize(adapters,lookup);values=[]
            for index,g in enumerate(adapters):
                r=g.remote;handlers,unused_observers=R.make_handlers(g,lookup[index],confirm=7)
                handlers.update(FS.mount(g,r.read(0x221099c,28)))
                setups=[];history=[];windows=[];objects=[];parameters=[];cleanup=[]
                def call(n,args,role='setup'):
                    target=lookup[index][n]
                    value,events=g.run(target,args,handlers=handlers)
                    row={'function':n,'return':None if role!='subject'and n in TRUE_VOID_SETUP else value,'events':events}
                    if role=='subject':
                        assert n==name
                        row.update(role='direct-subject',entry=hex(target))
                        with (out/'direct-entry-addresses.jsonl').open('a',encoding='utf-8')as stream:
                            stream.write(json.dumps({'implementation':index,'function':name,'variant':variant,'actual_g_run_address':hex(target),
                                                     'args':args,'PC_producer':'settings_gui_runtime.run_actual sets v[16]=address, then setregs and c'})+'\n')
                    else:setups.append(row)
                    return value,row
                call('native_gui_caption_pool_init',[])
                r.write(STACK-4096,bytes(4096));call('native_settings_RegisterSlider',[])
                def register_external():
                    for title,callback in ((0x22178b8,R.EXTERNAL_LIST),(0x22179a4,R.EXTERNAL_EDIT)):
                        at=F.CLASS+64;r.write(at,struct.pack('<6I',title,0,0,0,callback,0))
                        value,_=call('native_gui_RegisterWindowClass',[at]);assert value==1
                def main_window(options=False):
                    register_external()
                    if options:
                        r.write(R.SELECT,F.w(0));call('native_settings_BuildOptions',[F.CREATE,F.PARENT,R.SELECT])
                        proc='native_settings_OptionsProc'
                    else:
                        call('native_settings_BuildMain',[F.CREATE]);proc='native_settings_MainProc'
                    window,_=call('native_gui_CreateMainWindow',[F.CREATE]);assert window not in (0,0xffffffff)
                    windows.append((window,proc));parameters.append((F.CREATE,proc))
                    if options:objects.append(F.u32(r,0x238f14c))
                    return window
                slider=0;window=0;dc=0
                if name.startswith('native_settings_Slider'):
                    r.write(F.RECT,F.rect((10,40,140,80)));r.write(F.RECT2,F.rect((3,4,13,18)))
                    slider,_=call('native_settings_CreateSlider',[0,F.RECT,F.BITMAP,F.RECT2,F.BITMAP,F.BITMAP+16,F.PARENT,117])
                    assert slider;window=F.u32(r,slider);assert window not in (0,0xffffffff)
                    objects.append(slider);windows.append((window,'native_settings_SliderProc'))
                    call('native_settings_SliderSetRange',[slider,0,100,0]);call('native_settings_SliderSetPos',[slider,50])
                elif name in ('native_settings_MainProc','native_settings_OptionInit','native_settings_DrawOptionBitmap'):
                    window=main_window()
                elif name=='native_settings_OptionsProc':window=main_window(True)
                if name=='native_settings_BuildMain':args=[F.CREATE];parameters=[(F.CREATE,'native_settings_MainProc')]
                elif name=='native_settings_DrawOptionBitmap':
                    # Exact original initialized-data words from ROM22617E8,
                    # producer2004772 maps them to RAM238F0DC. No bitmap code.
                    r.write(0x238f0dc,r.read(0x22617e8,44))
                    dc,_=call('native_gui_GetClientDC',[window])
                    args=[dc,3,4,64 if variant=='explicit-dimensions'else 0,32 if variant=='explicit-dimensions'else 0,0]
                elif name=='native_settings_MainProc':args=[window,0x10,0x6a,0]
                elif name=='native_settings_OptionsProc':args=[window,0xb1,0,0]
                elif name=='native_settings_OptionInit':args=[window,0]
                elif name=='native_settings_SliderPaint':
                    dc,_=call('native_gui_GetClientDC',[window]);args=[window,dc]
                elif name=='native_settings_SliderKey':args=[window,0x6a]
                elif name in ('native_settings_SliderDown','native_settings_SliderMove','native_settings_SliderUp'):
                    left,top,right,bottom=struct.unpack('<4I',r.read(slider+88,16));x=(left+right)//2;y=(top+bottom)//2
                    if name!='native_settings_SliderDown':call('native_settings_SliderDown',[window,x,y])
                    if name=='native_settings_SliderMove':
                        r.write(F.RECT+64,F.w(80)+F.w(y));call('native_gui_ClientToScreen',[window,F.RECT+64,F.RECT+68])
                        x,y=struct.unpack('<2I',r.read(F.RECT+64,8))
                    args=[window,x,y]
                elif name=='native_settings_SliderProc':args=[window,0x10,0x6a,0]
                elif name=='native_settings_GetPrimaryEnabled':r.write(0x22f8558,F.w(0x12345678));args=[]
                elif name=='native_settings_GetSecondaryEnabled':r.write(0x22f855c,F.w(0x87654321));args=[]
                elif name in ('native_settings_SetPrimaryEnabled','native_settings_SetSecondaryEnabled'):
                    args=[(1 if name.endswith('PrimaryEnabled')else 0)if variant=='persist'else 0x12345678,1 if variant=='persist'else 0]
                elif name=='native_settings_WriteRecord':
                    r.write(FS.BASE+0x3000,r.read(0x221099c,28));args=[FS.BASE+0x3000]
                elif name=='native_settings_EnsureFile':
                    directory=g.fs_model.model['disk'][42];g.fs_model.model['disk'][42]=directory[:64]+bytes(448);args=[]
                elif name=='native_settings_WriteDefaultRecord':
                    data=bytearray(g.fs_model.model['disk'][44]);data[20]^=1;g.fs_model.model['disk'][44]=bytes(data);args=[]
                elif name=='native_settings_LoadSettings':args=[]
                else:raise AssertionError(name)
                history=R.callback_fields(r,lookup[index],windows,objects)
                value,subject=call(name,args,'subject')
                history+=R.callback_fields(r,lookup[index],windows,objects,parameters)
                # Store actual entry separately: relocation normalization is
                # limited to this declared subject identity, not arbitrary RAM.
                subject['entry']='lookup['+name+']'
                state=R.snapshot(g,lookup[index],lookup[0],windows=windows,objects=objects,parameters=parameters,historical_fields=history)
                fs=FS.snapshot(g)
                if name in ('native_settings_EnsureFile','native_settings_LoadSettings','native_settings_WriteDefaultRecord','native_settings_WriteRecord')or variant=='persist':assert value==1
                if name in ('native_settings_EnsureFile','native_settings_WriteDefaultRecord','native_settings_WriteRecord')or variant=='persist':assert g.fs_model.model['counters']['write']>0
                if name=='native_settings_GetPrimaryEnabled':assert value==0x12345678
                if name=='native_settings_GetSecondaryEnabled':assert value==0x87654321
                if name=='native_settings_OptionInit':assert value==1
                if dc:call('native_gui_ReleaseDC',[dc])
                if slider:call('native_settings_SliderDispose',[slider])
                elif window:
                    call('native_gui_SendMessage',[window,0x66,0,0]);call('native_gui_ThrowAwayMessages',[window]);call('native_gui_MainWindowCleanup',[window])
                final=R.snapshot(g,lookup[index],lookup[0],historical_fields=history)
                values.append({'subject':subject,'setup_and_cleanup_calls':setups,'after_subject':state,'FS_after_subject':fs,'after_cleanup':final})
            if values[1:]!=[values[0]]*2:
                (out/'first-difference.json').write_text(json.dumps({'function':name,'variant':variant,'values':values},indent=2)+'\n')
                raise AssertionError((name,variant,'direct subject threeway difference'))
            counts[name]+=1
            comparison=json.dumps(values,sort_keys=True).encode()
            from settings_direct_artifacts import write_comparison
            write_comparison(out,len(records)+1,comparison)
            record={'function':name,'label':variant,'return':values[0]['subject']['return'],
                    'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest(),
                    'counting':'one explicit g.run(subject address); setup/dependencies/callback hits excluded'}
            records.append(record);(out/'progress.json').write_text(json.dumps(records,indent=2)+'\n')
            print('settings direct subject PASS',len(records),name,variant,flush=True)
    assert set(counts)==set(DIRECT_FUNCTIONS) and len(records)==EXPECTED_CASES
    return {'result':'PASS','cases':records,'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),
            'implicit_dependency_calls_counted':False,'direct_subjects':list(DIRECT_FUNCTIONS),'no_NAND':True}
