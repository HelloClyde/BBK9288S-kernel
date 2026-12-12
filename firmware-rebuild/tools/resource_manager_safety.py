"""Native unsafe prefixes and independent deterministic C safety behavior."""
import collections,hashlib,json,struct
from resource_manager_oracle_common import F,HEAP_SIZE,initialize
from test_c_recovery import STACK
import resource_manager_fs_fixture as FS
class PrefixCaptured(Exception):pass

def exercise(guests,lookup,out):
    records=[]
    initialize(guests,lookup);FS.initialize_fs(guests)
    for i,g in enumerate(guests):
        pressure=[]
        pointer,_=g.run(lookup[i]['native_runtime_malloc'],[HEAP_SIZE-4096]);assert pointer;pressure.append(pointer)
        while True:
            pointer,_=g.run(lookup[i]['native_runtime_malloc'],[256])
            if not pointer:break
            pressure.append(pointer);assert len(pressure)<20
        assert g.run(lookup[i]['native_runtime_malloc'],[522])[0]==0
        g.remote.write(STACK-0x4000,bytes([0xa5])*0x4000);g.remote.write(F.DATA,b'A:\\\0');calls=[]
        def close_observer(r,v):
            row={'entry':hex(v[16]),'output':hex(v[6]),'ff_reserved':hex(F.u32(r,v[6]))}
            calls.append(row)
            if i==0:raise PrefixCaptured()
            assert F.u32(r,v[6])==0
            return {'observe':'safe-FindClose','handle':0}
        g.observers[lookup[i]['native_fs_findclose']]=close_observer
        try:
            try:
                result,events=g.run(lookup[i]['native_resource_CountEntries'],[F.DATA])
                assert i>0 and result is None and len(calls)==2
                records.append({'guest':i,'scope':'intentional C safety correction; not factory return equivalence','calls':calls,'result':result,
                    'directories':F.u32(g.remote,0x2307c44),'files':F.u32(g.remote,0x2307c48),'events':events})
            except PrefixCaptured:
                assert i==0 and calls[0]['ff_reserved']=='0xa5a5a5a5'
                records.append({'guest':i,'scope':'factory prefix stopped before invalid FindClose dereference/free','calls':calls,
                    'registers':g.remote.regs(),'stack':g.remote.read(g.remote.regs()[18],64).hex()})
        finally:g.observers.pop(lookup[i]['native_fs_findclose'])
    records=[{'function':'native_resource_CountEntries','label':'normalized-path-OOM-unwritten-iterator-handle',
        'scope':'only ff_reserved4 is initialized in C; factory prefix and C completions are separate','observations':records}]
    initialize(guests,lookup);FS.initialize_fs(guests)
    # The native selected slot is left unwritten on a missing match. Seed only
    # its actual frame word; retain the resulting raw observation separately.
    selected=[]
    for i,g in enumerate(guests):
        g.remote.write(F.CHILD+116,F.w(__import__('resource_manager_gui_runtime').EXTERNAL_LIST));g.remote.write(0x2307790,F.w(F.CHILD))
        g.remote.write(F.DATA,b'A:\\\0');g.remote.write(F.DATA+600,b'NOT-HERE.TXT\0');g.remote.write(STACK-0x4000,bytes([0xa5])*0x4000)
        value,events=g.run(lookup[i]['native_resource_PopulateAndSelect'],[F.DATA,F.DATA+600])
        selected.append({'guest':i,'return':value,'events':events,'items':[x.hex()for x in g._widget(F.CHILD,'listbox')['items']]})
    assert selected[0]['return']==0xa5a5a5a5 and selected[1]['return']==selected[2]['return']==0
    assert all(v['events']==selected[0]['events']and v['items']==selected[0]['items']for v in selected)
    records.append({'function':'native_resource_PopulateAndSelect','label':'missing-selected-name-unwritten-return-slot',
        'scope':'native unwritten selected slot; safe C zero return, all list effects/events equal','observations':selected})
    initialize(guests,lookup)
    parent='P'*240;child='中'*200;disk=FS.disk_image(FS.long_records(parent,b'PARENT~1   ',16,2,0))
    raw=b''.join(FS.long_records(child,b'CHILD   DIR',16,4,0));assert len(raw)==544
    disk[100]=raw[:512];disk[101]=raw[512:]+bytes(480);disk[102]=bytes(512)
    fat=FS.fat12({2:3,3:0xfff,4:0xfff})
    for base in [20,30]:
        for j in range(10):disk[base+j]=fat[j*512:(j+1)*512]
    FS.initialize_fs(guests,disk);path=b'A:\\'+parent.encode()+b'\\';observations=[]
    for i,g in enumerate(guests):
        g.remote.write(F.DATA,path+b'\0');calls=[]
        if i==0:
            def strcpy_prefix(r,v):
                data=g.cstring(v[7])
                if data==child.encode('gbk'):
                    child_base=v[18]+4+488
                    offset=v[6]-child_base
                    calls.append({'destination':hex(v[6]),'copied_bytes_including_NUL':len(data)+1,
                        'native_child_base':hex(child_base),'offset':offset,'local_capacity':600,
                        'actual_native_SP_plus488_child_base':True,
                        'would_write_past_local':offset+len(data)+1>600,'registers':v})
                    raise PrefixCaptured()
                return {'observe':'native-prefix-strcpy','source_bytes':len(data)}
            g.observers[lookup[i]['native_runtime_strcpy']]=strcpy_prefix
        try:
            try:
                value,events=g.run(lookup[i]['native_resource_ScanDirectoryCounts'],[F.WIN,F.DATA,F.DATA+800,F.DATA+804])
                assert i>0 and value is None
                observations.append({'guest':i,'scope':'C bounded descendant safety correction; ordinary parent scan completes',
                    'directories':F.u32(g.remote,F.DATA+800),'files':F.u32(g.remote,F.DATA+804),'events':events})
            except PrefixCaptured:
                assert i==0 and calls[0]['would_write_past_local'];observations.append({'guest':i,'scope':'factory prefix stopped before copy across600B child local','calls':calls})
        finally:
            if i==0:g.observers.pop(lookup[i]['native_runtime_strcpy'])
    assert observations[1]['directories']==observations[2]['directories']==0
    assert observations[1]['files']==observations[2]['files']==0
    assert observations[1]['events']==observations[2]['events']
    records.append({'function':'native_resource_ScanDirectoryCounts','label':'on-media-LFN-assembled-child-over600',
        'scope':'valid on-media parent240B/child400B LFN would overflow native600B local; safe C skips unsupported descendant',
        'path_hex':path.hex(),'child_name_hex':child.encode('gbk').hex(),'observations':observations})
    # Real malloc pressure is applied at the stat service entry, not a return
    # fixture for the already recovered stat/get-free algorithms.
    initialize(guests,lookup);FS.initialize_fs(guests);observations=[]
    import resource_manager_gui_runtime as GUI
    for i,g in enumerate(guests):
        g.remote.write(STACK-0x4000,bytes([0xa5])*0x4000)
        for address,text in [(0x23072dc,b'A:\\DIR\\'),(0x23079ec,b'A:\\'),(0x2307794,b'FIRST.TXT')]:g.remote.write(address,text+b'\0')
        info=[]
        def stat_pressure(r,v):
            info.append(v[7]);pressure=[]
            for amount in [HEAP_SIZE-4096,*([256]*20)]:
                value,_=GUI.run_actual(g,lookup[i]['native_runtime_malloc'],[amount],g.handlers,{},stack=0x27ee000,stop=0x27ff060)
                if value:pressure.append(value)
                elif amount==256:break
            assert pressure and GUI.run_actual(g,lookup[i]['native_runtime_malloc'],[522],g.handlers,{},stack=0x27ee000,stop=0x27ff060)[0]==0
            r.setregs(v);return {'observe':'actual-heap-pressure-at-stat','allocations':len(pressure)}
        def free_prefix(r,v):
            raw=r.read(info[-1],24);row={'stat_fields_before_get_free':raw.hex(),'mode':struct.unpack_from('<H',raw,2)[0],'size':struct.unpack_from('<I',raw,8)[0]}
            if i==0:
                observations.append({'guest':i,'scope':'factory stat OOM returned without initializing consumed private fields; prefix before get_free',**row})
                assert row['size']==0xa5a5a5a5;raise PrefixCaptured()
            assert row['mode']==row['size']==0
            return {'observe':'safe-stat-private-fields','mode':row['mode'],'size':row['size']}
        g.observers[lookup[i]['native_fs_stat']]=stat_pressure;g.observers[lookup[i]['native_fs_get_free']]=free_prefix
        try:
            try:
                value,events=g.run(lookup[i]['native_resource_PasteSelection'],[F.WIN]);assert i>0 and value is None
                observations.append({'guest':i,'scope':'C real stat/get-free OOM completes with insufficient-space policy','events':events})
            except PrefixCaptured:assert i==0
        finally:
            g.observers.pop(lookup[i]['native_fs_stat']);g.observers.pop(lookup[i]['native_fs_get_free'])
    assert observations[1]['events']==observations[2]['events']
    records.append({'function':'native_resource_PasteSelection','label':'real-stat-and-free-space-OOM-output-initialization','observations':observations})
    initialize(guests,lookup);FS.initialize_fs(guests,status={('read',n):-1 for n in range(1,100)});observations=[]
    for i,g in enumerate(guests):
        g.remote.write(STACK-0x4000,bytes([0xa5])*0x4000);g.remote.write(0x2307538,b'FIRST.TXT\0');g.remote.write(0x23072dc,b'A:\\\0');entry=[]
        def first_observer(r,v):
            entry.append(v[8]);return {'observe':'actual-fallback-FindFirst','attributes':v[7]}
        def fopen_prefix(r,v):
            if entry:
                size=F.u32(r,entry[-1]+4)
                if i==0:
                    assert size==0xa5a5a5a5;observations.append({'guest':i,'scope':'factory prefix after failed FindFirst; native later reads unwritten size','ff_fsize':hex(size)});raise PrefixCaptured()
                assert size==0
            return {'observe':'actual-fallback-fopen','unwritten_size_initialized':bool(entry)}
        g.observers[lookup[i]['native_fs_findfirst']]=first_observer;g.observers[lookup[i]['native_fs_fopen']]=fopen_prefix
        try:
            try:
                value,events=g.run(lookup[i]['native_resource_PropertiesWindowProc'],[F.WIN,0x60,0,0]);assert i>0
                observations.append({'guest':i,'scope':'C actual media-failure path; display consumes deterministic initialized size/free fields','return':value,'events':events})
            except PrefixCaptured:assert i==0
        finally:
            g.observers.pop(lookup[i]['native_fs_findfirst']);g.observers.pop(lookup[i]['native_fs_fopen'])
    assert observations[1]['events']==observations[2]['events']and observations[1]['return']==observations[2]['return']
    records.append({'function':'native_resource_PropertiesWindowProc','label':'all-sector-reads-fail-unwritten-fallback-size','observations':observations})
    report={'result':'PASS_EXPLICIT_SAFETY_CORRECTIONS','ordinary_factory_equivalence_cases':0,'observations':records}
    (out/'safety-validation.json').write_text(json.dumps(report,indent=2)+'\n');return report
