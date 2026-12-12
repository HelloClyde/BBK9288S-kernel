"""Three separate stopped VMs; real C modules, fixed native ABI oracle."""
from pathlib import Path
import os,sys,json,struct,hashlib,argparse
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S
A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/messagebox-integration-proof');A.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
os.environ.update(BBK9288S_SOURCE=str(config.SOURCE),BBK9288S_QEMU=str(config.QEMU),BBK9288S_TOOLCHAIN=str(config.TOOLCHAIN.parent))
sys.path.insert(0,str(F/'tools'))
from test_system_c import OracleGuest
from test_c_recovery import STOP,STACK
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from oracle_module_ownership import choose_isolated_moved_address,IsolatedModuleGuests
from link_c_module import build as link_C
from guest_cleanup import cleanup_resources,finish_cleanup
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
U=lambda r,a:struct.unpack('<I',r.read(a,4))[0]
BASE=0x2708000;WIN=BASE;RECT=BASE+256;DLG=BASE+512;TEXT=BASE+768;CAP=BASE+1024;TABLE=BASE+1280;FONT=BASE+1536

def exercise(gs,ns,out,spec):
 records=[]
 def check(name,args,fix=(),hooks=None,label='',observe=None):
  results=[]
  for i,g in enumerate(gs):
   r=g.remote;r.write(BASE,bytes(4096));r.write(STACK-2048,bytes(2304))
   r.write(0x2380244,bytes(3));r.write(0x2292f10,W(0,0));r.write(0x22931e8,W(0));r.write(0x22930ec,W(0));r.write(0x238073c,W(0))
   r.write(0x2293128,W(0,0,159,239));r.write(WIN,W(1));r.write(WIN+12,W(10,20,110,220));r.write(WIN+112,W(0x12345678))
   r.write(FONT,b'rbf-Fixed-rrncnn-8-16-ISO8859-1\0');r.write(0x22930e0,W(FONT))
   for a,b in fix:r.write(a,b)
   handlers=hooks(i,g,ns[i]) if hooks else {}
   ret,events=g.run(ns[i][name],[x&0xffffffff for x in args],handlers=handlers)
   results.append({'return':ret,'events':events,'data':observe(r)if observe else None,
    'globals':[r.read(a,n).hex()for a,n in [(0x2380244,3),(0x2292f10,8),(0x2380678,1)]]})
  if not results[0]==results[1]==results[2]:
   (out/'first-difference.json').write_text(json.dumps({'subject':name,'label':label,'args':args,'results':results},indent=2)+'\n',encoding='utf8');raise AssertionError(name+' '+label)
  records.append({'function':name,'label':label,'result':results[0],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
  (out/'partial-cases.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
  print('PASS',len(records),name,label,flush=True)
 # Genuine data/locale loops, no substitute implementation.
 for v in (0,1,0x80000000,0xffffffff):check('native_gui_messagebox_InputFiltered',[],[(0x22931e8,W(v))],label=hex(v))
 for i in [-1,*range(8),0x80000000]:
  check('native_gui_messagebox_GetSmallSystemIcon',[i],[(0x22932c8,W(*range(100,107)))],label=str(i))
 for tag in (0,1,2,0x8001,0x10001):
  for hwnd in (0,WIN):
   fix=[(WIN,W(tag))]
   check('native_gui_GetWindowAdditionalData2',[hwnd],fix,label=f'{hwnd:x}/{tag:x}',observe=lambda r:r.read(WIN,116).hex())
   check('native_gui_SetWindowAdditionalData2',[hwnd,0xffffffff],fix,label=f'{hwnd:x}/{tag:x}',observe=lambda r:r.read(WIN,116).hex())
 for index in [-1,*range(33),0x80000000]:
  check('native_gui_messagebox_GetMainWinMetrics',[index],[(0x2380288,W(*range(32)))],label=str(index))
 for parent in (0,WIN):
  for align in range(8):
   check('native_gui_messagebox_Position',[parent,(0x80000 if parent else 0)|(align<<16),DLG],[(DLG,W(0,0,123,456,40,60))],
    label=f'{parent:x}/{align}',observe=lambda r:r.read(DLG,48).hex())
 for mode in ('null','original','different','missing','null-entry'):
  fix=[(TEXT,b'Hello\0'),(CAP,b'Bonjour\0'),(0x2380504,W(TEXT,0)),(TABLE,W(CAP))]
  selected=0 if mode=='null'else 0x2380504 if mode=='original'else TABLE
  fix.append((0x22930ec,W(selected)))
  if mode=='missing':fix.append((TEXT,b'No match\0'));fix.append((0x2380504,W(CAP,0)))
  if mode=='null-entry':fix.append((TABLE,W(0)))
  check('native_gui_messagebox_Translate',[TEXT],fix,label=mode)
 # Wrapper ABI tests use the actual desktop receiver boundary only.
 def receiver(i,g,n):
  def invoke(r,regs):return 0x8fed1234,{'args':list(regs[6:10])}
  return {n['native_gui_SendMessage']:invoke}
 for hwnd in (0,WIN):check('native_gui_messagebox_CloseIME',[],[(0x238073c,W(hwnd))],receiver,label=f'{hwnd:x}')
 for hook in (0,WIN,0xffffffff):check('native_gui_messagebox_UnregisterHook',[hook],hooks=receiver,label=f'{hook:x}')
 for hwnd in (0,WIN):
  check('native_gui_messagebox_RegisterMouseHook',[hwnd,0x270fe00],hooks=receiver,label=f'{hwnd:x}')
 for capture in (0,WIN):
  for packed in (10|(20<<16),50|(100<<16),110|(220<<16),111|(221<<16),0xffffffff):
   def hook_receiver(i,g,n,capture=capture):
    return {n['native_gui_SendMessage']:lambda r,regs:(capture,{'capture-query':list(regs[6:10])})}
   check('native_gui_messagebox_MouseHook',[WIN,4,0,packed],hooks=hook_receiver,label=f'capture{capture:x}/point{packed:x}')
 # Main template construction: exact exported dialog/control records, real
 # locale/metrics/position, controlled DrawText output and modal boundary.
 def main_hooks(i,g,n):
  def draw(r,regs):
   rect=list(struct.unpack('<4I',r.read(regs[9],16)));r.write(regs[9],W(5,0,100,32))
   return 32,{'kind':'DrawTextEx','args':[regs[6],regs[7],regs[8],rect,U(r,regs[18]+4),U(r,regs[18]+8)]}
  def modal(r,regs):
   row=list(struct.unpack('<12I',r.read(regs[6],48)));ptr=row[10];row[10]='controls'
   proc='MessageBoxProc'if regs[8]==n['native_gui_messagebox_Proc']else hex(regs[8])
   controls=list(struct.unpack('<'+'I'*(10*row[9]),r.read(ptr,40*row[9])))
   return 7,{'kind':'DialogBox','template':row,'controls':controls,'parent':regs[7],'proc':proc,'style':regs[9]}
  return {n['native_gui_DrawTextEx']:draw,n['native_gui_DialogBoxIndirectParam']:modal}
 for style in (0,1,2,3,4,5,6,7,0x18,0x20,0x30,0x40,0x50,0x101,0x202,0x20003,0x80000,0x100000):
  check('native_gui_MessageBox',[WIN,TEXT,CAP,style],[(TEXT,b'Hello\0'),(CAP,b'Title\0'),(0x22932c8,W(*range(100,107)))],main_hooks,label=f'style{style:x}')
 check('native_gui_MessageBox',[0,0,0,0],[(0x2380246,b'\1')],label='busy-reentry')
 # Procedure effects use actual GetDlgItem, AdditionalData2 and EndDialog;
 # explicit receiver/focus/default/paint fixtures isolate the private ABI.
 for message,wp in [(0x123,0),(0xb1,0),(0x66,0),(0x144,0),(0x120,0),(0x120,1),(0x120,7),(0x120,8),
                    (0xa0,0),(0xa0,0x101),(0x11,27),(0x11,ord('Y')),(0x11,ord('n')),
                    (0x11,ord('A')),(0x11,ord('r')),(0x11,ord('I')),(0x11,0x159),(0x64,0),(0x7fe,0),(0x999,0)]:
  for flags in (0,1,2,3):
   for capture in (0,WIN):
    child=BASE+0x600;queue=BASE+0x800;result=BASE+0xa00
    fix=[(WIN,W(0x110001)),(WIN+108,W(DLG)),(WIN+192,W(child)),(WIN+220,W(queue)),
      (child,W(0x120001)),(child+124,W(wp if 1<=wp<=7 else 6)),(child+208,W(0)),
      (DLG+44,W(result)),(result,W(0xdeadbeef)),(queue,bytes(164)),
      (0x2380244,bytes([flags&1,(flags>>1)&1,0])),(0x2292f10,W(0x11223344,0x55667788))]
    def proc_hooks(i,g,n,capture=capture):
     def desktop(r,regs):
      argv=list(regs[6:10]);msg=argv[1]
      if msg in (0x162,0x163):argv[3]=list(struct.unpack('<'+'I'*(3 if msg==0x162 else 2),r.read(argv[3],12 if msg==0x162 else 8)))
      if msg==0x16e:argv[3]='MouseHook'if argv[3]==n['native_gui_messagebox_MouseHook']else hex(argv[3])
      return capture if msg==0xf9 else 0x11223344,{'kind':'desktop','args':argv}
     def simple(kind,value,count):
      return lambda r,regs:(value,{'kind':kind,'args':list(regs[6:6+count])})
     return {n['native_gui_SendMessage']:desktop,n['native_gui_DefaultDialogProc']:simple('default',0x13579,4),
      n['native_gui_GetDlgDefPushButton']:simple('default-button',child,1),n['native_gui_SetFocus']:simple('focus',0,1),
      n['native_gui_UpdateWindow']:simple('update',0,2),n['native_gui_PostMessage']:simple('post',1,4)}
    check('native_gui_messagebox_Proc',[WIN,message,wp,0xaabbccdd],fix,proc_hooks,
      label=f'msg{message:x}-wp{wp:x}-flags{flags}-capture{capture:x}',
      observe=lambda r:r.read(WIN+112,4).hex()+r.read(result,4).hex()+r.read(queue,164).hex())
 observations=[]
 for name,args in [('native_gui_messagebox_Position',[0,0x80000,DLG]),('native_gui_messagebox_MouseHook',[0,4,0,0])]:
  cases=[]
  for poison in (0,0x55,0xaa):
   results=[]
   for i,g in enumerate(gs):
    r=g.remote;r.write(STACK-2048,bytes([poison])*2048);r.write(DLG,W(0,0,123,456,40,60))
    hook={ns[i]['native_gui_SendMessage']:lambda r,v:(0,{'capture-query':list(v[6:10])})}if name.endswith('MouseHook')else {}
    ret,events=g.run(ns[i][name],args,handlers=hook)
    results.append({'return':ret,'events':events,'dialog_record':r.read(DLG,48).hex()})
   assert results[1]==results[2]
   cases.append({'prior_stack_byte':poison,'results':results})
  assert len({json.dumps(c['results'][0],sort_keys=True)for c in cases})>1,'factory unwritten local not observed'
  assert len({json.dumps(c['results'][1],sort_keys=True)for c in cases})==1,'C rectangle must be defined'
  observations.append({'function':name,'classification':'observable correction for factory failed GetWindowRect leaving prior automatic rectangle bytes','ordinary_equivalence_case':False,'prior_stack_initialized_before_normal_call_only':True,'no_active_frame_or_PC_register_injection':True,'cases':cases})
 (out/'uninitialized-rectangle-observations.json').write_text(json.dumps(observations,indent=2)+'\n',encoding='utf8')
 return records

def main(*,guest_options=None,guest_options_for_guest=None):
 p=argparse.ArgumentParser();p.add_argument('--build',default='MessageBox13-v3');p.add_argument('--out',default='oracle-first');p.add_argument('--reuse-moved');a=p.parse_args()
 build=F/'build'/a.build;out=A/a.out;out.mkdir(exist_ok=False)
 spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'));kernel=build/'kernel-system-C.bin'
 primary=json.loads((build/'C/C-probe.json').read_text(encoding='utf8'))
 if a.reuse_moved:
  import shutil
  shutil.copytree(A/a.reuse_moved/'moved',out/'moved');moved=json.loads((out/'moved/C-probe.json').read_text(encoding='utf8'))
  assert moved['source_sha256']==primary['source_sha256'] if 'source_sha256'in moved else True
 else:moved=link_C(out/'moved',address=choose_isolated_moved_address(primary),profile=F/'profiles/system-c-recovery-9288s.json',image_link=True)
 ns=[original_provider_symbols(spec),selected_C_provider_symbols(spec,{**primary['symbols'],**primary.get('CPU_labels',{}),**primary.get('C_support',{})}),selected_C_provider_symbols(spec,{**moved['symbols'],**moved.get('CPU_labels',{}),**moved.get('C_support',{})})]
 ns=[expand_provider_aliases(spec,n)for n in ns];gs=[];owner=None
 try:
  for image,name in ((config.SOURCE,'original'),(kernel,'linked'),(config.SOURCE,'moved')):
   options=dict(guest_options or{})
   if guest_options_for_guest is not None:options.update(guest_options_for_guest(out,name))
   gs.append(OracleGuest(image,out,name,**options))
  owner=IsolatedModuleGuests(gs,[config.SOURCE,kernel,config.SOURCE],[None,primary,moved],ns,spec,hashlib.sha256((F/'profiles/system-c-recovery-9288s.json').read_bytes()).hexdigest(),[None,build/'C/C-probe.bin',out/'moved/C-probe.bin'],config.QEMU)
  (out/'module-ownership-before.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n',encoding='utf8')
  for i,g in enumerate(gs):
   g.void_entries={ns[i][f['name']]for f in spec['functions']if f['return']=='void'}
   if i:
    for f in spec['functions']:assert g.remote.command(f'Z0,{int(f["start"],0):x},2')=='OK'
  records=exercise(gs,ns,out,spec)
  (out/'module-ownership-after.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n',encoding='utf8')
  (out/'validation.json').write_text(json.dumps({'result':'PASS','actual_three_way_records':len(records),'whole_MessageBox_normal_closure_proven':False,'scope':'strict helpers and exact template export with explicit external receiver/modal fixtures'},indent=2)+'\n',encoding='utf8')
 finally:finish_cleanup(cleanup_resources(ownership=owner,guests=gs),sys.exc_info()[1])
if __name__=='__main__':main()
