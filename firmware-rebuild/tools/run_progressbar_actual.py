"""Private three-VM real initialized GUI ProgressBar validation. No result handlers."""
from pathlib import Path
from types import SimpleNamespace
from contextlib import ExitStack
import argparse,collections,gzip,hashlib,json,struct,sys
from test_system_c import OracleGuest
from test_c_recovery import config,STOP,STACK
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from runtime_family_guest_scope import DedicatedFamilyGuests
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,snapshot,HEAP,HEAP_BYTES,INPUT,OUTPUT,U,W
from gui_lifecycle_natural import active_gui
from gui_bitmap_trace import BitmapGuest
from test_gui_fillbox import frame_contracts
from link_c_module import build as link_C,validate_provider_imports
F=Path(__file__).resolve().parents[1]
NEW=('native_gui_progressbar_proc','native_gui_progressbar_Paint','native_gui_progressbar_ClampNotify','native_runtime_QuotRemPair')


def progress_contract(spec):
 expected=(('native_gui_progressbar_proc','0x2015e62','0x2016068','gui_progressbar.c','int'),('native_gui_progressbar_Paint','0x2015b7a','0x2015df0','gui_progressbar.c','void'),('native_gui_progressbar_ClampNotify','0x2015df0','0x2015e62','gui_progressbar.c','void'),('native_runtime_QuotRemPair','0x2097836','0x20978ae','runtime_quotrem_pair.c','unsigned long long'))
 table={f['name']:f for f in spec['functions']}
 for name,start,end,source,result in expected:
  f=table.get(name)
  if f is None or (f['start'],f['end'],f['source'],f['return'])!=(start,end,source,result):raise ValueError('complete exact progress closure/ABI required: '+name)
 if 'native_gui_lifecycle_ProgressBarProc' in spec['bindings'] or NEW[0] in spec['bindings']:raise ValueError('class producer must select the actual C WindowProc')
 validate_provider_imports(spec)
 if "native_gui_lifecycle_ProgressBarProc" in spec["imports"]:raise ValueError("numeric import bypasses recovered control")
 return expected

def stop_observer(a):
 for at in tuple(a.remote.owned):a.remote.unown(at)
 for at in tuple(a.remote.external-{STOP}):a.remote.remote.command(f'z0,{at:x},2')

def exercise(guests,lookup,out,spec):
 progress_contract(spec)
 records=[];raw=[];counts=collections.Counter();observers=[]
 for i,g in enumerate(guests):g.fillbox_inputs={'profile':spec,'module':g.gui_lifecycle_inputs['module']}
 frames=frame_contracts(guests,lookup)
 try:
  with owned_scope(guests,lookup,out)as(owners,spec,contexts),ExitStack()as cleanup:
   for i,g in enumerate(owners):
    a=BitmapGuest(g,lookup[i],frames[i],{STOP});a.lifecycle_known_classes={};a.initialized_data_module=contexts[i]['module'];observers.append(a);cleanup.callback(stop_observer,a)
    for name in NEW+('native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyControl','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_runtime_malloc','native_runtime_free','native_gui_SendNotifyMessage','native_gui_Draw3DDownFrame','native_gui_gal_BitsPerPixel'):
     a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
    if i:a.remote.guards({lookup[0][f['name']]for f in spec['functions']})
   def compare(subject,label,action):
    values=[]
    for i,a in enumerate(observers):
     n=lookup[i];initialize(a,n,spec,i);a.lifecycle_known_classes={};result,windows=action(a,n,i)
     memory=snapshot(a,n,spec)
     # The precise actual Create* producer stores the SDK int4 callback at+116.
     # Only tracked actual allocated window records qualify; never scan values.
     heap=bytearray.fromhex(memory['private_heap']);ids=[]
     for address,provider in windows:
      at=address+116;actual=U(a.remote,at)
      if actual==n[provider]:
       original=lookup[0][provider];struct.pack_into('<I',heap,at-HEAP,original)
       ids.append({'field':hex(at),'actual':hex(actual),'original':hex(original),'provider':provider})
     memory['private_heap']=heap.hex()
     memory['GUI_globals']=a.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
     raw.append({'label':label,'implementation':i,'window_callback_identities':ids,'result':result,'snapshot':memory})
     values.append({'result':result,'memory':memory})
    if values[1:]!=[values[0],values[0]]:
     (out/'first-difference.json').write_text(json.dumps({'subject':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(label+' differs')
    counts[subject]+=1;records.append({'function':subject,'label':label,'value':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf8')as stream:json.dump(records,stream)
    print('PROGRESS_ACTUAL_PASS',len(records),label,flush=True)
   # Valid signed compiler division inputs. Both result registers are observed.
   for numerator,denominator in ((0,1),(1,5),(101,5),(-101,5),(101,-5),(-101,-5),(0x7fffffff,5),(-0x80000000,5)):
    def pair(a,n,i,numerator=numerator,denominator=denominator):
     value,events=a.run(n[NEW[3]],[numerator&0xffffffff,denominator&0xffffffff]);assert not events
     registers=a.last_regs;return {'R4_remainder':registers[4],'R5_quotient':registers[5],'errno':U(a.remote,0x2268278)},[]
    compare(NEW[3],f'normal-signed-quotrem-{numerator}-{denominator}',pair)
   for style,width,height,minimum,maximum,position in ((1,140,24,0,100,0),(1,140,24,0,100,35),(1,140,24,0,100,100),(1,140,24,0,5,3),(1,140,24,0,1000,630),(3,24,160,0,100,55),(3,24,160,0,1000,700),(1,95,23,0,50,25),(0,140,24,40,40,40),(1,140,24,20,70,40),(2,24,160,0,5,3),(3,24,160,0,1000,0)):
    def control(a,n,i,style=style,width=width,height=height,minimum=minimum,maximum=maximum,position=position):
     vertical=style&2;trace_start=len(a.remote.real_entries)
     active_gui(a,n,i,spec,out,f'progress-{vertical}-{width}-{maximum}-{position}')
     a.remote.write(INPUT,b'Progress parent\0');a.remote.write(INPUT+64,b'progressbar\0');a.remote.write(INPUT+96,b'\0')
     descriptor=INPUT+256
     a.remote.write(descriptor,W(0x08000000,0,INPUT,0,0,0,n['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
     parent,events=a.run(n['native_gui_CreateMainWindow'],[descriptor]);assert not events and parent not in(0,0xffffffff)
     window,events=a.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+96,0x08000000|style,0,17,4,8,width,height,parent,0]);assert not events and window not in(0,0xffffffff)
     assert U(a.remote,window+116)==n[NEW[0]]
     data=U(a.remote,window+112);assert a.remote.read(data,16)==W(0,100,0,10);notification_start=len(a.remote.real_entries)
     state=[]
     def send(message,wp=0,lp=0):
      value,events=a.run(n['native_gui_SendMessage'],[window,message,wp&0xffffffff,lp&0xffffffff]);assert not events
      state.append({'message':hex(message),'return':value,'data':a.remote.read(data,16).hex()});return value
     assert send(0x122)==0x1000
     for message in(0x132,0x133,0x134):assert send(message)==0xffffffff
     send(0xf0a0,maximum,minimum);send(0xf0a1,7);send(0xf0a2,position)
     before=a.remote.read(data,16);send(0xf0a2,position);send(0xf0a3,0);send(0xf0a1,0);send(0xf0a4);assert a.remote.read(data,12)==before[:12];send(0xf0a1,7)
     # Genuine keyboard/touch messages delegate to DefaultControlProc.
     before=a.remote.read(data,16)
     send(0x10,0x50);send(0x12,0x50);send(0x01,0,10|(10<<16));send(0x03,0,10|(10<<16));assert a.remote.read(data,16)==before
     a.remote.write(0x3c0000,b'\x55'*9600);a.remote.write(0x3c2580,b'\x55'*9600)
     send(0xb1);front=a.remote.read(0x3c2580,9600);shadow=a.remote.read(0x3c0000,9600);assert front!=b'\x55'*9600
     send(0xf0a3,13);send(0xf0a4);send(0xf0a2,maximum+20);send(0xf0a2,0)
     notification_end=len(a.remote.real_entries)
     assert a.run(n['native_gui_DestroyControl'],[window])[0]==1
     assert a.run(n['native_gui_DestroyMainWindow'],[parent])[0]==1
     a.run(n['native_gui_MainWindowCleanup'],[parent]);a.run(n['native_gui_TerminateGUI'],[])
     entries=a.remote.real_entries[trace_start:];freed=[r['register_args'][0]for r in entries if r['function']=='native_runtime_free'];assert all(address in freed for address in(data,window,parent))
     notifications=[r['register_args']for r in a.remote.real_entries[notification_start:notification_end]if r['function']=='native_gui_SendNotifyMessage'];progress_notifications=[r for r in notifications if r[0]==parent and r[1]==0x120 and r[3]==window]
     (out/f'control-notifications-{style}-{minimum}-{maximum}-{position}-{i}.json').write_text(json.dumps(notifications))
     if style&1:assert any(r[2]==(17|0x10000)for r in progress_notifications)
     else:assert not progress_notifications
     if minimum and style&1:assert any(r[2]==(17|0x20000)for r in progress_notifications)
     return {'parent':parent,'window':window,'private_data':data,'messages':state,'actual_notifications':notifications,'private_data_and_child_and_parent_freed':True,'front_pixels':front.hex(),'shadow_pixels':shadow.hex(),'actual_control_destroyed_then_parent_cleanup_and_TerminateGUI':True},[(parent,'native_gui_DefaultMainWinProc'),(window,NEW[0])]
    compare(NEW[0],f'actual-create-paint-input-destroy-style{style}-{width}x{height}-range{minimum}-{maximum}-pos{position}',control)
   with gzip.open(out/'actual-raw-records.json.gz','wt')as stream:json.dump(raw,stream)
   (out/'actual-provider-entries.json').write_text(json.dumps([a.remote.real_entries for a in observers]))
   (out/'actual-copy-frame-DMA-lifetime.json').write_text(json.dumps([{'frame':frames[i],'retired':a.remote.retired,'DMA':a.remote.dmas,'pointer_identity_normalizations':a.remote.raw_normalizations}for i,a in enumerate(observers)]))
   report={'result':'PASS','case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'new_C_functions':NEW,'all_new_provider_entry_counts':[dict(collections.Counter(r['function']for r in a.remote.real_entries if r['function']in NEW))for a in observers],'setup_data_copy_boundary':'frozen C1205 helper uses actual original4772 and explicit per-VM moved typed input fields; no claim of later InitializedData1 coverage','normal_GUI_Font_GC_heap_and_window_construction':True,'result_handlers':False,'NAND_opened':False,'physical_device':False}
   (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report
 finally:
  for g in guests:del g.fillbox_inputs

def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel',type=Path,default=F/'build/progress-1209-linked/kernel-system-C.bin');p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 profile=F/'profiles/system-c-recovery-9288s.json';spec=json.loads(profile.read_text(encoding='utf8'));primary=json.loads((a.kernel.parent/'C/C-probe.json').read_text())
 moved_path=out/'moved/C-probe.json'
 if moved_path.exists():moved=json.loads(moved_path.read_text());assert moved['profile_sha256']==hashlib.sha256(profile.read_bytes()).hexdigest()
 else:moved=link_C(out/'moved',0x2397000,profile,image_link=True)
 lookup=[expand_provider_aliases(spec,original_provider_symbols(spec))]+[expand_provider_aliases(spec,selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})}))for m in(primary,moved)]
 module=SimpleNamespace(REQUIRED_FRESH_HARDWARE_GUESTS=True,DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True,GUEST_INPUT_CONTEXT='gui_lifecycle_inputs')
 dedicated=DedicatedFamilyGuests(OracleGuest,config.SOURCE,a.kernel,{},spec,lookup,moved,out/'moved/C-probe.bin',out,primary=primary,primary_binary=a.kernel.parent/'C/C-probe.bin')
 with dedicated('GUI_lifecycle58',module)as guests:exercise(guests,lookup,out,spec)
if __name__=='__main__':main()
