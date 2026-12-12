"""Actual RawEvent and ROS software task/flag/clock consumers.

Physical device IRQ sources are explicitly quiesced by the test application.
This does not validate asynchronous hardware touch sampling or the power edge.
"""
from contextlib import ExitStack
from pathlib import Path
import ast,collections,gzip,hashlib,json,re,struct,subprocess
from test_c_recovery import STOP,STACK,config
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,U,W
from oracle_module_ownership import _require,validate_live_module_pair
from test_runtime_bitmap_expand import Entries
from c33_assembly import symbols
from c33_link_relocations import repair
FAMILY_FUNCTIONS=('native_gui_event_WaitRawEvent',)
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data','native_ros_sys_ini','native_ros_vcre_tsk','native_ros_sta_tsk','native_ros_sys_sta','native_ros_set_flg','native_ros_clr_flg','native_ros_twai_flg','native_ros_sys_clk','native_ros_rot_rdq','native_ros_ext_tsk','native_ros_schedule_save_context')
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':29,'function_calls':29}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
REQUIRE_NO_PHYSICAL_INTERRUPTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='raw_event_inputs'
LABEL='GUI_RawEvent1'
CODE=0x27c0000;STATE=0x270b000;TCBS=0x231a310
EXTRA_RAM=((CODE,0x2000),(STATE,0x200),(0x2798000,0x8000),(0x27a8000,0x8000))

def application(out,n):
    out.mkdir(exist_ok=False);F=Path(__file__).resolve().parents[1];R=Path(config.SOURCE).resolve().parents[2]
    # Resolve the actual pinned SDK include through the build configuration.
    import os
    sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']);assert sdk.is_dir()
    source=out/'raw_event_task_application.c';source.write_bytes((Path(__file__).parent/source.name).read_bytes())
    prefix=next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets));header=out/'SDK.h';header.write_text('#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n'+prefix)
    tc=config.TOOLCHAIN;obj=out/'application.o'
    cmd=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(F/'src'),'-I',str(sdk),'-include',str(header),'-c',str(source),'-o',str(obj)]
    p=subprocess.run(cmd,capture_output=True);(out/'compile.log').write_bytes(p.stdout+p.stderr);assert not p.returncode,p.stderr.decode(errors='replace')
    references=sorted({v for v in re.findall(r'\bnative_\w+\b',source.read_text())if v in n})
    script=out/'application.ld';script.write_text('ENTRY(raw_event_test_prepare) SECTIONS { . = '+hex(CODE)+'; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"caller owns application state") /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n'+'\n'.join(k+' = '+hex(n[k])+';'for k in references)+'\n')
    elf=out/'application.elf';binary=out/'application.bin';p=subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],capture_output=True);(out/'link.log').write_bytes(p.stdout+p.stderr);assert not p.returncode,p.stderr.decode(errors='replace')
    repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    data=binary.read_bytes();assert len(data)<=0x2000
    return data,symbols(elf,tc/'llvm-readelf.exe')

class Trace(Entries):
    """Read-only first-instruction entry observer, including the real fifth arg."""
    def command(self,text):
        reply=self.remote.command(text)
        if text!='c':return reply
        for _ in range(100000):
            assert reply.startswith(('T05','S05')),reply
            v=self.remote.regs();pc=v[16]
            assert pc not in self.negative,('guarded old/unclosed ordinary provider',hex(pc),v)
            if pc not in self.names:return reply
            row={'function':self.names[pc],'PC':pc,'SP':v[18],'args':v[6:10]}
            if row['function']=='native_ros_twai_flg':row['fifth_timeout']=struct.unpack('<i',self.remote.read(v[18]+4,4))[0]
            self.events.append(row)
            assert self.remote.command(f'z0,{pc:x},2')=='OK';assert self.remote.command('s').startswith(('T05','S05'));assert self.remote.command(f'Z0,{pc:x},2')=='OK'
            reply=self.remote.command('c')
        raise AssertionError('bounded raw-event observer exhausted')

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('raw event requires three caller owners')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise raw-event context required')
        if c['fresh_hardware_family']!=LABEL or set(c['breakpoints'])!={STOP}:raise ValueError('fresh raw-event family/STOP differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('raw-event owner implementation differs')
        irq_log=getattr(g,'physical_interrupt_log',None);args=g.process.args
        if not isinstance(irq_log,Path)or not irq_log.is_file()or '-d'not in args or args[args.index('-d')+1]!='int'or '-D'not in args or args[args.index('-D')+1]!=str(irq_log):raise ValueError('actual owned physical IRQ log is required')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('raw-event profile identity differs')
    table={f['name']:f for f in spec['functions']};row=table.get(FAMILY_FUNCTIONS[0])
    if row is None or(row['start'],row['end'],row['source'],row['return'])!=('0x2067fe4','0x20680b8','gui_raw_event.c','unsigned'):raise ValueError('raw-event exact private ABI differs')
    if not set(REQUIRED_C_PROVIDERS)<=table.keys():raise ValueError('raw-event ROS closure incomplete')
    if spec['imports'].get('native_launcher_backend_audio')!='0x200867c':raise ValueError('power edge status changed; re-audit required')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:]);return spec,contexts

def exercise(guests,lookup,out):
    spec,contexts=validate(guests,lookup);out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];traces=[];records=[];counts=collections.Counter();primary=None
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing existing GUI lifecycle alias')
            saved.append((g,dict(vars(g)),[(a,g.remote.read(a,size))for a,size in EXTRA_RAM]));g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup,gzip.open(out/'raw-three-way.jsonl.gz','wt',encoding='utf8')as raw:
            applications=[]
            for i,g in enumerate(adapters):
                names={lookup[i][f['name']]:f['name']for f in spec['functions']if f['source'].startswith('ros_')or f['name']in FAMILY_FUNCTIONS}
                negative=({lookup[0][f['name']]for f in spec['functions']}if i else set())|{0x14,0x74,0x1584,0x200867c}|{int(v,0)for v in spec['imports'].values()if 0x2000e54<=int(v,0)<0x2099016}
                irq_targets={vector:U(g.remote,0x2000000+vector*4)for vector in(42,64,70)}
                assert all(0x2000e54<=target<0x2400000 and not target&1 for target in irq_targets.values()),irq_targets
                negative.update(irq_targets.values())
                (out/('actual-physical-IRQ-targets-'+str(i)+'.json')).write_text(json.dumps({'implementation':i,'ROM_vectors':{str(k):hex(v)for k,v in irq_targets.items()},'all_original_and_C_roles_guarded':True,'expected_no_physical_interrupts':True},indent=2)+'\n')
                trace=Trace(g.remote,names,negative);g.remote=trace;traces.append(trace);cleanup.callback(trace.close)
                applications.append(application(out/('application-'+str(i)),lookup[i]))
            variants=[(preset,can,flags)for preset in(0,1)for can in(0,1)for flags in(1,16,4096,17,4097,4112,4113)]+[(0,1,0)]
            for case_index,(preset,can,flags)in enumerate(variants):
                label=('preset'if preset else'blocked')+'-can'+str(can)+'-flags'+hex(flags);values=[]
                for i,g in enumerate(adapters):
                    n=lookup[i];initialize(g,n,spec,i);trace=traces[i];start=len(trace.events);data,syms=applications[i];g.remote.write(CODE,data)
                    assert g.run(syms['raw_event_test_prepare'],[flags,can,preset])[0]==0
                    before=g.remote.read(TCBS,8*72);v=[0x13579bdf^j*0x01010101 for j in range(21)];v[6:10]=[0]*4;v[15]=0;v[16]=n['native_ros_sys_sta'];v[17]=0;v[18]=STACK;g.remote.write(STACK,W(STOP));g.remote.setregs(v)
                    marker=syms['raw_event_test_finished'];assert g.remote.command(f'Z0,{marker:x},2')=='OK'
                    try:assert g.remote.command('c').startswith(('T05','S05'));stopped=g.remote.regs();assert stopped[16]==marker,('unexpected raw task stop',list(map(hex,stopped)))
                    finally:assert g.remote.command(f'z0,{marker:x},2')=='OK'
                    state=list(struct.unpack('<32I',g.remote.read(STATE,128)));events=trace.events[start:];actual=collections.Counter(e['function']for e in events)
                    (out/('actual-stop-'+str(case_index)+'-'+str(i)+'.json')).write_text(json.dumps({'case':label,'state':state,'registers':stopped,'TCBs':g.remote.read(TCBS,8*72).hex(),'actual_events':events,'tick':g.remote.read(0x2319e04,8).hex()},indent=2)+'\n')
                    expected=1 if flags&1 else 2 if flags&16 else 32 if flags&4096 else 0
                    assert state[8]==expected and state[9]==state[16]==1 and not state[10]and not state[3]
                    assert state[5]==state[11]==0 and state[12]==1 and state[6]==1 and not state[7]and not state[13]
                    assert state[14]==(0 if preset or not flags else 1)
                    assert state[15]==(11 if not flags else 0)
                    assert actual['native_gui_event_WaitRawEvent']==actual['native_ros_twai_flg']==actual['native_ros_ext_tsk']==1
                    assert actual['native_ros_set_flg']==(1 if flags else 0)and actual['native_ros_sys_clk']==state[15]and actual['native_ros_rot_rdq']==state[15]
                    assert not actual['native_ros_ent_int'],'software-only raw test admitted physical IRQ'
                    assert actual['native_ros_schedule_save_context']>0
                    waits=[e for e in events if e['function']=='native_ros_twai_flg'];assert waits[0]['args'][1:]==[1,0x1011,3]and waits[0]['fifth_timeout']==(10 if can else -1)
                    # Verify only exact TCB-owned stack identities from actual APIs.
                    tcbs=bytearray(g.remote.read(TCBS,8*72));identity=[]
                    for index,top in((6,0x27a0000),(7,0x27b0000)):
                        at=index*72+16;address=struct.unpack_from('<I',tcbs,at)[0];producers=[e for e in events if e['function']=='native_ros_schedule_save_context'and top-0x8000<=e['SP']<top]
                        assert not address&3
                        if producers:
                            assert producers[-1]['SP']==address
                            identity.append({'task_id':index+1,'field':16,'actual':address,'producer_schedule_save_context_SP':producers[-1]['SP']});struct.pack_into('<I',tcbs,at,0)
                        else:
                            # An unswitched task keeps the actual sta_tsk-produced initial SP.
                            assert address==struct.unpack_from('<I',before,at)[0]
                            identity.append({'task_id':index+1,'field':16,'actual':address,'unchanged_initial_sta_tsk_frame':True})
                    if not preset:
                        at=6*72+28;address=struct.unpack_from('<I',tcbs,at)[0];assert address==waits[-1]['args'][0]and 0x2798000<=address<0x27a0000
                        identity.append({'task_id':7,'field':28,'actual':address,'producer_twai_flg_output':waits[-1]['args'][0]});struct.pack_into('<I',tcbs,at,0)
                    flag=U(g.remote,int(spec['bindings']['native_ros_flag_wait_root'],0))+20
                    row={'state':state,'before_TCBs_actual_C_created':before.hex(),'after_TCBs_exact_private_stack_identities':tcbs.hex(),'event_flag':g.remote.read(flag,20).hex(),'tick':g.remote.read(0x2319e04,8).hex(),'heap':g.remote.read(0x231a790,20).hex(),'MMIO':{hex(a):g.remote.read(a,size).hex()for a,size in((0x40270,8),(0x40280,8),(0x4819e,1),(0x40244,1))},'power_byte':g.remote.read(0x22681fb,1).hex(),'actual_provider_counts':dict(actual)}
                    raw.write(json.dumps({'case':label,'implementation':i,'value':row,'raw_TCBs':g.remote.read(TCBS,8*72).hex(),'raw_CPU':stopped,'exact_stack_identity_proof':identity,'actual_entry_trace':events})+'\n');raw.flush();values.append(row)
                if values[1:]!=[values[0],values[0]]:
                    (out/'first-difference.json').write_text(json.dumps({'case':label,'values':values},indent=2)+'\n');raise AssertionError(label+' differs')
                records.append({'function':FAMILY_FUNCTIONS[0],'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()});counts[FAMILY_FUNCTIONS[0]]+=1
                (out/'partial-cases.json').write_text(json.dumps(records,indent=2)+'\n');print('RAW_EVENT_ROS_TASK_PASS',len(records),label,flush=True)
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for i,t in enumerate(traces):(out/('actual-entry-observations-'+str(i)+'.json')).write_text(json.dumps(t.events)+'\n')
        for g,namespace,memory in reversed(saved):
            try:
                for a,data in reversed(memory):g.remote.write(a,data)
                for a,data in memory:assert g.remote.read(a,len(data))==data
                del g.gui_lifecycle_inputs;assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        (out/'extra-caller-lease.json').write_text(json.dumps({'primary_error':primary,'errors':errors,'extra_application_and_task_stacks_restored':not errors,'hardware_guests_must_be_disposed':True},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return {'result':'PASS','cases':records,'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'intentional_differences':[],'actual_ROS_tasks_flag_wait_wake_timeout':True,'software_flag_clock_producer_only':True,'physical_IRQ_touch_sampling_accepted':False,'actual_IRQ_vectors42_64_70_guarded_all_roles':True,'post_dispose_QEMU_int_log_zero_required':True,'power_edge_guarded_unclosed':'0x200867c','ordinary_returns_PC_results_injected':False,'physical_device':False,'NAND_opened':False}
