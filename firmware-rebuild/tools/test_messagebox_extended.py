"""Fresh disposed hardware VMs; actual initialized GUI and modal consumers."""
import source_tree
from messagebox_integration_harness import *
from c33_assembly import symbols
from c33_link_relocations import repair
import subprocess,collections,gzip,ast
import shutil
from types import SimpleNamespace
from gui_lifecycle_cases import initialize,HEAP,HEAP_BYTES
from gui_lifecycle_natural import active_gui
from test_gui_fillbox import frame_contracts
from gui_combo_edit_scope import _Guest
CODE=0x27c0000;STATE=0x270b000

class NaturalRemote:
 """Read-only body-entry observer, including actual first-opcode execution."""
 def __init__(self,r):self.remote=r;self.positive={};self.negative=set();self.owned=set();self.real_entries=[]
 def __getattr__(self,n):return getattr(self.remote,n)
 def add(self,at):
  if at not in self.owned:assert self.remote.command(f'Z0,{at:x},2')=='OK';self.owned.add(at)
 def unown(self,at):
  assert self.remote.command(f'z0,{at:x},2')=='OK';self.owned.remove(at)
 def guards(self,addresses):
  self.negative=set(addresses)
  for at in self.negative:self.add(at)
 def command(self,t):
  result=self.remote.command(t)
  if t!='c':return result
  while True:
   v=self.remote.regs();pc=v[16]
   if pc in self.negative:
    self.failure.write_text(json.dumps({'PC':hex(pc),'all21_registers':v,'stack128':self.remote.read(v[18],128).hex()},indent=2)+'\n',encoding='utf8')
    raise AssertionError(('old recovered body reached',hex(pc)))
   if pc not in self.positive:return result
   self.real_entries.append({'function':self.positive[pc],'PC':pc,'SP':v[18],'args':v[6:10]})
   assert self.remote.command(f'z0,{pc:x},2')=='OK'
   assert self.remote.command('s').startswith(('T05','S05'))
   assert self.remote.command(f'Z0,{pc:x},2')=='OK'
   result=self.remote.command('c')

def probe(out,n):
 out.mkdir(exist_ok=False);source=out/'idle.c'
 prefix=next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf8')).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
 source.write_text(prefix+'\n#include "gui/guiMsg.h"\n#include "native_gui_control.h"\n#include "native_gui_dialog.h"\n#include "native_recovered_calls.h"\n#include "native_runtime.h"\n'+'''
typedef unsigned U;
U native_gui_GetActiveWindow(void);U native_gui_GetFocusChild(U);
int native_gui_PostMessage(int,int,U,U);int native_gui_SendMessage(int,int,U,U);
__attribute__((used,noinline)) void messagebox_test_idle(T_MSG_pMsgQueue queue,T_BOOL is_return){
 volatile U*s=(volatile U*)0x270b000;s[4]=(U)queue;s[5]=is_return;U h=native_gui_GetActiveWindow();++s[0];
 if(s[0]>5){s[3]=0xbad;native_gui_PostMessage((int)h,0x11,27,0);return;}
 if(!h)return;s[2]=h;
 switch(s[1]){
 case 0:native_gui_PostMessage((int)h,0x11,27,0);break;
 case 1:{U c=native_gui_GetFocusChild(h);s[3]=c;native_gui_PostMessage((int)c,0x10,28,0);break;}
 case 2:native_gui_PostMessage((int)h,0x11,'n',0);break;
 case 3:native_gui_PostMessage((int)h,0x144,12,0);break;
 case 4:native_gui_PostMessage((int)h,0x66,0,0);break;
 }
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&messagebox_test_idle),T_MSG_IdleHandler),"actual SDK callback");
int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
static int ime_receiver(int window,int message,unsigned wp,unsigned lp){
 volatile U*s=(volatile U*)0x270b000;
 if(message==0x66){++s[7];native_gui_ShowWindow((unsigned)window,0);return 0;}
 return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&ime_receiver),T_GUI_WndProc),"actual SDK IME receiver callback");
__attribute__((used,noinline)) unsigned messagebox_test_setup_ime(void){
 volatile U*s=(volatile U*)0x270b000;native_gui_main_create p;
 p.style=0x20400000;p.exstyle=8;p.caption=(unsigned)"IME receiver";p.menu=0;p.icon=0;p.callback=ime_receiver;
 p.left=2;p.top=2;p.right=80;p.bottom=40;p.background=native_gui_GetWindowElementColor(33);p.additional_data=0;p.host=0;
 unsigned h=native_gui_CreateMainWindow(&p);s[6]=h;
 *(volatile unsigned*)0x238073c=h;*(volatile unsigned*)0x22931e8=1;return h;
}
__attribute__((used,noinline)) void messagebox_test_cleanup_ime(void){
 volatile U*s=(volatile U*)0x270b000;unsigned h=s[6];
 *(volatile unsigned*)0x238073c=0;*(volatile unsigned*)0x22931e8=0;
 native_gui_DestroyAllControls(h);native_gui_DestroyMainWindow(h);native_gui_ThrowAwayMessages(h);native_gui_MainWindowCleanup(h);
}
__attribute__((used,noinline)) unsigned messagebox_test_exhaust_heap(void){
 volatile U*s=(volatile U*)0x270b000;volatile U*p=(volatile U*)0x270b100;unsigned count=0,value;
 while(count<128&&(value=native_runtime_malloc(4096)))p[count++]=value;
 while(count<128&&(value=native_runtime_malloc(128)))p[count++]=value;
 s[8]=count;return count;
}
__attribute__((used,noinline)) void messagebox_test_release_heap(void){
 volatile U*s=(volatile U*)0x270b000;volatile U*p=(volatile U*)0x270b100;
 while(s[8]){unsigned n=s[8]-1;native_runtime_free(p[n]);s[8]=n;}
}
__attribute__((used,noinline)) unsigned messagebox_test_install(void){
 T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;unsigned old=(unsigned)q->OnIdle;q->OnIdle=messagebox_test_idle;return old;
}
''',encoding='utf8')
 obj=out/'idle.o';tc=config.TOOLCHAIN
 subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(R/'.deps/inputs/pinned-sdk-Down_Include'),*source_tree.sources(F/'src').includes,'-c',str(source),'-o',str(obj)],check=True)
 script=out/'idle.ld';script.write_text('ENTRY(messagebox_test_idle) SECTIONS { . = 0x27c0000; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no fixture state") /DISCARD/ : {*(.comment*) *(.note*) *(.llvm_addrsig)}}\n'+'\n'.join(k+' = '+hex(n[k])+';'for k in ['native_gui_GetActiveWindow','native_gui_GetFocusChild','native_gui_PostMessage','native_gui_SendMessage','native_gui_DefaultMainWinProc','native_gui_ShowWindow','native_gui_GetWindowElementColor','native_gui_CreateMainWindow','native_gui_DestroyAllControls','native_gui_DestroyMainWindow','native_gui_ThrowAwayMessages','native_gui_MainWindowCleanup','native_runtime_malloc','native_runtime_free'])+'\n',encoding='utf8')
 elf=out/'idle.elf';binary=out/'idle.bin'
 subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
 subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
 syms=symbols(elf,tc/'llvm-readelf.exe');return binary.read_bytes(),syms

def natural(out,mode,style,ime=False,exhaust=False):
 build=F/'build'/os.environ.get('BBK_MSGBOX_NATURAL_BUILD','MessageBox1272');kernel=build/'kernel-system-C.bin';spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
 cache=F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True)
 if not cache.exists():shutil.copyfile(build/'native/opcode-map.json.gz',cache)
 assert cache.read_bytes()==(build/'native/opcode-map.json.gz').read_bytes()
 primary=json.loads((build/'C/C-probe.json').read_text(encoding='utf8'));moved_dir=Path(os.environ.get('BBK_MSGBOX_MOVED_DIR')or A/'integration-ordinary/moved');moved=json.loads((moved_dir/'C-probe.json').read_text(encoding='utf8'))
 ns=[original_provider_symbols(spec),selected_C_provider_symbols(spec,{**primary['symbols'],**primary.get('CPU_labels',{}),**primary.get('C_support',{})}),selected_C_provider_symbols(spec,{**moved['symbols'],**moved.get('CPU_labels',{}),**moved.get('C_support',{})})]
 ns=[expand_provider_aliases(spec,n)for n in ns];gs=[];owner=None;adapters=[];values=[];handles=[];out.mkdir(exist_ok=False)
 try:
  for image,name in ((config.SOURCE,'original'),(kernel,'linked'),(config.SOURCE,'moved')):gs.append(OracleGuest(image,out,name))
  (out/'owned-PIDs.json').write_text(json.dumps([{'pid':g.process.pid,'argv':g.process.args}for g in gs],indent=2)+'\n',encoding='utf8')
  from timeout_observer import install
  for i,g in enumerate(gs):handles.append(install(g,out/'failure-state',str(i),implementation=i,context=lambda:{'mode':mode,'style':style}))
  owner=IsolatedModuleGuests(gs,[config.SOURCE,kernel,config.SOURCE],[None,primary,moved],ns,spec,hashlib.sha256((F/'profiles/system-c-recovery-9288s.json').read_bytes()).hexdigest(),[None,build/'C/C-probe.bin',moved_dir/'C-probe.bin'],config.QEMU)
  for i,g in enumerate(gs):
   g.void_entries={ns[i][f['name']]for f in spec['functions']if f['return']=='void'}
   g.fillbox_inputs={'profile':spec,'module':(None,primary,moved)[i]}
  frames=frame_contracts(gs,ns)
  for i,g in enumerate(gs):
   a=_Guest(g,NaturalRemote(g.remote));a.remote.failure=out/('old-entry-failure-'+str(i)+'.json');a.initialized_data_module=(None,primary,moved)[i];adapters.append(a)
   for name in ['native_runtime_initialize_data','native_gui_InitGUI','native_gui_TerminateGUI','native_gui_MessageBox','native_gui_messagebox_Proc','native_gui_messagebox_MouseHook','native_gui_messagebox_RegisterMouseHook','native_gui_messagebox_UnregisterHook','native_gui_DialogBoxIndirectParam','native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyControl','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_gui_GetMessage','native_gui_EndDialog','native_gui_DefaultDialogProc','native_gui_button_proc','native_gui_SetFocus','native_gui_SetTimer','native_gui_KillTimer']:
    a.remote.positive[ns[i][name]]=name;a.remote.add(ns[i][name])
   for name in ['native_gui_FocusRect','native_gui_PutImageArea','native_gui_MemToScreen','native_gui_ClipRectIntersect','native_gui_GetSysCharset','native_gui_menu_Paint','native_gui_menu_PaintItem','native_gui_menu_BarItemSize']:
    if name in ns[i]:a.remote.positive[ns[i][name]]=name;a.remote.add(ns[i][name])
   # Also inventory remaining native imports, including those which may
   # return without calling a recovered old entry. Data imports are excluded.
   for name,word in spec['imports'].items():
    address=int(word,0)
    if 0x2000e54<=address<0x2099016 and address not in a.remote.positive:
     a.remote.positive[address]='native-import:'+name;a.remote.add(address)
   if i:a.remote.guards({int(f['start'],0)for f in spec['functions']})
   initialize(a,ns[i],spec,i);active_gui(a,ns[i],i,spec,out,'modal')
   raw,probes=probe(out/('probe-'+str(i)),ns[i]);entry=probes['messagebox_test_idle'];install=probes['messagebox_test_install'];a.remote.write(CODE,raw);a.remote.write(STATE,W(0,mode,0,0,0,0,0,0,0))
   previous=a.run(install,[])[0];assert previous==ns[i]['native_gui_lifecycle_AcquireEvents']
   assert U(a.remote,0x2293144)==entry
   if ime:assert a.run(probes['messagebox_test_setup_ime'],[])[0] not in (0,0xffffffff)
   if exhaust:assert 0<a.run(probes['messagebox_test_exhaust_heap'],[])[0]<128
   a.remote.write(TEXT,b'Actual modal message box\0');a.remote.write(CAP,b'Factory C closure\0')
   before=a.remote.read(0x231a790,20).hex()
   result,events=a.run(ns[i]['native_gui_MessageBox'],[0,TEXT,CAP,style]);assert not events
   after=a.remote.read(0x231a790,20).hex()
   value={'return':result,'idle_state':list(struct.unpack('<9I',a.remote.read(STATE,36))),
    'heap_before':before,'heap_after':after,'messagebox_flags':a.remote.read(0x2380244,3).hex(),
    'hook_and_timer':a.remote.read(0x2292f10,8).hex(),'front':a.remote.read(0x3c2580,9600).hex(),
    'providers':dict(collections.Counter(x['function']for x in a.remote.real_entries))}
   if os.environ.get('BBK_MSGBOX_REQUIRE_NO_NATIVE_IMPORTS'):
    remaining={k:v for k,v in value['providers'].items()if k.startswith('native-import:')}
    assert not remaining,('remaining native imports on actual natural chain',remaining)
   assert result==(0xffffffff if exhaust else {0:9,1:1,2:7,3:0,4:2}[mode])
   if ime:assert value['idle_state'][7]==1
   if exhaust:assert before==after and value['messagebox_flags'][4:6]=='00'
   # UI target/focus are actual heap addresses; compare them exactly across VMs.
   assert (value['idle_state'][0]==0 and value['idle_state'][2]==0) if exhaust else (value['idle_state'][0]<=5 and value['idle_state'][2])
   a.remote.write(0x2293144,W(previous))
   if ime:a.run(probes['messagebox_test_cleanup_ime'],[])
   if exhaust:a.run(probes['messagebox_test_release_heap'],[])
   a.run(ns[i]['native_gui_TerminateGUI'],[])
   value['shutdown_heap']=a.remote.read(0x231a790,20).hex();values.append(value)
   (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
   with gzip.open(out/('trace-'+str(i)+'.json.gz'),'wt',encoding='utf8')as stream:json.dump({'entries':a.remote.real_entries},stream)
   print('NATURAL IMPLEMENTATION',i,'return',result,'idle',value['idle_state'],flush=True)
  assert values[0]==values[1]==values[2],'actual modal state/pixels/counts differ'
  (out/'validation.json').write_text(json.dumps({'result':'PASS','mode':mode,'style':hex(style),'actual_modal_three_way':True,'test_idle_callback_uses_real_public_API':True,'no_substitute_native_function_result':True,'no_active_PC_register_or_frame_injection':True,'fresh_disposed_hardware_guests':True,'return':values[0]['return'],'IME_real_HWND_C_receiver':ime,'native_IME_application_body_claimed_restored':False,'restore_input_filtered_early_return_only':ime,'actual_heap_exhausted':exhaust},indent=2)+'\n',encoding='utf8')
 finally:
  errors=[]
  for i,a in enumerate(adapters):
   (out/('last-entry-trace-'+str(i)+'.json')).write_text(json.dumps(a.remote.real_entries,indent=2)+'\n',encoding='utf8')
   for at in tuple(a.remote.owned):
    try:a.remote.unown(at)
    except BaseException as e:errors.append({'observer':i,'error':repr(e)});break
  errors.extend(cleanup_resources(ownership=owner,handles=handles,guests=gs))
  (out/'cleanup.json').write_text(json.dumps({'errors':errors,'Popen_exit_codes':[g.process.poll()for g in gs]},indent=2)+'\n',encoding='utf8')
  finish_cleanup(errors,sys.exc_info()[1])

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',default='natural-first');p.add_argument('--mode',type=int,default=0);p.add_argument('--style',type=lambda s:int(s,0),default=0);p.add_argument('--ime',action='store_true');p.add_argument('--exhaust',action='store_true');a=p.parse_args();natural(A/a.out,a.mode,a.style,a.ime,a.exhaust)
