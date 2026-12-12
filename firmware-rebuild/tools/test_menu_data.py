"""Actual menu allocation/list/query APIs; popup interaction remains separate."""
from pathlib import Path
import os,sys,json,struct,collections,gzip,shutil
S=Path(__file__).resolve().parents[2];F=S/'firmware-rebuild';R=S;A=F/'build/menu-data-proof';A.mkdir(parents=True,exist_ok=True)
os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S)
import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from test_messagebox_natural import NaturalRemote
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
P=0x2740000;INFO=P;TEXT=P+256;OUTTEXT=P+512;WINDOW=P+1024
SUBJECTS=[f['name']for f in json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))['functions']if f['source']in('gui_menu_create.c','gui_menu_query.c','gui_menu_system.c')]
BUILD=os.environ.get('BBK_MENU_DATA_BUILD','MenuData1311-v2')

def exercise(gs,ns,out,spec):
    cache=F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True)
    if not cache.exists():shutil.copyfile(F/'build'/BUILD/'native/opcode-map.json.gz',cache)
    assert cache.read_bytes()==(F/'build'/BUILD/'native/opcode-map.json.gz').read_bytes()
    primary=json.loads((F/'build'/BUILD/'C/C-probe.json').read_text(encoding='utf8'));moved=json.loads((out/'moved/C-probe.json').read_text(encoding='utf8'))
    for i,g in enumerate(gs):
        g.initialized_data_module=(None,primary,moved)[i];initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,'menudata')
    values=[];counts=[]
    for i,(g,n)in enumerate(zip(gs,ns)):
        remote=g.remote;watch=NaturalRemote(remote);watch.failure=out/('old-entry-failure-'+str(i)+'.json');g.remote=watch
        for name in SUBJECTS:watch.positive[n[name]]=name;watch.add(n[name])
        if i:watch.negative={int(f['start'],0)for f in spec['functions']}
        r=watch;rows=[];live=set()
        def node(m,seen=None):
            if not m:return None
            seen=set()if seen is None else seen
            assert m not in seen;seen.add(m)
            kind=struct.unpack('<HH',r.read(m,4));size=20 if kind[1]==33 else 44;raw=r.read(m,size)
            children=U(r,m+(16 if kind[1]==33 else 36));outrows=[]
            while children:
                outrows.append(node(children,seen));children=U(r,children+40)
            return{'handle':m,'raw':raw.hex(),'children':outrows}
        def snapshot():return{'roots':[node(m)for m in sorted(live)],'heap20':r.read(0x231a790,20).hex(),'pools48':r.read(0x2292f18,48).hex()}
        def run(name,args,label,own=False,remove=()):
            value,events=g.run(n[name],[x&0xffffffff for x in args]);assert not events,(name,events)
            live.difference_update(remove)
            if own:assert value;live.add(value)
            rows.append({'function':name,'label':label,'return':value,'state':snapshot()});return value
        def info(text=b'File',type=0,id=10,submenu=0,state=0,mask=0xff):
            r.write(TEXT,text+b'\0');r.write(INFO,W(mask,type,state,id,submenu,0x12345678,0x87654321,0xdeadbeef,TEXT,64))
        try:
            r.write(P,bytes(2048));r.write(WINDOW,W(0x00110001));r.write(WINDOW+36,W(0x30000))
            bar=run('native_gui_CreateMenu',[],'bar',own=True)
            info(b'Popup');popup=run('native_gui_CreatePopupMenu',[INFO],'popup',own=True)
            for index,id in enumerate((10,20,30)):
                info(('child'+str(index)).encode(),id=id)
                run('native_gui_InsertMenuItem',[popup,index,1,INFO],'popup append'+str(index))
            run('native_gui_GetPopupSubMenu',[popup],'actual child list')
            info(b'Top',id=100,submenu=popup)
            run('native_gui_InsertMenuItem',[bar,0,1,INFO],'bar nested popup')
            # Popup ownership is now represented through the bar's actual item.
            live.remove(popup)
            info(b'Other',id=200);run('native_gui_InsertMenuItem',[bar,100,0,INFO],'insert before command')
            info(b'Last',id=300);run('native_gui_InsertMenuItem',[bar,-1,1,INFO],'append negative position')
            for m in(bar,popup):
                run('native_gui_IsMenu',[m],'kind')
                run('native_gui_GetMenuItemCount',[m],'count')
                for at in(-1,0,1,2,9):
                    run('native_gui_GetMenuItemID',[m,at],'id'+str(at))
                    run('native_gui_GetSubMenu',[m,at],'submenu'+str(at))
            for target,position in((10,0),(1,1),(999,0)):
                run('native_gui_menu_Lookup',[popup,target,position],'lookup')
                info();r.write(INFO+32,W(OUTTEXT));r.write(OUTTEXT,b'\x55'*68)
                run('native_gui_GetMenuItemInfo',[popup,target,position,INFO],'all info masks')
                rows[-1]['output_info40']=r.read(INFO,40).hex();rows[-1]['output_text68']=r.read(OUTTEXT,68).hex()
            info(b'Renamed',id=10,state=3,mask=0x33)
            run('native_gui_SetMenuItemInfo',[popup,0,1,INFO],'replace caption/id/state/data')
            run('native_gui_EnableMenuItem',[popup,1,0x402],'enable by position keeps flags quirk')
            run('native_gui_EnableMenuItem',[popup,999,3],'missing enable')
            run('native_gui_SetMenuItemBitmaps',[popup,20,0,0x2701110,0x2702220],'checked and unchecked fields')
            run('native_gui_CheckMenuRadioItem',[popup,0,2,1,0x400],'native radio hilite behavior')
            run('native_gui_CheckMenuRadioItem',[popup,10,30,30,0],'native radio by command')
            run('native_gui_CheckMenuRadioItem',[popup,999,30,30,0],'missing radio')
            run('native_gui_SetMenu',[WINDOW,bar],'checked main-window record')
            run('native_gui_GetMenu',[WINDOW],'read attached bar')
            run('native_gui_GetSystemMenu',[WINDOW,0],'empty system menu')
            sysmenu=run('native_gui_GetSystemMenu',[WINDOW,1],'actual system menu construction',own=True)
            run('native_gui_GetMenuItemCount',[sysmenu],'system items')
            run('native_gui_DestroyMenu',[sysmenu],'free system tree',remove=[sysmenu])
            # Remove preserves a detached item with a submenu. Its actual record
            # is retained by the test caller and explicitly destroyed afterward.
            detached=U(r,bar+16)
            while U(r,detached+12)!=100:detached=U(r,detached+40)
            run('native_gui_RemoveMenu',[bar,100,0],'detach nested subtree')
            live.add(detached);rows[-1]['detached_live_record']=node(detached)
            run('native_gui_DestroyMenu',[detached],'destroy detached item',remove=[detached])
            run('native_gui_DeleteMenu',[bar,0,0x400],'delete first')
            run('native_gui_RemoveMenu',[bar,0,0x400],'remove non-popup first')
            run('native_gui_GetMenuItemCount',[bar],'empty after mutations')
            run('native_gui_DestroyMenu',[bar],'destroy empty bar',remove=[bar])
            # Strip header only, then destroy the returned actual child list.
            info(b'Strip');head=run('native_gui_CreatePopupMenu',[INFO],'strip root',own=True)
            info(b'Only',id=9);run('native_gui_InsertMenuItem',[head,0,1,INFO],'strip child')
            child=run('native_gui_StripPopupHead',[head],'strip retains children',remove=[head]);live.add(child)
            run('native_gui_menu_DestroyItem',[child],'actual private item destructor',remove=[child])
            for style in(0,0x10000,0x20000,0x30000,0x1030000):
                root=run('native_gui_CreateSystemMenu',[WINDOW,style],'factory style '+hex(style),own=True)
                run('native_gui_DestroyMenu',[root],'free factory style',remove=[root])
            assert not live
            g.run(n['native_gui_TerminateGUI'],[])
            result={'cases':rows,'shutdown_heap20':r.read(0x231a790,20).hex()}
            values.append(result);counts.append(dict(collections.Counter(x['function']for x in watch.real_entries)))
            assert all(counts[-1].get(name,0)>0 for name in SUBJECTS),counts[-1]
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
            with gzip.open(out/('entry-trace-'+str(i)+'.json.gz'),'wt',encoding='utf8')as f:json.dump(watch.real_entries,f)
            print('MENU DATA IMPLEMENTATION',i,'cases',len(rows),flush=True)
        finally:
            for at in tuple(watch.owned):watch.unown(at)
            g.remote=remote
    assert values[0]==values[1]==values[2],'menu data public results/live records/allocator metadata differ'
    assert counts[0]==counts[1]==counts[2],'actual subject entry counts differ'
    report={'result':'PASS_ACTUAL_MENU_DATA26_WITH_PRIVATE_NORMAL_CONSUMERS','ordinary_three_way_records':len(values[0]['cases']),'per_function_actual_entries':counts[0],'new26_all_executed':True,'functions_result_stubbed':False,'active_register_PC_or_frame_injected':False,'actual_heap_menu_pools_caption_ownership':True,'SetMenu_window_fixture':'valid synthetic checked main-window record; real window lifecycle not claimed','full_popup_track_normal_closure_restored':False,'physical_device_tested':False}
    (out/'menu-data-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return values[0]['cases']

D.exercise=exercise
if __name__=='__main__':D.main()
