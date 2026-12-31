"""Actual normal Alarm→Time confirmation with genuine GUI/fonts/DC/GAL/FS/RTC.

Caller creates and owns fresh original/main/moved guests and immutable C
modules. Only physical medium block read/write is an explicit boundary.
The input is a real application SDK OnIdle callback posting normal Enter.
"""
import source_tree
from contextlib import ExitStack
from pathlib import Path
import ast,collections,hashlib,json,os,struct,subprocess
from test_c_recovery import config,STOP,STACK
from test_system_c import RET
from gui_lifecycle_cases import initialize,U,W,INPUT
from gui_lifecycle_natural import active_gui
from gui_lifecycle_scope import owned_scope
from oracle_module_ownership import _require,validate_live_module_pair
from c33_assembly import symbols
from c33_link_relocations import repair
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
import alarm_service_fs_fixture as FS
F=Path(__file__).resolve().parents[1]
SDK=Path(os.environ['BBK9288S_SDK_INCLUDE'])
CODE=0x27c0000;STATE=0x270b000
EXTRA_RAM=((CODE,0x1000),(STATE,20))
REQUIRED={'native_fs_dma_copy','native_gui_PutSubImageArea','native_time_settings','native_time_WriteClock','native_rtc_SetCurrDateTime','native_rtc_GetCurrDateTime','native_alarm_GetNewestAlarmInfo','native_alarm_OpenSettings','native_alarm_ValidateRecord','native_fs_fread'}
class Trace:
    def __init__(self,r):
        self.remote=r;self.owned=set();self.active=self.owned;self.negative=set();self.positive={};self.entries=[];self.owner=None
    def __getattr__(self,name):return getattr(self.remote,name)
    def add(self,at):
        if at not in self.owned:assert self.remote.command(f'Z0,{at:x},2')=='OK';self.owned.add(at)
    def close(self):
        for at in tuple(self.owned):assert self.remote.command(f'z0,{at:x},2')=='OK';self.owned.remove(at)
    def command(self,text):
        reply=self.remote.command(text)
        if text.startswith(('Z0,','z0,'))and reply=='OK':
            at=int(text.split(',')[1],16)
            if text.startswith('Z0,'):self.owned.add(at)
            else:self.owned.discard(at)
        if text!='c':return reply
        for _ in range(200000):
            assert reply.startswith(('T05','S05')),reply
            v=self.remote.regs();pc=v[16]
            assert pc not in self.negative,('old recovered body reached',hex(pc),v)
            if pc in(FS.BLOCK_READ,FS.BLOCK_WRITE):
                assert self.owner.model is not None,'unexpected physical medium access before mounting'
                value=FS.CacheGuestAdapter.block(self.owner,v)
                v[4]=value;v[16]=RET;self.remote.setregs(v)
                reply=self.remote.command('c');continue
            if pc not in self.positive:return reply
            name=self.positive[pc];self.entries.append({'function':name,'PC':pc,'SP':v[18],'args':v[6:10]})
            assert self.remote.command(f'z0,{pc:x},2')=='OK'
            assert self.remote.command('s').startswith(('T05','S05'))
            assert self.remote.command(f'Z0,{pc:x},2')=='OK'
            reply=self.remote.command('c')
        raise AssertionError('bounded actual-entry observer exhausted')

def probe(out,n):
    out.mkdir()
    prefix=next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
    code='#define GUI_TOOLBAR_USE_SDK_EXTENT 1\n#define GUI_MENU_SUPPORT_USE_SDK_TYPES 1\n'+prefix+'''\n#include "gui/guiMsg.h"
typedef unsigned U;
U native_gui_GetActiveWindow(void);int native_gui_PostMessage(int,int,U,U);
__attribute__((used,noinline)) void time_commit_idle(T_MSG_pMsgQueue q,T_BOOL can_return){
 volatile U*s=(volatile U*)0x270b000;U h=native_gui_GetActiveWindow();s[3]=(U)q;s[4]=can_return;++s[0];
 if(!h)return;s[1]=h;
 if(s[0]>8){s[2]=0xbad;native_gui_PostMessage((int)h,0x10,1,0);return;}
 native_gui_PostMessage((int)h,0x10,28,0);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&time_commit_idle),T_MSG_IdleHandler),"actual SDK idle callback");
__attribute__((used,noinline)) U install_time_commit_idle(void){
 T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;U old=(U)q->OnIdle;q->OnIdle=time_commit_idle;return old;
}
'''
    source=out/'idle.c';source.write_text(code,encoding='utf8');tc=config.TOOLCHAIN
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(SDK),*source_tree.sources(F/'src').includes,'-c',str(source),'-o',str(out/'idle.o')],check=True)
    script=out/'idle.ld';script.write_text('ENTRY(time_commit_idle) SECTIONS { . = 0x27c0000; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no fixture data") /DISCARD/ : {*(.comment*) *(.note*) *(.llvm_addrsig)}}\n'+'\n'.join(name+' = '+hex(n[name])+';'for name in('native_gui_GetActiveWindow','native_gui_PostMessage'))+'\n')
    elf=out/'idle.elf';binary=out/'idle.bin';subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(out/'idle.o'),'-o',str(elf)],check=True);repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    syms=symbols(elf,tc/'llvm-readelf.exe');return binary.read_bytes(),syms['install_time_commit_idle']

def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('actual Alarm natural requires three owners')
    contexts=[getattr(g,'alarm_service_inputs',None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('exact actual Alarm caller context required')
        if c['fresh_hardware_family']!='Alarm_service'or set(c['breakpoints'])!={STOP}:raise ValueError('Alarm dedicated/disposed context differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('actual Alarm owner order differs')
        assert all(arg in g.process.args for arg in REQUIRED_GUEST_QEMU_ARGS)
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('Alarm profile identity differs')
    if not REQUIRED<={f['name']for f in spec['functions']}:raise ValueError('actual Alarm C dependency missing')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];traces=[];values=[];primary=None
    required=REQUIRED
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing ambiguous actual Alarm GUI alias')
            saved.append((g,dict(vars(g)),[(at,g.remote.read(at,size))for at,size in EXTRA_RAM]))
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup:
            for i,a in enumerate(adapters):
                assert a.initialized_data_module is contexts[i]['module']
                t=Trace(a.remote);t.owner=a;a.remote=t;traces.append(t);cleanup.callback(t.close)
                a.negative=t.negative;a.model=None;a.events=[];a.last_block_events=[]
                if i:
                    t.negative.update(int(f['start'],0)for f in spec['functions'])
                    for at in t.negative:t.add(at)
                for name in required|{'native_gui_InitGUI','native_gui_TerminateGUI','native_gui_CreateMainWindow','native_gui_DestroyMainWindow','native_gui_GetMessage','native_gui_PostMessage','native_time_WindowProc'}:
                    t.positive[lookup[i][name]]=name;t.add(lookup[i][name])
                for alias,word in spec['imports'].items():
                    at=int(word,0)
                    if 0x2000e54<=at<0x2099016 and at not in t.positive:t.positive[at]='native-import:'+alias;t.add(at)
                for at in(FS.BLOCK_READ,FS.BLOCK_WRITE):
                    assert all(not int(f['start'],0)<=at<int(f['end'],0)for f in spec['functions']),'medium fixture bypasses selected C';t.add(at)
            for i,a in enumerate(adapters):
                trace=traces[i]
                initialize(a,lookup[i],spec,i);active_gui(a,lookup[i],i,spec,out,'time')
                heap=a.remote.read(0x231a790,20)
                FS.mount(a,lookup[i],FS.disk_image(FS.payload(daily=[FS.time(6,0,attr=129),FS.time(),FS.time()])))
                a.remote.write(0x231a790,heap);assert a.remote.read(0x231a790,20)==heap
                code,install=probe(out/('probe-'+str(i)),lookup[i]);a.remote.write(CODE,code);a.remote.write(STATE,bytes(20));previous=a.run(install,[])[0];assert previous==lookup[i]['native_gui_lifecycle_AcquireEvents']
                before=a.remote.read(0x231a790,20).hex();ret,events=a.run(lookup[i]['native_time_settings'],[0x12345678]);assert ret==0 and not events
                hit=collections.Counter(e['function']for e in trace.entries);assert required<=hit.keys(),('missing actual commit dependency',required-hit.keys())
                remaining={k:v for k,v in hit.items()if k.startswith('native-import:')}
                assert not remaining,('unrecovered ordinary native dependency',remaining)
                idle=list(struct.unpack('<5I',a.remote.read(STATE,20)));assert idle[0]<=8 and idle[1]and idle[2]==0
                value={'return':ret,'idle':idle,'Time36':a.remote.read(0x2306ffc,36).hex(),'format':a.remote.read(0x3fdd,1).hex(),'alarm8':a.remote.read(0x3fc0,8).hex(),'RTC10':a.remote.read(0x40151,10).hex(),'front':a.remote.read(0x3c2580,9600).hex(),'shadow':a.remote.read(0x3c0000,9600).hex(),'heap_before':before,'heap_after':a.remote.read(0x231a790,20).hex(),'FS_globals':a.remote.read(FS.GLOBALS,FS.GLOBALS_SIZE).hex(),'disk':{str(k):hashlib.sha256(v).hexdigest()for k,v in sorted(a.model['disk'].items())},'required_actual_entries':{k:hit[k]for k in sorted(required)},'remaining_native_import_entries':{k:v for k,v in sorted(hit.items())if k.startswith('native-import:')}}
                (out/('raw-heap-after-'+str(i)+'.bin')).write_bytes(a.remote.read(0x2720000,0x10000))
                a.remote.write(0x2293144,W(previous));a.run(lookup[i]['native_gui_TerminateGUI'],[]);value['shutdown_heap']=a.remote.read(0x231a790,20).hex();values.append(value)
                (out/('implementation-'+str(i)+'.json')).write_text(json.dumps({'value':value,'actual_entries':trace.entries,'physical_block_events':a.events},indent=2)+'\n');print('ACTUAL_TIME_COMMIT',i,'PASS',flush=True)

            if values[1:]!=values[:1]*2:
                (out/'first-difference.json').write_text(json.dumps(dict(values=values,different_fields=[[k for k in values[0]if v[k]!=values[0][k]]for v in values[1:]]),indent=2)+'\n')
                raise AssertionError('actual Alarm Time/FS/RTC commit differs')
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for i,t in enumerate(traces):(out/('entry-trace-'+str(i)+'.json')).write_text(json.dumps(t.entries,indent=2)+'\n')
        for g,namespace,memory in reversed(saved):
            try:
                for at,data in reversed(memory):g.remote.write(at,data)
                for at,data in memory:assert g.remote.read(at,len(data))==data
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as error:errors.append(repr(error))
        (out/'actual-natural-input-lease.json').write_text(json.dumps(dict(primary_error=primary,errors=errors,metadata_and_probe_RAM_restored=not errors,hardware_disposal_required=True),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    row=dict(function='native_time_settings',label='normal-natural-Time-commit-real-Alarm-FS-RTC',return_value=0,digest=hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest())
    return dict(result='PASS',case_count=1,cases=[row],per_function={'native_time_settings':1},scope='real GUI/queue/fonts/controls/GAL and full Time→Alarm→FAT/RTC confirmation; physical block boundary only; no ordinary native imports observed',actual_required_entries=sorted(required),actual_implementation_values=values,GUI_font_frame_control_return_or_active_PC_fixtures=False,raw_dead_heap_retained_separately_without_all_bytes_claim=True,physical_device=False,NAND_opened=False)
