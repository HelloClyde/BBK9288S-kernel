"""Complete FS path/current-directory component, 1040 native equality calls.

The driver owns three stopped OracleGuest-compatible guests, compiled modules,
original/C symbol lookup and transport. The historical component explicitly
injects controlled stat API results, including errno/drive mutation, at each
implementation's actual stat entry. Separate real-stat chains execute the
recovered stat/FAT/cache providers with only the physical block fixture.
"""
from pathlib import Path
import collections,hashlib,json,random,struct
from test_c_recovery import ROOT,config
from test_system_c import OracleGuest
VOID_CONTRACTS=()
EXTRA_EXERCISES=('exercise_real_stat_chain',)
EXPECTED_COUNTS={'exercise':{'cases':1040,'function_calls':1040},
    'exercise_real_stat_chain':{'cases':32,'function_calls':32}}
STAT_COMPONENT_MODE='controlled-stat-API-fault-injection'

BASE=0x2760000

SIZE=0x8000

INPUT=BASE+0x100

OUTPUT=BASE+0x1000

CWD=[BASE+0x2000+0x800*i for i in range(4)]

HEAP=0x2740000

HEAP_SIZE=0x8000

HEAP_GLOBALS=0x231a790

DRIVE=0x2308840

ERROR=0x2308aa4

SLOTS=0x2391878

STAT=0x207db30

SEMS=0x2319ec4

RUNTIME_ERROR=0x2268278

FAMILY_FUNCTIONS=('native_fs_path_join','native_fs_path_select_directory',
    'native_fs_chdir','native_fs_chdir_core','native_fs_getcwd','native_fs_getcwd_core',
    'native_fs_getdcwd','native_fs_getdcwd_core','native_fs_getcwd2','native_fs_getcwd2_core',
    'native_fs_path_split_drive','native_runtime_memset','native_fs_paths_initialize',
    'native_fs_paths_reset_all','native_fs_paths_reset_drive')

def w(x):return struct.pack('<I',x&0xffffffff)

def ws(*v):return b''.join(w(x)for x in v)

class PersistentGuardRemote:
    """Local optimization: keep declared old-entry guards armed across calls."""
    def __init__(self,remote,guards):
        self.remote=remote;self.guards=set(guards)
        installed=[]
        try:
            for at in self.guards:
                assert remote.command(f'Z0,{at:x},2')=='OK';installed.append(at)
        except Exception:
            for at in reversed(installed):assert remote.command(f'z0,{at:x},2')=='OK'
            raise
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,text):
        if text.startswith(('Z0,','z0,'))and int(text.split(',')[1],16)in self.guards:return 'OK'
        return self.remote.command(text)
    def close_guards(self):
        for at in self.guards:assert self.remote.command(f'z0,{at:x},2')=='OK'
        self.guards.clear()

def _exercise(guests,lookup,out,limit=None):
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rng=random.Random(9288370);records=[];counts=collections.Counter();sequences=[]
    def sequence(actions,label,paths=None,drive=0,errno=0x76543210,
                 cwd_texts=(b'\\base\\sub',b'/other',b'\\',b'\\four'),
                 fix=(),stat_result=0,stat_mode=0x4000,stat_errno=77,
                 stat_mutate_drive=None,heap_bytes=HEAP_SIZE,slot_nulls=()):
        if limit is not None and len(records)>=limit:return
        raw=bytearray(rng.getrandbits(8)for _ in range(SIZE))
        raw[OUTPUT-BASE-1]=0x7e
        for at,text in zip(CWD,cwd_texts):raw[at-BASE:at-BASE+len(text)+1]=text+b'\0'
        if paths is not None:raw[INPUT-BASE:INPUT-BASE+len(paths)+2]=paths+b'\0\0'
        for at,data in fix:raw[at-BASE:at-BASE+len(data)]=data
        heap=bytes(rng.getrandbits(8)for _ in range(HEAP_SIZE))
        for i,g in enumerate(guests):
            g.remote.write(BASE,raw);g.remote.write(HEAP,heap)
            g.remote.write(DRIVE,w(drive));g.remote.write(ERROR,w(errno));g.remote.write(SLOTS,ws(*CWD))
            g.remote.write(RUNTIME_ERROR,w(0x456789ab))
            for slot in slot_nulls:g.remote.write(SLOTS+4*slot,w(0))
            g.remote.write(0x2319a00,bytes(0xb00))
            g.remote.write(0x2319df8,w(BASE+0x7000))
            sem=SEMS+12*4;g.remote.write(sem,ws(sem,sem)+bytes([1,1,0xa5,0x5a]))
            assert g.run(lookup[i]['native_heap_init'],[HEAP+0x100,HEAP+heap_bytes-0x100])[0]==0
        steps=[]
        for ordinal,(name,args)in enumerate(actions):
            if limit is not None and len(records)>=limit:break
            results=[];diagnostics=[]
            for index,g in enumerate(guests):
                def stat(remote,regs):
                    path,buffer=regs[6:8]
                    text=bytearray()
                    while True:
                        c=remote.read(path+len(text),1)[0]
                        if not c:break
                        text.append(c);assert len(text)<0x1000,'unbounded stat path'
                    before_drive=struct.unpack('<I',remote.read(DRIVE,4))[0]
                    # SDK 24-byte _stat, st_mode at +2. Other fields deliberately
                    # nonzero to distinguish field width/offset mistakes.
                    remote.write(buffer,struct.pack('<HHH2x4I',0x1234,stat_mode,0x5678,
                        0xabcdef01,0x23456789,0x3456789a,0x456789ab))
                    remote.write(ERROR,w(stat_errno))
                    if stat_mutate_drive is not None:remote.write(DRIVE,w(stat_mutate_drive))
                    diagnostics.append({'stat_output_pointer':hex(buffer),'registers':list(map(hex,regs))})
                    return stat_result&0xffffffff,{'kind':'unrecovered-stat-boundary',
                        'path_hex':bytes(text).hex(),'current_drive':before_drive,
                        'result':stat_result&0xffffffff,'mode':stat_mode,
                        'errno_from_backend':stat_errno,'mutated_drive':stat_mutate_drive}
                def forbidden(remote,regs):raise AssertionError('retained C provider entered '+hex(regs[16]))
                handlers={g.stat_fixture_entry:stat}
                if index:handlers.update({pc:forbidden for pc in g.remote.guards})
                value,events=g.run(lookup[index][name],[x&0xffffffff for x in args],handlers=handlers)
                results.append({'return':value,'events':events,'arena':g.remote.read(BASE,SIZE).hex(),
                    'heap':g.remote.read(HEAP,HEAP_SIZE).hex(),
                    'heap_globals':g.remote.read(HEAP_GLOBALS,20).hex(),
                    'drive':g.remote.read(DRIVE,4).hex(),'errno':g.remote.read(ERROR,4).hex(),
                    'runtime_errno':g.remote.read(RUNTIME_ERROR,4).hex(),
                    'cwd_slots':g.remote.read(SLOTS,16).hex(),'semaphore4':g.remote.read(SEMS+48,12).hex()})
            if results[1:]!=[results[0]]*2:
                differences=[]
                for i in [1,2]:
                    for field in results[0]:
                        if results[i][field]!=results[0][field]:
                            detail={'implementation':i,'field':field}
                            if field in ['arena','heap']:
                                a,b=map(bytes.fromhex,[results[0][field],results[i][field]])
                                origin=BASE if field=='arena'else HEAP
                                detail['bytes']=[{'address':hex(origin+j),'factory':a[j],'C':b[j]}for j in range(len(a))if a[j]!=b[j]][:50]
                            else:detail.update(factory=results[0][field],C=results[i][field])
                            differences.append(detail)
                failure={'name':name,'label':label,'ordinal':ordinal,'args':args,
                    'prior_steps':steps,'differences':differences,'results':results,
                    'cwd_texts_hex':[x.hex()for x in cwd_texts],'path_hex':paths.hex()if paths is not None else None}
                (out/'first-difference.json').write_text(json.dumps(failure,indent=2)+'\n')
                raise AssertionError(name+' '+label+' '+str(differences[:2]))
            counts[name]+=1;records.append({'function':name,'label':label+'-step-'+str(ordinal),
                'args':args,'return':results[0]['return'],'events':results[0]['events'],
                'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
            steps.append({'name':name,'args':args,'return':results[0]['return']})
            if len(records)%100==0:print('FS path/current-directory three-way PASS',len(records),flush=True)
        if len(actions)>1:sequences.append({'label':label,'steps':steps})
    def one(name,args,label,**kw):sequence([(name,args)],label,**kw)
    one('native_fs_paths_initialize',[],'initialize-four-522-byte-cwds',drive=1)
    one('native_fs_paths_initialize',[],'initialize-allocation-failure-preserves-slots',heap_bytes=0x220)
    one('native_fs_paths_reset_all',[],'reset-all-roots')
    for slot in range(4):
        one('native_fs_paths_reset_all',[],f'reset-all-null-slot-{slot}',slot_nulls=(slot,))
        one('native_fs_paths_reset_drive',[slot],f'reset-drive-{slot}')
        one('native_fs_paths_reset_drive',[slot],f'reset-null-drive-{slot}',slot_nulls=(slot,))
    sequence([('native_fs_paths_initialize',[]),('native_fs_getcwd',[OUTPUT,520]),
              ('native_fs_getcwd2',[OUTPUT+0x300,522]),('native_fs_paths_initialize',[]),
              ('native_fs_paths_reset_drive',[3])],'initialize-repeat-keeps-native-allocation-policy')
    paths=[b'',b'file',b'file.txt',b'.',b'..',b'./',b'.\\next',b'..\\next',
        b'../..',b'.././x',b'../../x',b'...',b'..x',b'.hidden',b'sub//file',
        b'sub\\\\file',b'/raw/../x',b'\\raw\\.\\',b'\x80x',b'\x81/file',b'\xff\\abc',
        b'\x80',b'\x81',b'\x81.',b'\x81/']
    for drive in [0,1]:
        for current in [b'\\',b'\\base\\sub',b'\\base\\',b'ROOT',b'']:
            for path in paths:
                one('native_fs_path_join',[drive,INPUT,OUTPUT],
                    f'join-{drive}-{current.hex()}-{path.hex()}',paths=path,
                    cwd_texts=(current,current,b'\\',b'\\'))
    split_paths=paths+[b'A:file',b'b:file',b'A:\\',b'b:/one/../two/',b'  a::file',
        b'  A::::\\x\\',b'Z:\\x',b'9:\\x',b'A:/',b'A:\\\\',b'  file']
    for drive in [0,1,-1]:
        for path in split_paths:
            one('native_fs_path_split_drive',[INPUT,OUTPUT],f'split-{drive}-{path.hex()}',paths=path,drive=drive)
    for size in [517,518,519,520,521]:
        for absolute in [False,True]:
            path=(b'\\'if absolute else b'')+b'x'*size
            one('native_fs_path_join',[0,INPUT,OUTPUT],f'path-bound-{size}-{absolute}',paths=path)
        for current_length in [size]:
            one('native_fs_path_join',[0,INPUT,OUTPUT],f'cwd-bound-{size}',paths=b'f',
                cwd_texts=(b'x'*current_length,b'\\',b'\\',b'\\'))
    for path in [b'file',b'\\abs',b'a:file',b'..\\next',b'\\\\']:
        for offset in [0,-1,1,8]:
            for name in ['native_fs_path_join','native_fs_path_split_drive']:
                args=[0,INPUT,INPUT+offset]if name.endswith('join')else[INPUT,INPUT+offset]
                one(name,args,f'alias-{name}-{path.hex()}-{offset}',paths=path)
    for maximum in [0,1,2,3,4,6,16,518,519,520,522]:
        for text in [b'',b'\\',b'\\base',b'\\base\\sub',b'x'*518,b'x'*519,b'x'*520]:
            for name in ['native_fs_getcwd','native_fs_getcwd_core','native_fs_getdcwd',
                         'native_fs_getdcwd_core','native_fs_getcwd2','native_fs_getcwd2_core']:
                args=[0,OUTPUT,maximum]if'getdcwd'in name else[OUTPUT,maximum]
                one(name,args,f'getter-{name}-{maximum}-{len(text)}',cwd_texts=(text,b'other',b'\\',b'\\'))
    for maximum in [0,1,4,16,520]:
        for name in ['native_fs_getcwd','native_fs_getcwd_core','native_fs_getdcwd_core']:
            args=[0,0,maximum]if'getdcwd'in name else[0,maximum]
            one(name,args,f'allocated-{name}-{maximum}')
    for name in ['native_fs_getcwd','native_fs_getdcwd','native_fs_getcwd2']:
        for offset in [-1,0,1,3]:
            args=[0,CWD[0]+offset,16]if'getdcwd'in name else[CWD[0]+offset,16]
            one(name,args,f'cwd-output-alias-{name}-{offset}')
    for drive in [-1,0,1,2,3,4]:
        for buffer in [0,OUTPUT]:
            one('native_fs_getdcwd',[drive,buffer,16],f'getdcwd-validation-{drive}-{buffer:x}')
    for current in [0,1,3]:
        for name in ['native_fs_getcwd','native_fs_getcwd2']:
            one(name,[OUTPUT,32],f'getter-current-drive-{name}-{current}',drive=current)
    for name in ['native_fs_getcwd2','native_fs_getcwd2_core']:
        for maximum in [0,3,16]:
            one(name,[0,maximum],f'cwd-size-query-{name}-{maximum}')
    for maximum in [0x80000000,0xfffffffe,0xffffffff,0x7fffffff]:
        for name in ['native_fs_getcwd','native_fs_getcwd_core','native_fs_getdcwd',
                     'native_fs_getdcwd_core','native_fs_getcwd2','native_fs_getcwd2_core']:
            args=[0,OUTPUT,maximum]if'getdcwd'in name else[OUTPUT,maximum]
            one(name,args,f'mapped-buffer-signed-limit-{name}-{maximum:x}')
    for requested in [0,1]:
        for result,mode in [(0,0x4000),(0,0x8000),(-1,0x4000)]:
            one('native_fs_path_select_directory',[requested,INPUT],
                f'directory-check-{requested}-{result}-{mode}',paths=b'\\exists',drive=1,
                stat_result=result,stat_mode=mode)
    for path in [b'file',b'..\\next',b'.',b'A:\\folder',b'b:relative',b'']:
        for result,mode in [(0,0x4000),(0,0x8000),(-1,0x4000)]:
            for name in ['native_fs_chdir','native_fs_chdir_core']:
                one(name,[INPUT],f'chdir-{name}-{path.hex()}-{result}-{mode}',paths=path,
                    stat_result=result,stat_mode=mode)
    one('native_fs_chdir',[0],'chdir-null-preserves-errno')
    one('native_fs_chdir',[INPUT],'chdir-allocation-failure',paths=b'folder',heap_bytes=0x220)
    one('native_fs_chdir',[INPUT],'stat-mutates-current-drive-after-select',paths=b'A:\\folder',stat_mutate_drive=1)
    for value in [0,0x5a,0x1234,0xffffffff]:
        for count in [0,1,2,16,520]:
            one('native_runtime_memset',[OUTPUT,value,count],f'memset-{value:x}-{count}')
    sequence([('native_fs_chdir',[INPUT]),('native_fs_getcwd',[OUTPUT,520]),
              ('native_fs_getcwd2',[OUTPUT+0x300,522]),
              ('native_fs_path_split_drive',[INPUT,OUTPUT+0x600]),
              ('native_fs_getdcwd',[2,OUTPUT+0x900,520])],
             'stateful-relative-chdir-getters',paths=b'b:folder')
    return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),
        'cases':records,'stateful_sequences':sequences,
        'scope':{'whole_2078_byte_path_current_directory_family_plus_memset_support':True,
            'RAM_heap_metadata_errno_cwd_slots_semaphore_events_and_defined_returns_exact':True,
            'existing_C_heap_string_and_ROS_semaphore_providers_executed':True,
            'only_unrecovered_stat_filesystem_interface_is_fixture':True,
            'stat_pointer_stack_address_recorded_as_diagnostic_not_cross_caller_ABI':True,
            'inactive_callee_stack_not_public_output':True,'normal_callee_registers_SP_checked':True,
            'ordinary_condition_codes_not_public_RET_contract':True,'NAND':False,'SD':False,'DMA':False}}


class FSPathGuestAdapter:
    """Explicit local OracleGuest.run receiver; never mutates caller guests."""
    def __init__(self,guest,guards,*,stat_fixture_entry,mode):
        assert mode==STAT_COMPONENT_MODE,'stat injection requires explicit component scope'
        self.remote=PersistentGuardRemote(guest.remote,guards)
        self.void_entries=set(getattr(guest,'void_entries',set()))
        self.stat_fixture_entry=stat_fixture_entry;self.stat_trace=[]
    def run(self,address,args,handlers=None):
        scoped=dict(handlers or{})
        if self.stat_fixture_entry in scoped:
            scoped[self.stat_fixture_entry]=stat_component_handler(
                self.stat_fixture_entry,address,scoped[self.stat_fixture_entry],self.stat_trace)
        return OracleGuest.run(self,address,args,handlers=scoped)
    def close(self):self.remote.close_guards()

REQUIRED_C_PROVIDERS=('native_runtime_malloc','native_runtime_free','native_runtime_strlen',
    'native_runtime_strcpy','native_heap_init','native_heap_allocate','native_heap_release',
    'native_heap_shift_lower','native_heap_shift_higher','native_ros_twai_sem','native_ros_sig_sem')

def stat_component_handler(entry,subject,original,trace):
    def stat(remote,regs):
        assert regs[16]==entry,'stat fixture reached wrong entry'
        trace.append({'subject':hex(subject),'actual_stat_entry':hex(regs[16]),
            'path_argument':hex(regs[6]),'output_argument':hex(regs[7]),'mode':STAT_COMPONENT_MODE})
        return original(remote,regs)
    return stat

def stat_component_plan(lookup):
    """Only the exact named stat API is a permitted component injection site."""
    assert len(lookup)==3 and lookup[0].get('native_fs_stat',STAT)==STAT
    plan=[]
    for index,values in enumerate(lookup):
        entry=values.get('native_fs_stat',STAT)
        assert entry==STAT or index and 0x2396000<=entry<0x27e0000,'invalid named stat provider'
        assert entry not in {values[name]for name in (*FAMILY_FUNCTIONS,'native_fs_stat_core','native_fs_stat_file')
            if name in values},'stat API boundary cannot be another recovered function'
        plan.append({'guest':index,'entry':entry,'provider_recovered':entry!=STAT})
    return plan


def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    adapters=[];plan=stat_component_plan(lookup)
    return_scratch=[guest.remote.read(0x27ff020,2)for guest in guests]
    try:
        for i,guest in enumerate(guests):
            assert not i or all(name in lookup[i]and lookup[i][name]!=lookup[0][name]
                       for name in REQUIRED_C_PROVIDERS), 'existing heap/string/ROS C providers required'
            guards={old for name,old in lookup[0].items()
                if i and name in lookup[i]and lookup[i][name]!=old and lookup[i][name]>=0x2396000}
            assert not i or {lookup[0][name]for name in FAMILY_FUNCTIONS}<=guards
            assert not plan[i]['provider_recovered']or STAT in guards,'old stat must remain forbidden'
            adapters.append(FSPathGuestAdapter(guest,guards,stat_fixture_entry=plan[i]['entry'],mode=STAT_COMPONENT_MODE))
        result=_exercise(adapters,lookup,out)
        assert result['case_count']==result['function_calls']==1040
        assert set(result['per_function'])==set(FAMILY_FUNCTIONS)
        fixture_calls=sum(event['kind']=='unrecovered-stat-boundary'for row in result['cases']for event in row['events'])
        assert all(len(adapter.stat_trace)==fixture_calls for adapter in adapters)
        result['scope'].update({'caller_owns_guests_loading_and_transport':True,
            'explicit_local_adapter_no_OracleGuest_or_guest_monkeypatch':True,
            'all_recovered_old_entry_breakpoints_reserved_during_exercise':True,
            'caller_must_not_own_the_same_reserved_old_entry_breakpoints':True,
            'only_unrecovered_stat_filesystem_interface_is_fixture':False,
            'stat_component_mode':STAT_COMPONENT_MODE,'stat_actual_boundary_plan':plan,
            'stat_boundary_injections_per_guest':fixture_calls,
            'historical_record_event_kind_retained_for_exact_digest_comparison':True,
            'component_does_not_claim_real_stat_execution':True,
            'all_other_recovered_old_entries_including_stat_stay_forbidden':True})
        Path(out).mkdir(parents=True,exist_ok=True)
        (Path(out)/'stat-component-boundary-trace.json').write_text(json.dumps(
            {'mode':STAT_COMPONENT_MODE,'plan':plan,'actual_entry_traces':[a.stat_trace for a in adapters]},indent=2)+'\n')
        return result
    finally:
        for adapter in adapters:adapter.close()
        for guest,raw in zip(guests,return_scratch):guest.remote.write(0x27ff020,raw)


def exercise_real_stat_chain(guests,lookup,out):
    from fs_real_path_oracle import exercise
    return exercise(guests,lookup,out)
