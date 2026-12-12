"""Existing MultiEdit normal5/boundary4/large2 on preloaded whole images.

No production source/profile, frozen UI23 tool or original MEdit CLI is changed.
The run_whole body is an exact copy of the sealed MEdit run body except its
name and explicit InitData source policy: factory0 / prelinked C1. The actual
three guest/module identities remain original/main/moved throughout.
"""
from pathlib import Path
import argparse,ast,collections,gzip,hashlib,json,os,struct,sys
sys.dont_write_bytecode=True
import test_multiedit_lifecycle_actual as M
from test_multiedit_lifecycle_actual import (frame_contracts,owned_scope,MultiEditGuest,
    initialize,active_gui,snapshot,stop_observer,PROC,HEAP,INPUT,OUTPUT,STACK,U,W)
from guest_cleanup import cleanup_resources,finish_cleanup
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from test_c_recovery import STOP

GROUPS={
 'normal5':dict(styles=[0x800,0,0x2000,0x2800,0x820],inputs=True,advanced=True,boundaries=False,heap_bytes=0x10000),
 'boundary4':dict(styles=[0,0x2000,0x400000,0x4000000],inputs=False,advanced=False,boundaries=True,heap_bytes=0x10000),
 'large2':dict(styles=[0,0x2000],inputs=False,advanced=False,boundaries=True,heap_bytes=0x40000),
}
LEGACY_SHA='be954a1ebc0bcbe318825425a653c7f7ccfd6ec0d5c72c1d443525879983f9d9'
UI23_SHA='0adf71a1abcc2f6b5b859c529160d46002fc34043f74809d3293c6e35eeaba2d'

def reused_body_certificate():
    old_path=Path(M.__file__);ui_path=Path(__file__).with_name('test_dictionary_selector_actual.py')
    assert hashlib.sha256(old_path.read_bytes()).hexdigest()==LEGACY_SHA,'frozen MEdit consumer changed'
    assert hashlib.sha256(ui_path.read_bytes()).hexdigest()==UI23_SHA,'frozen UI23 owner tool changed'
    old=next(x for x in ast.parse(old_path.read_text(encoding='utf8')).body if isinstance(x,ast.FunctionDef)and x.name=='run')
    new=next(x for x in ast.parse(Path(__file__).read_text(encoding='utf8')).body if isinstance(x,ast.FunctionDef)and x.name=='run_whole')
    new.name='run';count=0
    for node in ast.walk(new):
        if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='initialize':
            assert len(node.args)==4 and ast.dump(node.args[3],include_attributes=False)==ast.dump(ast.parse('0 if i==0 else 1',mode='eval').body,include_attributes=False)
            node.args[3]=ast.Name(id='i',ctx=ast.Load());count+=1
    assert count==1 and ast.dump(old,include_attributes=False)==ast.dump(new,include_attributes=False),'MEdit body/input/guard diff exceeds explicit InitData source policy'
    return dict(result='EXACT_REUSED_BODY_EXCEPT_EXPLICIT_SOURCE_POLICY',legacy_sha256=LEGACY_SHA,UI23_sha256=UI23_SHA,
        normal_inputs_and_boundaries_unchanged=True,original_first_opcode_safety_guards_unchanged=True,
        factory_data_source_role=0,preloaded_main_and_moved_data_source_role=1,
        moved_namespace_or_owner_role_relabelled=False,legacy_raw1000_strict_failure_resolved=False)

def run_whole(guests,lookup,out,spec,styles,inputs=False,advanced=False,boundaries=False,trace_scratch=False,heap_bytes=0x10000,legacy_inputs=False):
    saved=[];adapters=[];raw=[];cases=[]
    try:
        for g in guests:
            assert not hasattr(g,'fillbox_inputs')
            g.fillbox_inputs={'profile':spec,'module':g.gui_lifecycle_inputs['module']}
        frames=frame_contracts(guests,lookup)
        with owned_scope(guests,lookup,out)as(owners,_,contexts):
            extra_saved=[(g.remote,g.remote.read(HEAP+0x10000,heap_bytes-0x10000))for g in owners]if heap_bytes>0x10000 else[]
            try:
                for i,g in enumerate(owners):
                    a=MultiEditGuest(g,lookup[i],frames[i],i==0,trace_scratch);a.initialized_data_module=contexts[i]['module'];a.lifecycle_opcodes=g.lifecycle_opcodes
                    for name in(PROC,'native_runtime_malloc','native_runtime_calloc','native_heap_allocate','native_runtime_free','native_gui_SendNotifyMessage','native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyControl','native_gui_DefaultMainWinProc'):
                        a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
                    if advanced:
                        for import_name,word in spec['imports'].items():
                            address=int(word,0)
                            if 0x2000e54<=address<0x2099016 and address not in a.remote.positive:
                                a.remote.positive[address]='UNRECOVERED_IMPORT:'+import_name;a.remote.add(address)
                    forbidden={0x14,0x74,0x1584,0x20092ca}
                    if i:forbidden.update(lookup[0][f['name']]for f in spec['functions'])
                    a.remote.guards(forbidden)
                    adapters.append(a)
                for style in styles:
                    values=[]
                    for i,a in enumerate(adapters):
                        n=lookup[i];initialize(a,n,spec,0 if i==0 else 1)
                        if heap_bytes>0x10000:
                            a.remote.write(HEAP+0x10000,b'\x6a'*(heap_bytes-0x10000))
                            result,events=a.run(n['native_heap_init'],[HEAP+0x100,HEAP+heap_bytes-0x100]);assert not events and result==0
                        a.remote.write(STACK-4096,b'\xb9'*64)
                        active_gui(a,n,i,spec,out,'main-'+hex(style))
                        a.remote.write(INPUT,b'MultiEdit parent\0');a.remote.write(INPUT+64,b'mledit\0')
                        a.remote.write(INPUT+96,(b'ABCDEFGHIJKLMNOPQRSTUVWXYZ\r\nSecond line\r\nThird\0'if inputs else b'First line\r\nSecond line\r\nThird\0'))
                        desc=INPUT+256;a.remote.write(desc,W(0x08000000,0,INPUT,0,0,0,n['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
                        parent,events=a.run(n['native_gui_CreateMainWindow'],[desc]);assert not events and parent not in(0,0xffffffff)
                        start=len(a.remote.real_entries)
                        window,events=a.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+96,0x08000000|style,0,17,4,8,136,42 if inputs else 72,parent,0])
                        assert not events and window not in(0,0xffffffff),(i,hex(style),hex(window),events)
                        assert U(a.remote,window+116)==n[PROC]
                        data=U(a.remote,window+112);assert HEAP<=data<HEAP+0x10000
                        stages=[]
                        def capture(label,result=None):
                            state=a.remote.read(data,1216)
                            count=struct.unpack_from('<I',state,24)[0];ptr=struct.unpack_from('<I',state,1128)[0];lines=[];seen=set()
                            while ptr:
                                assert HEAP<=ptr<HEAP+heap_bytes and ptr not in seen;seen.add(ptr)
                                record=a.remote.read(ptr,1424);lines.append({'address':ptr,'data':record.hex()});ptr=U(a.remote,ptr+12)
                            assert len(lines)==count,(i,count,len(lines))
                            control=bytearray(a.remote.read(window,220));assert struct.unpack_from('<I',control,116)[0]==n[PROC]
                            struct.pack_into('<I',control,116,lookup[0][PROC])
                            positions,advances=struct.unpack_from('<2I',state,1140)
                            assert a.remote.read(STACK-4096,64)==b'\xb9'*64,'actual execution exceeded4096-byte declared stack fence'
                            stages.append({'label':label,'return':result,'state':state.hex(),'control_except_verified_callback_identity':control.hex(),'character_positions4004':a.remote.read(positions,4004).hex(),'character_advances4004':a.remote.read(advances,4004).hex(),'lines':lines,'front':a.remote.read(0x3c2580,9600).hex(),'shadow':a.remote.read(0x3c0000,9600).hex()})
                        def send(msg,wp=0,lp=0):
                            ret,events=a.run(n['native_gui_SendMessage'],[window,msg,wp,lp]);assert not events
                            return ret
                        capture('create')
                        assert send(0x122)==25
                        length=send(0x132);assert length>0
                        a.remote.write(OUTPUT,b'\xa5'*256);send(0x133,200,OUTPUT)
                        text=a.remote.read(OUTPUT,256).hex();capture('query',length)
                        send(0xb1);capture('paint')
                        if inputs:
                            a.run(n['native_gui_SetFocus'],[window]);capture('focus')
                            operations=[
                                ('home',0x10,102,0),('right',0x10,106,0),
                                ('ascii',0x11,ord('X'),0),('GBK',0x11,0xd0d6,0),
                                ('left',0x10,105,0),('backspace',0x10,14,0),
                                ('end',0x10,107,0),('enter',0x10,28,0),('after-enter',0x11,ord('Q'),0),
                                ('join-home',0x10,102,0),('cross-left',0x10,105,0),('cross-right',0x10,106,0),('join-home-again',0x10,102,0),('join-backspace',0x10,14,0),('up',0x10,103,0),('down',0x10,108,0),
                                ('page-down',0x10,109,0),('page-up',0x10,104,0),
                                ('insert',0x10,110,0),('replace',0x11,ord('R'),0),
                                ('touch-down',1,0,20|(20<<16)),('touch-move1',2,0,28|(20<<16)),('touch-move2',2,0,36|(24<<16)),('touch-up',3,0,36|(24<<16)),
                                ('v-down',0x43,2,0),('v-up',0x43,1,0),('v-page-down',0x43,6,0),('v-page-up',0x43,5,0),('v-thumb',0x43,10,1),
                                ('h-right',0x42,4,0),('h-left',0x42,3,0),('h-page-right',0x42,8,0),('h-page-left',0x42,7,0),
                                ('h-thumb',0x42,10,8),('h-end',0x42,11,0),('delete',0x10,111,0)]
                            if legacy_inputs:
                                fixture=json.loads((Path(__file__).parent/'fixtures/multiedit-legacy1000.json').read_text())
                                assert styles==[0x1000]and not advanced and not boundaries and heap_bytes==0x10000
                                operations=fixture['operations'];(out/'exact-legacy-input-fixture.json').write_text(json.dumps(fixture,indent=2)+'\n')
                            for label,msg,wp,lp in operations:
                                result=send(msg,wp,lp);capture(label,result)
                            send(0xb1);capture('paint-after-inputs')
                            a.remote.write(OUTPUT,b'\xa5'*256);send(0x133,200,OUTPUT);text=a.remote.read(OUTPUT,256).hex()
                        if advanced:
                            for label,msg,wp,lp in [('readonly-on',0xf0cf,1,0),('ignored-char',0x11,ord('Z'),0),('readonly-off',0xf0cf,0,0),('password-set',0xf0cc,35,0),('password-query',0xf0d2,0,OUTPUT+220),('limit',0xf0c5,200,0),('disable',0x135,0,0),('enable',0x135,1,0),('font-query',0x130,0,0)]:
                                capture(label,send(msg,wp,lp))
                            font=a.run(n['native_gui_GetSystemFont'],[])[0];capture('font-set',send(0x131,0,font))
                            a.remote.write(INPUT+512,b'One two three four five six seven eight nine ten\r\nNew second\r\nNew third\0')
                            capture('replace-text',send(0x134,0,INPUT+512))
                            capture('selection',send(0xf0b1,0,3));send(0xb1);capture('selection-painted')
                            capture('selection-clear',send(0xf0b1,0xffffffff,0));send(0xb1)
                            resize,events=a.run(n['native_gui_MoveWindow'],[window,4,8,112,56,1]);assert not events;capture('resize',resize)
                            send(0xb1);capture('paint-resized')
                            for label,msg,wp,lp in [('negative-limit',0xf0c5,0xffffffff,0),('zero-limit',0xf0c5,0,0),('reject-character',0x11,ord('T'),0),('restore-limit',0xf0c5,100000,0),('ignored-escape-char',0x11,27,0),('default-message',0x177,0,0)]:capture(label,send(msg,wp,lp))
                        boundary_inputs=None
                        if boundaries:
                            from multiedit_boundary_inputs import exercise
                            boundary_inputs=exercise(a,n,window,data,style,send,capture,large_heap=heap_bytes>0x10000)
                        assert a.run(n['native_gui_DestroyControl'],[window])[0]==1
                        assert a.run(n['native_gui_DestroyMainWindow'],[parent])[0]==1
                        a.run(n['native_gui_MainWindowCleanup'],[parent]);a.run(n['native_gui_TerminateGUI'],[])
                        memory=snapshot(a,n,spec);heap=bytearray.fromhex(memory['private_heap']);extra=bytearray(a.remote.read(HEAP+0x10000,heap_bytes-0x10000));ids=[]
                        nested=[]if boundary_inputs is None else[(row['window'],PROC)for row in boundary_inputs['nested_real_controls']]+[(address,PROC)for address in boundary_inputs['retired_callback_windows']]
                        for address,provider in[(parent,'native_gui_DefaultMainWinProc'),(window,PROC),*nested]:
                            actual=U(a.remote,address+116)
                            if actual==n[provider]:
                                offset=address+116-HEAP;target=heap if offset<0x10000 else extra
                                if offset>=0x10000:offset-=0x10000
                                target[offset:offset+4]=W(lookup[0][provider]);ids.append({'field':address+116,'actual':actual,'provider':provider})
                        memory['private_heap']=heap.hex();memory['extra_owned_heap']=extra.hex();memory['GUI_globals']=a.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
                        events=a.remote.real_entries[start:];assert any(e['function']==PROC for e in events)
                        freed=[e['register_args'][0]for e in events if e['function']=='native_runtime_free'];assert all(v in freed for v in(data,window,parent))
                        value={'parent':parent,'window':window,'state_address':data,'stages':stages,'text_guard':text,'memory':memory,'boundary_inputs':boundary_inputs}
                        raw.append({'style':style,'implementation':i,'value':value,'callback_identities':ids,'actual_entries':events});values.append(value)
                    if values[1:]!=[values[0],values[0]]:
                        (out/'first-difference.json').write_text(json.dumps({'style':style,'values':values},indent=2)+'\n');raise AssertionError('MultiEdit lifecycle differs style'+hex(style))
                    cases.append({'function':PROC,'label':'stock-create-query-paint-destroy-'+hex(style),'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
                    print('MULTIEDIT_MAIN_PASS',len(cases),hex(style),flush=True)
            finally:
                with gzip.open(out/'raw-three-way.json.gz','wt',encoding='utf8')as z:json.dump(raw,z)
                (out/'actual-entry-counts.json').write_text(json.dumps([dict(collections.Counter(e['function']for e in a.remote.real_entries))for a in adapters],indent=2)+'\n')
                (out/'actual-copy-frame-DMA-lifetime.json').write_text(json.dumps([{'frame':a.remote.frame,'retired':a.remote.retired,'DMA':a.remote.dmas,'exact_pointer_identities':a.remote.raw_normalizations}for a in adapters])+'\n')
                (out/'preexecution-safety-inputs.json').write_text(json.dumps([a.remote.safety_entries for a in adapters],indent=2)+'\n')
                if trace_scratch:(out/'scratch-row-observations.json').write_text(json.dumps([a.remote.scratch_rows for a in adapters])+'\n')
                for a in reversed(adapters):stop_observer(a)
                for remote,raw_extra in reversed(extra_saved):
                    remote.write(HEAP+0x10000,raw_extra);assert remote.read(HEAP+0x10000,len(raw_extra))==raw_extra
                (out/'extra-heap-caller-lease.json').write_text(json.dumps(dict(result='PASS_RESTORED',range_start=hex(HEAP+0x10000),bytes_per_guest=heap_bytes-0x10000,three_actual_guest_ranges_restored=True,heap_initialized_before_InitGUI=True,live_GUI_heap_reinitialized=False),indent=2)+'\n')
        report={'result':'PASS','ordinary_scenarios':len(cases),'cases':cases,'physical_device':False,'handlers_used':False,'strict_full_snapshot_equality':True,'known_baseline1000_tail_observation_is_not_masked':True,'whole_system_C_complete':False}
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report
    finally:
        for g in guests:del g.fillbox_inputs

def checked_inputs(args):
    F=M.S/'firmware-rebuild';profile=F/'profiles/system-c-recovery-9288s.json'
    spec=json.loads(profile.read_text(encoding='utf8'))
    images=[M.config.SOURCE,args.main or F/'build/system-linked/kernel-system-C.bin',args.moved or F/'build/system-moved/kernel-system-C.bin']
    assert all(p.is_file()for p in images),'both complete images must already exist; this tool never builds'
    modules=[None,*[json.loads((p.parent/'C/C-probe.json').read_text(encoding='utf8'))for p in images[1:]]]
    ns=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})})for m in modules[1:]]]
    ns=[expand_provider_aliases(spec,n)for n in ns]
    profile_sha=hashlib.sha256(profile.read_bytes()).hexdigest();rows=[]
    for i,(image,module)in enumerate(zip(images,modules)):
        raw=image.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        if module:
            assert module['profile_sha256']==profile_sha
            assert digest==json.loads(image.with_suffix('.json').read_text(encoding='utf8'))['output_sha256']
            payload=(image.parent/'C/C-probe.bin').read_bytes();assert len(payload)==module['bytes']
            assert hashlib.sha256(payload).hexdigest()==module['sha256']
            base=int(module['address'],0);assert base==(0x2396000 if i==1 else 0x2397000)
            assert raw[64+base-0x2000000:64+base-0x2000000+len(payload)]==payload
        else:assert digest==spec['source_sha256']
        rows.append(dict(role=i,image=str(image),kernel_sha256=digest,module_sha256=module['sha256']if module else None,
            module_address=module['address']if module else None,whole_image_payload_verified=True))
    assert (F/'build/system-linked/native/opcode-map.json.gz').is_file()
    return spec,images,modules,ns,dict(profile_sha256=profile_sha,images=rows,no_build_or_ROM_fixture=True)

def exercise_group(name,settings,out,spec,images,modules,ns):
    from test_dictionary_selector_actual import WholeImages,full_image_identity
    out.mkdir(parents=True,exist_ok=False);gs=[];owner=None;primary=None;errors=[]
    try:
        for i,image in enumerate(images):
            guest=M.OracleGuest(image,out,('factory','main','moved')[i],qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/f'IRQ-{i}.log')))
            guest.remote.sock.settimeout(120);gs.append(guest)
            guest.void_entries={ns[i][f['name']]for f in spec['functions']if f.get('return')=='void'}
            guest.desktop_entry=ns[i].get('native_gui_desktop_proc',0x2036518)
            guest.gui_lifecycle_inputs=dict(profile=spec,module=modules[i],kernel=image,breakpoints=frozenset({STOP}),fresh_hardware_family='GUI_lifecycle58')
        (out/'whole-images-before.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=True),indent=2)+'\n')
        owner=WholeImages(gs,images,modules,ns,spec)
        (out/'owner-before.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
        report=run_whole(gs,ns,out,spec,**settings)
        report.update(complete_factory_main_moved_images=True,ordinary_inputs_equal_sealed_MEdit1542=True,
            readonly_whole_image_owner=True,source_ROM_or_module_written_by_owner=False,
            original_InitData_ROM_fixture_used=False,legacy_raw1000_strict_failure_resolved=False)
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print('MULTIEDIT_WHOLE_GROUP_PASS',name,flush=True)
    except BaseException as error:primary=error;raise
    finally:
        # Preserve identity checks even when a strict byte/pixel assertion fails.
        if owner is not None:
            try:
                (out/'owner-after.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
                (out/'whole-images-after.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=False),indent=2)+'\n')
            except BaseException as error:errors.append(dict(kind='after-image-identity',error=repr(error)))
        errors+=cleanup_resources(ownership=owner,guests=gs)
        logs=[]
        for i in range(len(gs)):
            p=out/f'IRQ-{i}.log'
            if not p.is_file():errors.append(dict(kind='missing-physical-IRQ-log',role=i));continue
            raw=p.read_bytes();events=[line for line in raw.decode('utf8',errors='replace').splitlines()if'IRQ vector='in line or'NMI vector='in line]
            logs.append(dict(role=i,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),physical_events=events,owned_process_closed_before_read=True))
            if events:errors.append(dict(kind='physical-IRQ-domain',role=i,events=events))
        (out/'physical-interrupt-domain.json').write_text(json.dumps(dict(result='PASS_ZERO_PHYSICAL_IRQ_NMI'if not any(x.get('physical_events')for x in logs)and len(logs)==3 else'FAIL',logs=logs),indent=2)+'\n')
        (out/'whole-family-disposal.json').write_text(json.dumps(dict(group=name,primary=None if primary is None else repr(primary),cleanup_errors=errors,source_or_module_fixtures=False),indent=2)+'\n')
        finish_cleanup(errors,primary)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,help='fresh output directory, required for execution')
    p.add_argument('--main',type=Path,help='already-built complete main image')
    p.add_argument('--moved',type=Path,help='already-built complete moved image')
    p.add_argument('--group',choices=(*GROUPS,'all'),default='all')
    p.add_argument('--check-only',action='store_true',help='static input/body/image hash checks; no guest/build/product write')
    args=p.parse_args();certificate=reused_body_certificate()
    spec,images,modules,ns,inputs=checked_inputs(args)
    if args.check_only:
        print(json.dumps(dict(result='PASS_STATIC_ONLY_NO_VM',body_reuse=certificate,inputs=inputs,groups=GROUPS),indent=2));return
    if args.out is None:p.error('--out is required for execution')
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'static-input-provenance.json').write_text(json.dumps(dict(body_reuse=certificate,inputs=inputs,groups=GROUPS),indent=2)+'\n')
    groups=list(GROUPS)if args.group=='all'else[args.group]
    for name in groups:exercise_group(name,GROUPS[name],args.out/name,spec,images,modules,ns)
    (args.out/'validation.json').write_text(json.dumps(dict(result='PASS_SCOPED_NORMAL5_BOUNDARY4_LARGE2_WHOLE_IMAGES',groups=groups,
        three_way_sequences=sum(len(GROUPS[n]['styles'])for n in groups),source_or_module_fixtures=False,
        exact_original_guards=True,baseline1000_legacy_strict_FAIL_still_OPEN=True,
        physical_device_verified=False,whole_system_C_complete=False),indent=2)+'\n')
if __name__=='__main__':main()
