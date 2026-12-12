"""Real SDK application, desktop routing, nested popup keyboard/touch lifetime."""
from pathlib import Path
import os,json,sys,shutil,struct,collections,gzip
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/menu-popup-proof');A.mkdir(parents=True,exist_ok=True)
os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S)
import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from test_messagebox_natural import NaturalRemote
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
from menu_popup_probe import probe,CODE,STATE
from timeout_observer import install
BUILD=os.environ.get('BBK_MENU_POPUP_BUILD','MenuPopup1338-v3');P=0x2740000
SUBJECTS=[f['name']for f in json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())['functions']if f['source']in('gui_menu_bar.c', 'gui_menu_popup_helpers.c', 'gui_menu_popup_layout.c', 'gui_menu_popup_input.c', 'gui_menu_popup_paint.c', 'gui_menu_coordinates.c')]
def exercise(gs,ns,out,spec):
 cache=F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True)
 if not cache.exists():shutil.copyfile(F/'build'/BUILD/'native/opcode-map.json.gz',cache)
 expected=F/'build'/BUILD/'native/opcode-map.json.gz'
 assert gzip.decompress(cache.read_bytes())==gzip.decompress(expected.read_bytes()),'opcode payload differs'
 if cache.read_bytes()!=expected.read_bytes():
  import hashlib
  (out/'opcode-envelope-only.json').write_text(json.dumps({'cache_sha256':hashlib.sha256(cache.read_bytes()).hexdigest(),'build_sha256':hashlib.sha256(expected.read_bytes()).hexdigest(),'decompressed_payload_byte_equal':True,'payload_sha256':hashlib.sha256(gzip.decompress(cache.read_bytes())).hexdigest()},indent=2)+'\n')
 primary=json.loads((F/'build'/BUILD/'C/C-probe.json').read_text());moved=json.loads((out/'moved/C-probe.json').read_text());values=[];counts=[]
 for i,g in enumerate(gs):
  g.initialized_data_module=(None,primary,moved)[i];initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,'popup')
  remote=g.remote;observer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:{'implementation':i,'last_completed_label':rows[-1]['label']if rows else 'application setup / initial drain'})
  watch=NaturalRemote(remote);watch.failure=out/('old-entry-failure-'+str(i)+'.json');g.remote=watch;n=ns[i];rows=[];r=watch
  observed=SUBJECTS+['native_gui_backend_TrackMenuBar','native_gui_backend_TrackPopupMenu','native_gui_desk_PushMenu','native_gui_desk_PopMenu','native_gui_desk_CloseMenu','native_gui_SendMessage','native_gui_SendNotifyMessage','native_gui_GetMessage','native_gui_DispatchMessage']
  for name in observed:watch.positive[n[name]]=name;watch.add(n[name])
  for name,word in spec['imports'].items():
   at=int(word,0)
   if 0x2000e54<=at<0x2099016 and at not in watch.positive:watch.positive[at]='native-import:'+name;watch.add(at)
  if i:watch.negative={int(f['start'],0)for f in spec['functions']}
  def menu(m,seen=None):
   if not m:return None
   seen=set()if seen is None else seen;assert m not in seen;seen.add(m);kind=struct.unpack('<H',r.read(m+2,2))[0];size=20 if kind==33 else 44;items=[]
   p=U(r,m+(16 if kind==33 else 36))
   while p:items.append(menu(p,seen));p=U(r,p+40)
   return{'address':m,'raw':r.read(m,size).hex(),'items':items}
  def stack():
   p=U(r,0x22931ec);result=[];seen=set()
   while p:
    assert p not in seen;seen.add(p);result.append({'address':p,'record52':r.read(p,52).hex()});p=U(r,p+48)
   return result
  def shot():return{'tree':menu(handles[1]),'stack':stack(),'callback48':r.read(STATE,48).hex(),'heap20':r.read(0x231a790,20).hex(),'menu_pool48':r.read(0x2292f18,48).hex(),'instant_paint':U(r,0x22932ec),'screen_dc_state':{str(off):U(r,0x2292a08+off)for off in(20,24,32,48,80,84)},'front':r.read(0x3c2580,9600).hex(),'shadow':r.read(0x3c0000,9600).hex()}
  def pump():
   for number in range(100):
    queue=U(r,handles[0]+220)
    (out/('pending-before-'+str(i)+'.json')).write_text(json.dumps({'drain_index':number,'last_completed_label':rows[-1]['label']if rows else 'setup','queue':hex(queue),'queue164':r.read(queue,164).hex(),'paint_globals':r.read(0x22932f0,128).hex(),'window224':r.read(handles[0],224).hex()},indent=2)+'\n')
    value,events=g.run(n['native_gui_GetMessage'],[P,handles[0]]);assert value and not events
    sentinel=U(r,P)==handles[0]and U(r,P+4)==0x7fd
    g.run(n['native_gui_TranslateMessage'],[P]);g.run(n['native_gui_DispatchMessage'],[P])
    if sentinel:return number+1
   raise AssertionError('application messages did not drain')
  def run(name,args,label,drain=True):
   ret,events=g.run(n.get(name,syms.get(name)),[v&0xffffffff for v in args]);assert not events
   pumped=pump()if drain else 0;row={'function':name,'label':label,'return':ret,'pumped':pumped,'state':shot()};rows.append(row)
   (out/('partial-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n');print('MENU FULL',i,len(rows),label,flush=True);return ret
  def key(scan,label):return run('native_gui_SendMessage',[0,0x10,scan,0],label)
  def point(id,leaf=False):
   track=U(r,0x22931ec);assert track
   if leaf:
    while U(r,track+48):track=U(r,track+48)
   m=U(r,track+16);y=U(r,track+4)+U(r,0x2380288+15*4);x=U(r,track)+3
   if struct.unpack('<H',r.read(m+2,2))[0]==34:y+=U(r,m+32);m=U(r,m+36)
   while m:
    height=U(r,m+32)
    if U(r,m+12)==id:return x,y+height//2
    y+=height;m=U(r,m+40)
   raise AssertionError(('id not in real active menu',id,stack()))
  def touch(message,id,label,leaf=False):
   x,y=point(id,leaf);return run('native_gui_SendMessage',[0,message,0,(x&0xffff)|((y&0xffff)<<16)],label)
  try:
   raw,syms=probe(out/('application-'+str(i)),n);r.write(CODE,raw);r.write(STATE,bytes(64));r.write(P,bytes(256));hwnd,events=g.run(syms['menu_test_setup'],[]);assert hwnd and not events
   handles=list(struct.unpack('<5I',r.read(STATE,20)));assert U(r,STATE+52)==n['native_gui_lifecycle_AcquireEvents'];pump()
   run('native_gui_DrawMenuBar',[hwnd],'real attached menu repaint')
   run('native_gui_menu_BarHit',[hwnd,5,22],'real menu-bar coordinate helper')
   run('native_gui_menu_ClearHilite',[handles[2]],'actual popup child-list hilite clearing')
   run('menu_test_open',[0,0,0,0],'File bar tracking')
   key(0x6c,'down Open');key(0x67,'up wraps to Exit');key(0x6c,'down wraps to Open');key(0x6c,'down Disabled');key(0x1c,'disabled Enter ignored');assert U(r,0x22931ec)
   key(0x6c,'down skips separator to More');key(0x6a,'right opens real child');assert len(stack())==2
   key(0x6c,'child down Deep');key(0x69,'left pops child');assert len(stack())==1
   key(0x6a,'right reopens child');key(1,'Esc closes complete child stack');assert not stack()
   run('menu_test_open',[2,0x2000,140,225],'popup clamp and system-command mode')
   touch(4,101,'touch hover Open');touch(1,101,'touch down Open');touch(2,101,'touch up invokes system command');assert not stack()
   run('menu_test_open',[0,0,0,0],'bar switch start')
   key(0xf,'Tab switches to Tools');key(0x6a,'right wraps to File');key(0x69,'left switches to Tools');key(1,'Esc closes switched bar')
   run('menu_test_open',[0,0,0,0],'pointer bar switch start')
   first=U(r,handles[1]+16);bx=U(r,hwnd+4)+U(r,0x2380288+9*4)+U(r,first+32)+U(r,0x2380288+12*4)+1;by=U(r,hwnd+24)-U(r,0x2380288+8*4)-U(r,0x2380288+10*4)+1
   run('native_gui_SendMessage',[0,4,0,(bx&0xffff)|((by&0xffff)<<16)],'pointer leaves popup and switches top-level bar')
   key(1,'Esc closes pointer-switched bar')
   run('menu_test_open',[0,0,0,0],'nested touch start')
   touch(4,103,'hover More opens child');assert len(stack())==2
   touch(4,201,'hover Deep',True);touch(1,201,'down Deep',True);touch(2,201,'up Deep invokes command',True);assert not stack()
   run('menu_test_open',[0,0,0,0],'four-level descendant prune start')
   touch(4,103,'level2 More');touch(4,202,'level3 Further',True);touch(4,203,'level4 Again',True);assert len(stack())==4
   touch(4,204,'level4 Leaf',True);touch(4,101,'root hover prunes three actual descendants');assert len(stack())==1
   key(1,'Esc after four-level prune')
   run('menu_test_open',[0,0,0,0],'alternate button path start')
   touch(5,104,'alternate-button down Exit');touch(6,104,'alternate-button up Exit');assert not stack()
   run('menu_test_open',[2,0,0,0],'ancestor prune start')
   touch(4,103,'hover opens child for prune');touch(4,101,'hover parent closes descendant');assert len(stack())==1
   touch(4,102,'disabled hover');touch(2,102,'disabled release ignored');assert stack()
   touch(4,0,'separator hover');touch(2,0,'separator release ignored');assert stack()
   run('native_gui_SendMessage',[0,4,0,150|(235<<16)],'outside move clears pixels but retains selection')
   run('native_gui_SendMessage',[0,1,0,150|(235<<16)],'outside down closes popup and resumes desktop');assert not stack()
   run('menu_test_open',[2,0,0,0],'private keyup contract start')
   run('native_gui_menu_Key',[U(r,0x22931ec),0x12,0x44,0],'private valid-state Alt release');assert not stack()
   g.run(syms['menu_test_cleanup'],[]);g.run(n['native_gui_TerminateGUI'],[])
   result={'cases':rows,'shutdown_heap20':r.read(0x231a790,20).hex()};values.append(result);counter=dict(collections.Counter(e['function']for e in watch.real_entries));counts.append({k:counter.get(k,0)for k in SUBJECTS})
   (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(result,indent=2)+'\n')
   with gzip.open(out/('trace-'+str(i)+'.json.gz'),'wt')as stream:json.dump(watch.real_entries,stream)
   (out/('entry-counts-'+str(i)+'.json')).write_text(json.dumps(counter,indent=2)+'\n')
   assert not {k:v for k,v in counter.items()if k.startswith('native-import:')},counter
  finally:
   (out/('last-entry-trace-'+str(i)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
   for at in tuple(watch.owned):
    try:watch.unown(at)
    except BaseException:break
   observer.close()
   g.remote=remote
 if values[0]!=values[1]or values[0]!=values[2]:
  for at,rows in enumerate(zip(*(v['cases']for v in values))):
   if rows[0]!=rows[1]or rows[0]!=rows[2]:(out/'first-difference.json').write_text(json.dumps({'step':at,'values':rows},indent=2)+'\n');break
  raise AssertionError('popup actual GUI/menu/pixels/callback results differ')
 assert counts[0]==counts[1]==counts[2],counts
 assert all(counts[0].get(name,0)for name in SUBJECTS),counts
 report={'result':'PASS_FULL_MENU_POPUP27_ACTUAL_GUI_CONSUMERS','three_way_cases':len(values[0]['cases']),'per_new_function_actual_entries':counts[0],'all27_new_entries_executed':True,'original_recovered_bodies_reached':False,'native_imports_on_actual_tested_chain':False,'actual_SDK_application_callback':True,'actual_GUI_GAL_font_heap_desktop_and_window_ownership':True,'keyboard_touch_nested_open_close_command_and_background_restore':True,'functions_result_stubbed':False,'active_PC_return_output_or_frame_backfilled':False,'unsafe_factory_destroy_flag_0x1000_not_executed':True,'whole_system_complete':False,'physical_device_tested':False}
 (out/'popup-full-validation.json').write_text(json.dumps(report,indent=2)+'\n');return values[0]['cases']
D.A=A;D.exercise=exercise
if __name__=='__main__':D.main()
