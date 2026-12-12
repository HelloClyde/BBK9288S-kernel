"""Initialized menu bar / safe popup navigation + layout; no popup paint yet."""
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
P=0x2740000;TRACK=P;RECT=P+256
BUILD=os.environ.get('BBK_MENU_POPUP_BUILD','MenuPopup1338-v3')
SUBJECTS=[f['name']for f in json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())['functions']if f['source']in('gui_menu_bar.c', 'gui_menu_popup_helpers.c', 'gui_menu_popup_layout.c', 'gui_menu_popup_input.c', 'gui_menu_popup_paint.c', 'gui_menu_coordinates.c')and f['source']not in('gui_menu_popup_input.c','gui_menu_popup_paint.c')and f['name']!='native_gui_menu_OpenChild']
def exercise(gs,ns,out,spec):
 cache=F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True)
 if not cache.exists():shutil.copyfile(F/'build'/BUILD/'native/opcode-map.json.gz',cache)
 expected=F/'build'/BUILD/'native/opcode-map.json.gz'
 assert gzip.decompress(cache.read_bytes())==gzip.decompress(expected.read_bytes()),'opcode payload differs'
 primary=json.loads((F/'build'/BUILD/'C/C-probe.json').read_text());moved=json.loads((out/'moved/C-probe.json').read_text());values=[];counts=[]
 for i,g in enumerate(gs):
  g.initialized_data_module=(None,primary,moved)[i];initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,'barlayout')
  remote=g.remote;watch=NaturalRemote(remote);watch.failure=out/('old-entry-failure-'+str(i)+'.json');g.remote=watch
  for name in SUBJECTS:watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
  if i:watch.negative={int(f['start'],0)for f in spec['functions']}
  r=watch;n=ns[i];rows=[]
  def menu(m):
   p=U(r,m+16 if struct.unpack('<H',r.read(m+2,2))[0]==33 else m+36);items=[]
   while p:items.append({'address':p,'raw44':r.read(p,44).hex()});p=U(r,p+40)
   return items
  def shot():return{'bar':menu(handles[1]),'a':menu(handles[2]),'b':menu(handles[3]),'sub':menu(handles[4]),'track52':r.read(TRACK,52).hex(),'front':r.read(0x3c2580,9600).hex(),'shadow':r.read(0x3c0000,9600).hex(),'heap':r.read(0x231a790,20).hex(),'callback44':r.read(STATE,44).hex()}
  def run(name,args,label,extra=None):
   ret,events=g.run(n[name],[v&0xffffffff for v in args]);assert not events
   rows.append({'function':name,'label':label,'return':ret,'state':shot(),'extra':extra()if extra else None});return ret
  try:
   raw,syms=probe(out/('application-'+str(i)),n);r.write(CODE,raw);r.write(STATE,bytes(64));r.write(P,bytes(2048))
   hwnd,events=g.run(syms['menu_test_setup'],[]);assert hwnd and not events
   handles=list(struct.unpack('<5I',r.read(STATE,20)));assert handles[0]==hwnd
   for w in(0,hwnd):
    for alias,x,y in((False,7,9),(True,7,9),(False,0x7fffffff,0x80000000)):
     r.write(RECT,W(x,y));run('native_gui_WindowToScreen',[w,RECT,RECT if alias else RECT+4],'window origin '+str((w,alias,x,y)),lambda:r.read(RECT,8).hex())
   for index in(-1,0,1,2):
    run('native_gui_menu_NextBarIndex',[handles[1],index],'bar successor '+str(index))
    run('native_gui_menu_PrevBarIndex',[handles[1],index],'bar predecessor '+str(index))
    r.write(RECT,bytes(16));run('native_gui_GetMenuBarItemRect',[hwnd,index,RECT],'real main-window item rect '+str(index),lambda:r.read(RECT,16).hex())
   run('native_gui_menu_BarRect',[hwnd,RECT],'real window bar bounds',lambda:r.read(RECT,16).hex())
   for flags in(0,1,2):run('native_gui_HiliteMenuBarItem',[hwnd,0,flags],'real GDI mode '+str(flags))
   run('native_gui_DrawMenuBar',[hwnd],'actual bar consumer paint')
   for x,y in((0,0),(5,22),(40,22),(90,22),(159,239)):run('native_gui_menu_BarHit',[hwnd,x,y],'screen hit '+str((x,y)))
   for x,y in((0,0),(140,225),(10,180)):
    r.write(TRACK,W(x,y,0,0,handles[2],0,-1,0,hwnd,0,0,0,0));run('native_gui_menu_LayoutPopup',[TRACK],'actual allocated menu '+str((x,y)))
   r.write(TRACK,W(0,0,0,0,handles[2],0,-1,0,hwnd,0,0,0,0));run('native_gui_menu_LayoutPopup',[TRACK],'origin navigation')
   items=menu(handles[2]);nodes=[p['address']for p in items]
   for target in [handles[2],*nodes,0]:run('native_gui_menu_ItemY',[TRACK,target],'node y '+hex(target))
   for target in [0,*nodes]:
    run('native_gui_menu_NextPopup',[TRACK,target],'node successor '+hex(target))
    run('native_gui_menu_PrevPopup',[TRACK,target],'node predecessor '+hex(target))
    run('native_gui_menu_PreviousNode',[nodes[0],target],'private predecessor '+hex(target))
   for y in range(0,140,10):
    run('native_gui_menu_HitTrack',[TRACK,5,y],'track row '+str(y));run('native_gui_menu_HitItem',[TRACK,5,y],'item row '+str(y))
   for flags in(0,0x200,0x10000):
    for state in(0,8,0x88,0xb,0x8b):
     r.write(P+512,W(0xff,flags,state,101,0,0x2707000,0x2707100,0,P+1024,0));r.write(P+1024,b'Check\0')
     g.run(n['native_gui_SetMenuItemInfo'],[handles[2],0,1,P+512])
     run('native_gui_menu_CheckBitmap',[nodes[0]],'glyph '+hex(flags)+'/'+hex(state));run('native_gui_menu_ArrowBitmap',[nodes[0]],'arrow '+hex(flags)+'/'+hex(state))
   run('native_gui_menu_ClearHilite',[handles[2]],'header skips actual child list')
   run('native_gui_menu_ClearHilite',[nodes[0]],'direct actual child list')
   g.run(syms['menu_test_cleanup'],[]);g.run(n['native_gui_TerminateGUI'],[])
   result={'cases':rows,'shutdown_heap20':r.read(0x231a790,20).hex()};values.append(result);counts.append(dict(collections.Counter(e['function']for e in watch.real_entries)))
   (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(result,indent=2)+'\n');print('LAYOUT IMPLEMENTATION',i,len(rows),flush=True)
   with gzip.open(out/('trace-'+str(i)+'.json.gz'),'wt')as stream:json.dump(watch.real_entries,stream)
  finally:
   for at in tuple(watch.owned):watch.unown(at)
   g.remote=remote
 assert values[0]==values[1]==values[2],'real bar/navigation/layout state differs'
 assert counts[0]==counts[1]==counts[2]
 assert all(counts[0].get(name,0)for name in SUBJECTS),counts
 report={'result':'PASS_ACTUAL_GUI_BAR8_POPUP_LAYOUT_AND_NAVIGATION9','three_way_cases':len(values[0]['cases']),'actual_entries':counts[0],'original_paint_popup_used':False,'full_popup_acceptance':False,'physical_device_tested':False,'active_PC_or_return_backfill':False}
 (out/'bar-layout-validation.json').write_text(json.dumps(report,indent=2)+'\n');return values[0]['cases']
D.A=A;D.exercise=exercise
if __name__=='__main__':D.main()
