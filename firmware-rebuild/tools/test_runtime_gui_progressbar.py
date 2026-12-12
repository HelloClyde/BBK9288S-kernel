"""Caller-owned ProgressBar4: original20 plus two genuine private subjects.

Root integration requires InitializedData1. The standalone original20 remains
compatible; this public entry never creates, compiles or loads QEMU guests.
"""
from pathlib import Path
from contextlib import ExitStack
import collections,gzip,hashlib,json,sys
from run_progressbar_actual import (NEW,exercise as original20,progress_contract,
    owned_scope,frame_contracts,BitmapGuest,stop_observer,initialize,snapshot,
    active_gui,INPUT,HEAP,U,W,STOP)
from oracle_module_ownership import _require,validate_live_module_pair
from guest_cleanup import finish_cleanup
FAMILY_FUNCTIONS=NEW
REQUIRED_SUBJECT_COVERAGE=NEW
VOID_CONTRACTS=(NEW[1],NEW[2])
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':22,'function_calls':22}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='progressbar_inputs'

def _private_two(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];raw=[]
    for i,g in enumerate(guests):g.fillbox_inputs={'profile':spec,'module':g.gui_lifecycle_inputs['module']}
    try:
        frames=frame_contracts(guests,lookup)
        with owned_scope(guests,lookup,out)as(owners,_,contexts),ExitStack()as cleanup:
            adapters=[]
            for i,g in enumerate(owners):
                a=BitmapGuest(g,lookup[i],frames[i],{STOP});a.lifecycle_known_classes={};a.initialized_data_module=contexts[i]['module'];adapters.append(a);cleanup.callback(stop_observer,a)
                for name in NEW+('native_runtime_free','native_gui_DefaultMainWinProc'):
                    a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
                if i:a.remote.guards({lookup[0][f['name']]for f in spec['functions']})
            for subject in(NEW[1],NEW[2]):
                values=[]
                for i,a in enumerate(adapters):
                    n=lookup[i];initialize(a,n,spec,i);active_gui(a,n,i,spec,out,'progress-direct-'+subject)
                    a.remote.write(INPUT,b'Direct helper parent\0');a.remote.write(INPUT+64,b'progressbar\0');a.remote.write(INPUT+96,b'\0')
                    descriptor=INPUT+256;a.remote.write(descriptor,W(0x08000000,0,INPUT,0,0,0,n['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
                    parent,events=a.run(n['native_gui_CreateMainWindow'],[descriptor]);assert not events and parent not in(0,0xffffffff)
                    window,events=a.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+96,0x08000000,0,17,4,8,140,24,parent,0]);assert not events and window not in(0,0xffffffff)
                    assert U(a.remote,window+116)==n[NEW[0]];data=U(a.remote,window+112)
                    assert a.remote.read(data,16)==W(0,100,0,10)
                    start=len(a.remote.real_entries)
                    a.remote.write(0x3c0000,b'\x55'*9600);a.remote.write(0x3c2580,b'\x55'*9600)
                    if subject==NEW[1]:
                        a.remote.write(data,W(0,100,35,10));dc,events=a.run(n['native_gui_BeginPaint'],[window]);assert not events
                        _,events=a.run(n[subject],[window,dc,data,0]);assert not events
                        a.run(n['native_gui_EndPaint'],[window,dc]);assert a.remote.read(0x3c2580,9600)!=b'\x55'*9600
                        assert a.remote.read(data,16)==W(0,100,35,10)
                    else:
                        a.remote.write(data,W(0,100,120,10));_,events=a.run(n[subject],[window,data,0]);assert not events
                        assert a.remote.read(data,16)==W(0,100,100,10)
                    state=a.remote.read(data,16).hex();front=a.remote.read(0x3c2580,9600).hex();shadow=a.remote.read(0x3c0000,9600).hex()
                    assert any(e['function']==subject for e in a.remote.real_entries[start:]),'private direct provider was not executed'
                    assert a.run(n['native_gui_DestroyControl'],[window])[0]==1
                    assert a.run(n['native_gui_DestroyMainWindow'],[parent])[0]==1
                    a.run(n['native_gui_MainWindowCleanup'],[parent]);a.run(n['native_gui_TerminateGUI'],[])
                    freed=[e['register_args'][0]for e in a.remote.real_entries[start:]if e['function']=='native_runtime_free'];assert all(p in freed for p in(data,window,parent))
                    memory=snapshot(a,n,spec);heap=bytearray.fromhex(memory['private_heap']);identities=[]
                    for address,provider in((parent,'native_gui_DefaultMainWinProc'),(window,NEW[0])):
                        actual=U(a.remote,address+116)
                        if actual==n[provider]:
                            heap[address+116-HEAP:address+120-HEAP]=W(lookup[0][provider]);identities.append({'field':hex(address+116),'provider':provider,'actual':hex(actual)})
                    memory['private_heap']=heap.hex();memory['GUI_globals']=a.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
                    value={'state':state,'front_pixels':front,'shadow_pixels':shadow,'data_child_parent_freed':True,'memory':memory}
                    raw.append({'function':subject,'implementation':i,'actual_callback_identities':identities,'value':value});values.append(value)
                assert values[1:]==[values[0],values[0]],('direct helper differs',subject)
                records.append({'function':subject,'label':'actual-direct-created-control-'+subject,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
            with gzip.open(out/'actual-direct-records.json.gz','wt',encoding='utf8')as stream:json.dump(raw,stream)
            (out/'actual-provider-entries.json').write_text(json.dumps([a.remote.real_entries for a in adapters])+'\n')
            return records
    finally:
        for g in guests:del g.fillbox_inputs

def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('ProgressBar requires original/linked/moved callers')
    contexts=[getattr(g,'progressbar_inputs',None)for g in guests]
    for c in contexts:
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise progressbar_inputs required')
        if c['fresh_hardware_family']!='GUI_progressbar4'or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated disposed ProgressBar/STOP contract differs')
    spec=contexts[0]['profile'];progress_contract(spec)
    if any(c['profile']!=spec for c in contexts):raise ValueError('ProgressBar caller profiles differ')
    data=next((f for f in spec['functions']if f['name']=='native_runtime_initialize_data'),None)
    if data is None or(data['start'],data['end'],data['source'],data['return'])!=('0x02004772','0x02004794','runtime_initialized_data.c','void'):raise ValueError('root InitializedData1 real C producer is required; no legacy fallback')
    for i,g in enumerate(guests):
        owner=_require(g,contexts[i]['module'],lookup[i])
        if owner.index!=i:raise ValueError('ProgressBar guest implementation order differs')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    saved=[];primary=None;out=Path(out)
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs')or hasattr(g,'fillbox_inputs'):raise ValueError('refusing to overwrite caller component metadata')
            saved.append((g,dict(vars(g))))
            # This is the GUI-startup component context on the same actual
            # dedicated VMs, not a replacement owner or a new guest instance.
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        original_out=out/'original20';original_out.mkdir(parents=True,exist_ok=True)
        result=original20(guests,lookup,original_out,spec)
        with gzip.open(out/'original20/partial-cases.json.gz','rt',encoding='utf8')as stream:records=json.load(stream)
        assert result['case_count']==result['function_calls']==len(records)==20
        extra=_private_two(guests,lookup,out/'private2',spec);assert len(extra)==2
        records+=extra;counts=dict(collections.Counter(r['function']for r in records))
        assert counts=={NEW[0]:12,NEW[1]:1,NEW[2]:1,NEW[3]:8}
        return {'result':'PASS','cases':records,'case_count':22,'function_calls':22,'per_function':counts,'intentional_differences':[],
                'original20_preserved':True,'internal_entry_observations_are_not_logical_call_counts':True,'real_InitGUI_Font_GC_and_Frame':True,
                'Data1_initialization_uses_actual_per_VM_module_context':True,'module_or_output_RAM_backfill':False,'physical_device':False,'NAND_opened':False}
    except BaseException as error:primary=error;raise
    finally:
        errors=[]
        for g,namespace in reversed(saved):
            try:
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items()),'ProgressBar component namespace lease not restored'
            except BaseException as error:errors.append({'kind':'progressbar-component-lease','index':None,'error':repr(error)})
        finish_cleanup(errors,primary)
