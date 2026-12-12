"""Real initialized font metrics and screen capture/restore providers."""
from pathlib import Path
import os,sys,json,struct,hashlib,shutil
S=Path(__file__).resolve().parents[2];F=S/'firmware-rebuild';R=S;A=F/'build/menu-support4-proof';A.mkdir(parents=True,exist_ok=True)
os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S)
import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
P=0x2740000;TEXT=P;EXTENT=P+1024

def exercise(gs,ns,out,spec):
    cache=F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True)
    if not cache.exists():shutil.copyfile(F/'build/MenuSupport1285-v4/native/opcode-map.json.gz',cache)
    assert cache.read_bytes()==(F/'build/MenuSupport1285-v4/native/opcode-map.json.gz').read_bytes()
    primary=json.loads((F/'build/MenuSupport1285-v4/C/C-probe.json').read_text(encoding='utf8'));moved=json.loads((out/'moved/C-probe.json').read_text(encoding='utf8'))
    fonts=[];defaults=[];records=[]
    for i,g in enumerate(gs):
        g.initialized_data_module=(None,primary,moved)[i];initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,'menusupport')
        fonts.append(U(g.remote,int(spec['bindings']['native_gui_font_dev_records'],0)))
        defaults.append(g.remote.read(0x22930e0,8))
    def check(name,label,call):
        values=[call(g,n,i)for i,(g,n)in enumerate(zip(gs,ns))]
        if not values[0]==values[1]==values[2]:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'values':values},indent=2)+'\n',encoding='utf8');raise AssertionError(name+' '+label)
        records.append({'function':name,'label':label,'value':values[0]})
        (out/'partial-cases.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8');print('PASS',len(records),name,label,flush=True)
    for index in range(15):
        def width(g,n,i):
            r=g.remote;r.write(0x22930e4,W(fonts[i]+108*index));before=r.read(fonts[i],15*108)+r.read(0x231a790,20)
            value,events=g.run(n['native_gui_GetSysCCharWidth'],[]);assert not events
            assert before==r.read(fonts[i],15*108)+r.read(0x231a790,20)
            return value
        check('native_gui_GetSysCCharWidth','real-devfont-'+str(index),width)
    strings=[b'',b'File',b'A\x07B',b'AB\bC',b'\b\bA',b'A\tB',b'12345678\tX',b'A\nBB',b'A\vBB',b'AB\rC',b'A\x0cB',b'\x81\x82A',b'A\x81X']
    for index in(0,3,7,11,14):
        for text in strings:
            def extent(g,n,i):
                r=g.remote;r.write(0x22930e0,W(fonts[i]+108*index,fonts[i]+108*((index+1)%15)));r.write(TEXT,text+b'\0');r.write(EXTENT,b'\x55'*8)
                before=r.read(fonts[i],15*108)+r.read(0x231a790,20)
                value,events=g.run(n['native_gui_GetSysTabbedTextExtent'],[TEXT,EXTENT]);assert value is None and not events
                assert before==r.read(fonts[i],15*108)+r.read(0x231a790,20)
                return {'extent':r.read(EXTENT,8).hex(),'input':r.read(TEXT,len(text)+1).hex()}
            check('native_gui_GetSysTabbedTextExtent',str(index)+'/'+text.hex(),extent)
    for i,g in enumerate(gs):g.remote.write(0x22930e0,defaults[i])
    # Whole allocated screen buffers and both framebuffers are compared; actual
    # GAL/GC drivers execute, and all recovered old entry guards remain active.
    for x,y,w,h in[(0,0,4,3),(7,11,9,5),(147,227,8,6),(2,9,1,1)]:
        def screen(g,n,i):
            r=g.remote;pattern=bytes((j*17+j//40)&255 for j in range(9600));r.write(0x3c0000,pattern);r.write(0x3c2580,pattern)
            heap_before=r.read(0x231a790,20).hex();pointer,events=g.run(n['native_gui_SaveCoveredScreenBox'],[x,y,w,h]);assert pointer and not events
            gal=U(r,0x22925bc);bpp=U(r,gal+4);raw=r.read(pointer,w*h*bpp)
            r.write(0x3c0000,b'\x55'*9600);r.write(0x3c2580,b'\x55'*9600)
            value,events=g.run(n['native_gui_PutSavedBoxOnScreen'],[x,y,w,h,pointer]);assert value is None and not events
            result={'pointer':pointer,'saved_buffer':raw.hex(),'front':r.read(0x3c2580,9600).hex(),'shadow':r.read(0x3c0000,9600).hex(),'physical_GC_data':r.read(U(r,gal),68).hex(),'heap_before':heap_before}
            assert r.read(pointer,w*h*bpp)==raw
            g.run(n['native_runtime_free'],[pointer]);result['heap_after']=r.read(0x231a790,20).hex();return result
        check('native_gui_SaveCoveredScreenBox+native_gui_PutSavedBoxOnScreen',f'{x}/{y}/{w}/{h}',screen)
    for i,g in enumerate(gs):g.run(ns[i]['native_gui_TerminateGUI'],[])
    report={'result':'PASS_REAL_FONT_AND_SCREEN_SUPPORT4','ordinary_three_way_records':len(records),'actual_generated_devfonts':15,'tabbed_text_strings_per_selected_font':len(strings),'font_count_in_tabbed_cases':5,'real_screen_capture_restore_pairs':4,'return_or_callback_stubs':False,'full_popup_lifecycle_restored':False,'physical_device_tested':False}
    (out/'menu-support-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');return records

D.exercise=exercise
if __name__=='__main__':D.main()
