"""Actual GUI, SDK callbacks, post queue and edit consumer; rank/event pending."""
from pathlib import Path
import os,json,sys,shutil,struct,collections,gzip
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True)
os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S);
import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from test_messagebox_natural import NaturalRemote
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
from timeout_observer import install
from ime_application_probe import probe,CODE,STATE
from pen_fs_component import ComponentRemote,disk_image,mount,BLOCK_READ,BLOCK_WRITE,disk_digest
import gui_lifecycle_cases as LC
LC.HEAP=0x2400000;LC.HEAP_BYTES=0x1f0100
MODEL=Path(os.environ['BBK9288S_IME_PEN_INPUT'])
BUILD=os.environ.get('BBK_IME_GUI_BUILD')or(sys.argv[sys.argv.index('--build')+1]if'--build'in sys.argv else'Ime-GUI-WIP-v1');P=0x2740000
def exercise(gs,ns,out,spec):
    cache=F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True);expected=F/'build'/BUILD/'native/opcode-map.json.gz'
    if not cache.exists():shutil.copyfile(expected,cache)
    assert gzip.decompress(cache.read_bytes())==gzip.decompress(expected.read_bytes())
    primary=json.loads((F/'build'/BUILD/'C/C-probe.json').read_text());moved=json.loads((out/'moved/C-probe.json').read_text());values=[];counts=[]
    ime_entries=[x['name']for x in spec['functions']if x['source'].startswith(('gui_ime_','pen_'))or x['name']in('native_gui_RectReverse','native_gui_WindowToScreen','native_gui_GetHosting','native_gui_text_ByteBoundary')]
    for i,g in enumerate(gs):
        n=ns[i];g.initialized_data_module=(None,primary,moved)[i];initialize(g,n,spec,i)
        remote=g.remote;rows=[];observer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:{'implementation':i,'last_step':rows[-1]['label']if rows else 'SDK application setup'})
        watch=ComponentRemote(remote);watch.failure=out/('old-entry-failure-'+str(i)+'.json');g.remote=watch;r=watch
        observed=ime_entries+['native_gui_GetMessage','native_gui_DispatchMessage','native_gui_messagebox_CloseIME','native_launcher_restore_input','native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_gui_GetWindowText','native_gui_SendMessage','native_gui_PostMessage','native_gui_edit_proc']
        for name in observed:
            if name in n:watch.positive[n[name]]=name;watch.add(n[name])
        for name,word in spec['imports'].items():
            at=int(word,0)
            if 0x2000e54<=at<0x2099016 and at not in watch.positive and at not in(BLOCK_READ,BLOCK_WRITE):watch.positive[at]='native-import:'+name;watch.add(at)
        watch.negative={0x14,0x74,0x1584}|({int(f['start'],0)for f in spec['functions']}if i else set())
        for at in(0x14,0x74,0x1584):watch.add(at)
        def pump():
            for number in range(150):
                value,events=g.run(n['native_gui_GetMessage'],[P,main]);assert value and not events
                sentinel=U(r,P)==main and U(r,P+4)==0x7fd
                g.run(n['native_gui_TranslateMessage'],[P]);g.run(n['native_gui_DispatchMessage'],[P])
                if sentinel:return number+1
            raise AssertionError('normal application queue did not drain')
        def text():
            value,events=g.run(syms['ime_test_text'],[]);assert not events
            return r.read(STATE+256,128).split(b'\0',1)[0].hex()
        def shot():
            state=list(struct.unpack('<10I',r.read(STATE,40)));state[2]='original application idle handler'if state[2]==n['native_gui_lifecycle_AcquireEvents']else state[2]
            h=U(r,0x238073c);s=U(r,0x2380738)
            fields=(0,4,8,12,16,20,24,28,32,36,40,108,112,124,128,160,188,192,196,208)
            record=lambda p:{str(o):U(r,p+o)for o in fields}if p else None
            return{'application':state,'edit_text':text(),'IME_globals':r.read(0x22a419c,240).hex(),'IME_runtime_globals':r.read(0x2380730,20).hex(),
              'ime_window':record(h),'selector_window':record(s),'focus':U(r,0x22931f4),'heap20':r.read(0x231a790,20).hex(),
              'PEN_ready':U(r,0x2305f70),'PEN_buffer':U(r,0x23067c4),'PEN_context':__import__('hashlib').sha256(r.read(0x2305fc4,2048)).hexdigest(),'block_events':r.medium.events.copy(),'disk_digest':disk_digest(r.medium.model['disk']),'instant_paint':U(r,0x22932ec),'front':r.read(0x3c2580,9600).hex(),'shadow':r.read(0x3c0000,9600).hex()}
        def run(name,args,label,drain=True):
            at=n.get(name,syms.get(name));ret,events=g.run(at,[x&0xffffffff for x in args]);assert not events
            pumped=pump()if drain else 0;rows.append({'function':name,'label':label,'return':ret,'pumped':pumped,'state':shot()})
            (out/('partial-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n');print('IME GUI',i,len(rows),label,flush=True);return ret
        def click(x,y,label):return run('ime_test_click',[x,y],label)
        try:
            model=MODEL.read_bytes();assert __import__('hashlib').sha256(model).hexdigest()=='0353efe4d6bd12a875ef71f5fb69c8600b1ef94c578b37790d6cd028dd209402'
            mount(g,n,disk_image(model));active_gui(g,n,i,spec,out,'ime-model')
            raw,syms=probe(out/('application-'+str(i)),n);r.write(CODE,raw);r.write(STATE,bytes(512));r.write(P,bytes(256))
            g.void_entries|={syms[k]for k in('ime_test_click','ime_test_message','ime_test_cleanup')}
            main,events=g.run(syms['ime_test_setup'],[]);assert main and not events
            assert U(r,STATE+8)==n['native_gui_lifecycle_AcquireEvents'];pump()
            run('native_gui_SetImeFilter',[255],'enable both native handwriting mode options')
            run('ime_test_open',[64],'actual model file load and mode64 GUI open');assert U(r,0x238073c) and U(r,0x2305f70)==1
            assert r.read(U(r,0x23067c4),len(model))==model and U(r,0x2380730)==0
            def geometry(at):return struct.unpack('<4i',r.read(at,16))
            left=geometry(0x21cd5b4);right=geometry(0x21cd5c4)
            for row in range(3):click(left[0]+2,left[1]+row*14+2,'mode64 actual choice button '+str(row))
            click(right[0]+2,right[1]+2,'mode64 actual space into edit');assert text()==b' '.hex()
            click(right[0]+2,right[1]+16,'mode64 actual backspace into edit');assert text()==''
            click(right[0]+2,right[1]+30,'mode64 actual enter into edit')
            click(left[0]+2,left[1]+44,'mode64 disabled previous-page hit')
            click(right[0]+2,right[1]+44,'mode64 disabled next-page hit')
            run('ime_test_message',[0x7f9,0,0],'mode64 actual 8-option selector open');assert r.read(0x2380741,1)==b'\1'
            run('ime_test_message',[0x10,1,0],'mode64 selector Esc lifecycle')
            run('native_gui_SetCurIme',[128],'live real mode128 handwrite layout transition')
            bottom=geometry(0x21cd584)
            for col in range(1,4):click(bottom[0]+col*20+2,bottom[1]+2,'mode128 actual choice button '+str(col))
            click(bottom[0]+4*20+2,bottom[1]+2,'mode128 actual space');assert text()==b' '.hex()
            click(bottom[0]+5*20+2,bottom[1]+2,'mode128 actual backspace');assert text()==''
            click(bottom[0]+6*20+2,bottom[1]+2,'mode128 actual enter')
            click(bottom[0]+2,bottom[1]+2,'mode128 disabled previous-page hit')
            click(bottom[0]+7*20+2,bottom[1]+2,'mode128 disabled next-page hit')
            run('native_gui_messagebox_CloseIME',[],'actual model-backed main selector hook shutdown');assert not U(r,0x238073c)
            run('ime_test_open',[128],'mode128 reopen with real model still owned')
            run('native_gui_messagebox_CloseIME',[],'mode128 second actual shutdown')
            run('native_pen_UnloadFile',[],'actual model release after GUI close')
            g.run(syms['ime_test_cleanup'],[]);g.run(n['native_gui_TerminateGUI'],[])
            result={'cases':rows,'shutdown_heap20':r.read(0x231a790,20).hex()};values.append(result)
            counter=dict(collections.Counter(x['function']for x in watch.real_entries));counts.append(counter)
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(result,indent=2)+'\n')
            with gzip.open(out/('entry-trace-'+str(i)+'.json.gz'),'wt')as f:json.dump(watch.real_entries,f)
            remaining={k:v for k,v in counter.items()if k.startswith('native-import:')};assert not remaining,('unrecovered dependency reached',remaining)
        finally:
            (out/('last-entry-trace-'+str(i)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for at in tuple(watch.owned):
                try:watch.unown(at)
                except BaseException:break
            observer.close();g.remote=remote
    for step,xs in enumerate(zip(*(v['cases']for v in values))):
        if not xs[0]==xs[1]==xs[2]:(out/'first-difference.json').write_text(json.dumps({'step':step,'rows':xs},indent=2)+'\n');raise AssertionError(('actual GUI three-way difference',step,xs[0]['label']))
    assert values[0]['shutdown_heap20']==values[1]['shutdown_heap20']==values[2]['shutdown_heap20']
    report={'result':'PASS_MODEL_BACKED_MODE64_128_REAL_GUI_SOFTWARE_COMPONENT_SCOPE','physical_block_RETURN_and_RET_explicit_fixture':True,'NAND_MMIO_driver_validated':False,'steps':len(values[0]['cases']),'physical_tested':False,'full_handwriting_raw_event_capture_closed':False,'pending_rank_raw_event_are_not_permitted_on_this_scope':True,'no_selected_C_outputs_returns_PC_or_pixels_substituted':True}
    (out/'ime-model-gui-validation.json').write_text(json.dumps(report,indent=2)+'\n');return values[0]['cases']
D.A=A;D.exercise=exercise
if __name__=='__main__':D.main()
