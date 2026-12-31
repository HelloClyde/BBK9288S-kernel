"""Mapped4 via genuine SDK fields in three preloaded whole images.

Default/check-only compiles the application and inspects existing products;
it never starts a VM. --execute is a separate future runtime gate. There is
no child C-module build/load, provider-pointer argument or new state mask.
"""
from pathlib import Path
import argparse,ast,collections,gzip,hashlib,json,os,struct,sys,zipfile
sys.dont_write_bytecode=True
from mapping_whole_actual_probe import CODE,FIELDS,compile_probe
F=Path(__file__).resolve().parents[1]
NAMES=tuple('native_gui_'+n for n in FIELDS)
SLOTS=(0x3b8,0x3bc,0x3c0,0x3c4)
OFFSETS=(124,116,140,132)
SCRATCH=0x27b0000
REPORT=0x2708800
GUI_INPUTS=(('identity',(1,1),(0,0),(1,1),(0,0)),
            ('double',(2,2),(0,0),(1,1),(0,0)),
            ('half',(1,1),(2,1),(2,2),(0,0)),
            ('offset',(1,1),(3,2),(1,1),(1,1)))
REFERENCE_RECIPE=F/'tools/fixtures/mapping-input-reference.py.txt'
REFERENCE_ARCHIVE_SHA='261237c75b29a17ec468b161a6ce053bcda6cad5b54e4b6d5d3b6235f39f59dc'
REFERENCE_RECIPE_SHA='9375d58b4469f735aef196237d607a8f2fefc311b618f59d9776f518e313c1ac'
# Exact small projection of historical child/BUILD.json in the sealed archive.
# This is source metadata, not a build, payload or device dump. static_slots
# and the12 actual provider-code checks independently establish these offsets.
REFERENCE_BUILD_SHA='75f5e9fef9e4ec14c017027fa2b0942b34d520fbf2c8b9bc4bbd644f8a457713'
REFERENCE_RANGE_NAMES=('native_gui_SetViewportExt','native_gui_SetViewportOrg','native_gui_SetWindowExt','native_gui_SetWindowOrg')
REFERENCE_DC_WRITE_ORDER=((124,128),(116,120),(140,144),(132,136))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def W(*v):return struct.pack('<'+'I'*len(v),*(n&0xffffffff for n in v))
def component_cases(offset):
    return [('null',0,0),('external',SCRATCH,SCRATCH+0x200)]+[(f'alias{d}',SCRATCH,SCRATCH+offset+d)for d in(-4,0,4)]
def component_bytes(selector,serial):
    return bytes((k*37+selector*17+serial*11)&255 for k in range(0x300))
def eval_scalar(n,env):
    if isinstance(n,ast.Constant)and isinstance(n.value,int):return n.value
    if isinstance(n,ast.Name):return env[n.id]
    if isinstance(n,ast.UnaryOp)and isinstance(n.op,ast.USub):return -eval_scalar(n.operand,env)
    if isinstance(n,ast.BinOp):
        a,b=eval_scalar(n.left,env),eval_scalar(n.right,env)
        if isinstance(n.op,ast.Add):return a+b
        if isinstance(n.op,ast.Mult):return a*b
        if isinstance(n.op,ast.BitAnd):return a&b
    raise ValueError('unapproved old-fixture scalar AST '+ast.dump(n))
def input_certificate(archive):
    if archive is None:
        raw=REFERENCE_RECIPE.read_bytes();build=None
    else:
        assert sha(archive)==REFERENCE_ARCHIVE_SHA
        with zipfile.ZipFile(archive)as z:
            raw=z.read('recipes/test_mapping_child.py');build=json.loads(z.read('child/BUILD.json'))
    assert hashlib.sha256(raw).hexdigest()==REFERENCE_RECIPE_SHA
    text=raw.decode('utf-8');tree=ast.parse(text)
    oldcases=next(n.value for n in ast.walk(tree)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='cases'for t in n.targets))
    assert isinstance(oldcases,ast.BinOp)and isinstance(oldcases.op,ast.Add)
    prefix=ast.literal_eval(oldcases.left);comp=oldcases.right
    assert isinstance(comp,ast.ListComp)and len(comp.generators)==1
    deltas=ast.literal_eval(comp.generators[0].iter)
    oldpattern=next(n.value.args[0].elt for n in ast.walk(tree)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='before'for t in n.targets)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='bytes')
    gui=next(n for n in ast.walk(tree)if isinstance(n,ast.For)and isinstance(n.target,ast.Tuple)and [v.id for v in n.target.elts if isinstance(v,ast.Name)]==['label','vext','vorg','wext','worg'])
    assert ast.literal_eval(gui.iter)==GUI_INPUTS
    if build is not None:
        assert [r['name']for r in build['ranges']]==list(NAMES)
        assert [r['DC_write_order'][0]for r in build['ranges']]==list(OFFSETS)
    else:
        assert REFERENCE_RANGE_NAMES==NAMES
        assert tuple(pair[0]for pair in REFERENCE_DC_WRITE_ORDER)==OFFSETS
    byte_literals={n.value for n in ast.walk(tree)if isinstance(n,ast.Constant)and isinstance(n.value,bytes)}
    assert {b'Mapping parent\0',b'mledit\0',b'Mapped selection test\0'}<=byte_literals
    wordcalls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)and n.func.value.id=='M'and n.func.attr=='W']
    parent=next(n for n in wordcalls if len(n.args)==13)
    for k,v in {0:0x08000000,1:0,3:0,4:0,5:0,7:0,8:0,9:159,10:239,11:0,12:0}.items():assert ast.literal_eval(parent.args[k])==v
    assert ast.unparse(parent.args[2])=='M.INPUT' and ast.unparse(parent.args[6])=="n['native_gui_DefaultMainWinProc']"
    def old_provider_call(name):
        return next(n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='run'and n.args and ast.unparse(n.args[0])=="n['"+name+"']")
    child=old_provider_call('native_gui_CreateWindowEx').args[1]
    assert isinstance(child,ast.List)and len(child.elts)==11
    assert [ast.literal_eval(n)for n in child.elts[2:9]]==[0x08002800,0,17,4,8,136,72]
    assert ast.unparse(child.elts[0])=='M.INPUT + 64'and ast.unparse(child.elts[1])=='M.INPUT + 96'and ast.unparse(child.elts[9])=='parent'and ast.literal_eval(child.elts[10])==0
    assert any(ast.literal_eval(ast.Tuple(elts=n.args,ctx=ast.Load()))==(2,2,24,18)for n in wordcalls if all(isinstance(v,ast.Constant)for v in n.args))
    reverse=old_provider_call('native_gui_ReverseScr').args[1]
    assert ast.unparse(reverse.elts[0])=='dc'and [ast.literal_eval(x)for x in reverse.elts[1:]]==[8,8,16,12]
    mode=old_provider_call('native_gui_SetMapMode').args[1]
    assert ast.unparse(mode.elts[0])=='dc'and ast.literal_eval(mode.elts[1])==1
    cases=[]
    for j,(name,offset)in enumerate(zip(NAMES,OFFSETS)):
        old=prefix+[(f'alias{d}',eval_scalar(comp.elt.elts[1],{}),eval_scalar(comp.elt.elts[2],{'offset':offset,'delta':d}))for d in deltas]
        assert old==component_cases(offset)
        for serial,(label,dc,point)in enumerate(old):
            actual=component_bytes(j,serial)
            expected_input=bytes(eval_scalar(oldpattern,{'k':k,'j':j,'serial':serial})for k in range(0x300))
            assert actual==expected_input
            expected=bytearray(actual)
            if dc:expected[offset:offset+8]=actual[point-SCRATCH:point-SCRATCH+8]
            cases.append(dict(index=len(cases),kind='component',selector=j,provider=name,label=label,dc=hex(dc),point=hex(point),DC_write_order=[offset,offset+4],
                before_bytes=len(actual),before_sha256=hashlib.sha256(actual).hexdigest(),expected_after_sha256=hashlib.sha256(expected).hexdigest(),
                exact_old_point_geometry_and_768_input_bytes_reused=True,expected_alias_reads_use_immutable_before_bytes=True))
    for label,*pairs in GUI_INPUTS:
        cases.append(dict(index=len(cases),kind='actual-GUI-DC',label=label,pairs=pairs,
            parent=[0x08000000,0,'INPUT',0,0,0,'actual DefaultMainWinProc',0,0,159,239,0,0],
            child_class='mledit',child_caption='Mapped selection test',child=[0x08002800,0,17,4,8,136,72,'actual parent',0],
            point='INPUT+512',map_mode=1,erase_rect=[2,2,24,18],erase_message=0xb0,reverse_scr=[8,8,16,12],
            exact_old_mapping_and_drawing_data_reused=True,GetClientDC_produced_by_real_SDK_field=True))
    assert len(cases)==24
    certificate=dict(result='PASS_ALL24_ORIGINAL_INPUTS_REUSED_STATIC_CERTIFICATE',archive=str(archive)if archive is not None else None,archive_sha256=REFERENCE_ARCHIVE_SHA,recipe_member='recipes/test_mapping_child.py',recipe_sha256=hashlib.sha256(raw).hexdigest(),
        old_cases_AST=ast.dump(oldcases,include_attributes=False),old_pattern_AST=ast.dump(oldpattern,include_attributes=False),old_GUI_tuple=ast.literal_eval(gui.iter),
        old_exact_parent_descriptor=ast.get_source_segment(text,parent),old_exact_child_input=ast.get_source_segment(text,child),old_exact_reverse_input=ast.get_source_segment(text,reverse),cases=cases,
        changed_call_mechanism='Old consumer accepted provider pointer and child module injection. New consumer accepts only ordinal/DC/Point/report and calls real GUI-root typed field; real GetClientDC is also obtained through SDK field.',
        producer_addresses_not_reused_as_consumer_arguments=True,old_raw_runtime_result_is_not_current_API_table_proof=True)
    if archive is None:
        certificate.update(reference_source='exact project-authored historical recipe source fixture; AST parse only, never executed',
            reference_fixture=str(REFERENCE_RECIPE),private_archive_opened=False,
            historical_range_projection=dict(source_member='child/BUILD.json',source_member_sha256=REFERENCE_BUILD_SHA,
                names=REFERENCE_RANGE_NAMES,DC_write_order=REFERENCE_DC_WRITE_ORDER,
                independently_checked_by='current whole-image fixed slots and actual provider load/store code'),
            fixture_license_scope='Project-authored host test recipe with synthetic C source; exact original bytes. No raw device dump, factory firmware bytes, compiled payload or proprietary SDK header is included.')
    return certificate

def configuration(args):
    sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'));import config
    sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']).resolve()
    profile=F/'profiles/system-c-recovery-9288s.json';spec=load(profile)
    images=[config.SOURCE,args.main or F/'build/system-linked/kernel-system-C.bin',args.moved or F/'build/system-moved/kernel-system-C.bin']
    modules=[None,*[load(p.parent/'C/C-probe.json')for p in images[1:]]]
    assert len(spec['functions'])==1612,'This prepared gate is pinned to the C1612 profile'
    assert all(m['profile_sha256']==sha(profile)for m in modules[1:])
    return config,sdk,profile,spec,images,modules

def static_slots(images,modules,spec):
    api=load(F/'profiles/subsystems-9288s.json');gui=next(t for t in api['api_tables']if t['id']=='gui')
    assert int(gui['address'],0)==0x2000324
    functions={r['name']:r for r in spec['functions']}
    records=[]
    for role,(image,module)in enumerate(zip(images,modules)):
        raw=image.read_bytes();assert int.from_bytes(raw[64+0x204:64+0x208],'little')==0x2000324
        rows=[]
        for name,offset in zip(NAMES,SLOTS):
            entry=gui['entries'][offset//4];original=int(functions[name]['start'],0)
            assert int(entry['offset'],0)==offset and int(entry['address'],0)==original
            expected=original if role==0 else int(module['symbols'][name],0)
            at=64+0x324+offset;value=int.from_bytes(raw[at:at+4],'little');assert value==expected
            rows.append(dict(provider=name,SDK_field=name.removeprefix('native_gui_'),offset=hex(offset),original_fixed_slot=hex(0x2000324+offset),
                original_target=hex(original),actual_whole_image_word=hex(value),actual_expected_provider=hex(expected),exact_match=True))
        records.append(dict(role=role,image=str(image),image_sha256=sha(image),GUI_root_pointer_address='0x2000204',GUI_root_value='0x2000324',module_sha256=None if module is None else module['sha256'],slots=rows))
    return records

def static_load_store_proof(images,modules,spec,application):
    sys.path.insert(0,str(F/'tools'));from native_flow import Image
    op=F/'build/system-linked/native/opcode-map.json.gz'
    with gzip.open(op,'rt')as stream:ops=json.load(stream)['entries']
    records=[];providers={r['name']:r for r in spec['functions']}
    for role,(image,module)in enumerate(zip(images,modules)):
        raw=image.read_bytes()[64:];im=Image(raw,0x2000000,0x2000e54,0x2000000+len(raw),ops)
        for name,offset in zip(NAMES,OFFSETS):
            start=int(providers[name]['start'],0)if role==0 else int(module['symbols'][name],0)
            end=start+20;at=start;instructions=[]
            while at<end:
                i=im.decode(at);instructions.append(i);at=i.end
            assert at==end and len(instructions)==7
            loads=[j for j,i in enumerate(instructions)if i.word&0xff00==0x3000]
            stores=[j for j,i in enumerate(instructions)if i.word&0xff00==0x3c00]
            assert len(loads)==len(stores)==2 and max(loads)<min(stores)
            assert all((instructions[j].word>>4)&15==7 for j in loads),'Point loads must use incoming Point register R7'
            assert [instructions[j].ext[0]if instructions[j].ext else 0 for j in loads]==[0,4]
            assert all((instructions[j].word>>4)&15==6 for j in stores),'DC stores must use incoming handle R6'
            guard=instructions[1]
            assert instructions[0].word==0x6806 and guard.base=='jreq' and not guard.delayed and guard.target==instructions[-1].address and instructions[-1].base=='ret'
            actual_store_offsets=[i.ext[0]if i.ext else 0 for i in(instructions[j]for j in stores)]
            assert actual_store_offsets==[offset,offset+4]
            records.append(dict(role=role,provider=name,start=hex(start),bytes=20,logical_instructions=7,
                two_point_word_loads_before_either_DC_store=True,null_DC_branches_to_RET_before_point_read=True,
                actual_point_load_offsets=[0,4],point_input_register=7,DC_destination_register=6,
                actual_DC_store_offsets=actual_store_offsets,whole_image_code_sha256=hashlib.sha256(raw[start-0x2000000:end-0x2000000]).hexdigest()))
    # Payload contains a genuine root read; it has no linked provider symbol.
    payload=Path(application['ELF_path']).with_suffix('.bin').read_bytes();im=Image(payload,CODE,CODE,CODE+len(payload),ops)
    at=CODE;root_reads=[];previous=None;payload_instructions=[]
    while at<CODE+len(payload):
        i=im.decode(at)
        payload_instructions.append(dict(address=hex(at),word=hex(i.word),EXT=list(i.ext),instruction=i.text))
        if i.word&0xff00==0x3000 and len(i.ext)==2 and(i.ext[0]<<13|i.ext[1])==0x2000204:
            root_reads.append(dict(load=hex(at),form='direct exact R15-relative memory read',source_address='0x2000204'))
        elif previous and previous.word&0xfc00==0x6c00 and i.word&0xff00==0x3000 and not i.ext and (i.word>>4)&15==previous.word&15:
            value=(previous.word>>4)&63
            for j,e in enumerate(reversed(previous.ext)):value|=e<<(6+13*j)
            if value==0x2000204:
                root_reads.append(dict(address_constructor=hex(previous.address),load=hex(at),register=previous.word&15,
                    form='adjacent exact word address constructor followed by load through same register',source_address='0x2000204'))
        previous=i
        at=i.end
    assert root_reads,'compiled payload lacks actual GUI root memory read'
    return dict(actual_provider_code=records,payload_actual_GUI_root_memory_reads=root_reads,payload_instructions=payload_instructions,
        payload_bytes_are_only_application=True,provider_injection_or_call_argument=False)

def exercise(gs,ns,modules,images,spec,out,payload,app,certificate):
    # These imports and all VM operations are unreachable in check-only mode.
    import test_multiedit_lifecycle_actual as M
    from test_dictionary_selector_actual import scope
    all_values=[];entries=[];reports=[];lifecycle=[]
    adapters=[];extra=[]
    with scope(gs,ns,modules,images,spec,out)as(owners,checked,frames):
        try:
            for role,g in enumerate(owners):
                a=M.MultiEditGuest(g,ns[role],frames[role],role==0,False)
                a.initialized_data_module=modules[role];a.lifecycle_opcodes=g.lifecycle_opcodes;adapters.append(a)
                extra.append((a.remote,a.remote.read(SCRATCH,0x300)))
                # Only the SDK application in leased test RAM is loaded.
                a.remote.write(CODE,payload);a.void_entries.add(app['mapped_whole_consume'])
                forbidden={0x14,0x74,0x1584,0x20092ca}
                if role:forbidden.update(int(f['start'],0)for f in spec['functions'])
                forbidden.update(int(p,0)for p in spec['imports'].values()if 0x2000e54<=int(p,0)<0x2099016)
                a.remote.guards(forbidden)
                for name in NAMES:a.remote.positive[ns[role][name]]=name;a.remote.add(ns[role][name])
                values=[];slot_reports=[];all_values.append(values);reports.append(slot_reports)
                def call(selector,dc,point):
                    before=len(a.remote.real_entries);a.remote.write(REPORT,bytes(16))
                    try:unused,events=a.run(app['mapped_whole_consume'],[selector,dc,point,REPORT])
                    except BaseException as error:
                        (out/f'field-call-failure-{role}.json').write_text(json.dumps(dict(role=role,selector=selector,dc=hex(dc),point=hex(point),primary=repr(error),raw_report=a.remote.read(REPORT,16).hex(),actual_registers=a.remote.regs()),indent=2)+'\n')
                        raise
                    assert not events
                    report=list(struct.unpack('<4I',a.remote.read(REPORT,16)))
                    expected=[selector,0x2000324,0x2000324+SLOTS[selector],ns[role][NAMES[selector]]]
                    actual=[e for e in a.remote.real_entries[before:]if e['function']in NAMES]
                    slot_reports.append(dict(raw_words=report,expected_words=expected,actual_field_call_entries=actual,no_provider_argument=True))
                    assert report==expected,(role,report,expected)
                    assert len(actual)==1 and actual[0]['function']==NAMES[selector],actual
                for j,(name,offset)in enumerate(zip(NAMES,OFFSETS)):
                    for serial,(label,dc,point)in enumerate(component_cases(offset)):
                        before=component_bytes(j,serial);a.remote.write(SCRATCH,before)
                        call(j,dc,point);actual=a.remote.read(SCRATCH,0x300);expected=bytearray(before)
                        if dc:expected[offset:offset+8]=before[point-SCRATCH:point-SCRATCH+8]
                        values.append(dict(kind='component',provider=name,label=label,data=actual.hex()))
                        assert actual==expected,(role,name,label)
                # Explicit source-init policy0/1; role2 never passes2.
                M.initialize(a,ns[role],spec,0 if role==0 else 1)
                M.active_gui(a,ns[role],role,spec,out,'mapping')
                a.remote.write(M.INPUT,b'Mapping parent\0');a.remote.write(M.INPUT+64,b'mledit\0');a.remote.write(M.INPUT+96,b'Mapped selection test\0')
                desc=M.INPUT+256;a.remote.write(desc,M.W(0x08000000,0,M.INPUT,0,0,0,ns[role]['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
                parent,events=a.run(ns[role]['native_gui_CreateMainWindow'],[desc]);assert not events and parent not in(0,0xffffffff)
                window,events=a.run(ns[role]['native_gui_CreateWindowEx'],[M.INPUT+64,M.INPUT+96,0x08002800,0,17,4,8,136,72,parent,0]);assert not events and window not in(0,0xffffffff)
                state=M.U(a.remote,window+112);assert M.U(a.remote,window+116)==ns[role][M.PROC]
                dc,events=a.run(app['mapped_whole_get_client_dc'],[window]);assert not events and dc
                point=M.INPUT+512
                for label,*pairs in GUI_INPUTS:
                    for j,pair in enumerate(pairs):a.remote.write(point,W(*pair));call(j,dc,point)
                    unused,events=a.run(ns[role]['native_gui_SetMapMode'],[dc,1]);assert not events
                    a.remote.write(point+16,W(2,2,24,18))
                    unused,events=a.run(ns[role]['native_gui_SendMessage'],[window,0xb0,dc,point+16]);assert not events
                    unused,events=a.run(ns[role]['native_gui_ReverseScr'],[dc,8,8,16,12]);assert not events
                    values.append(dict(kind='actual-GUI-DC',mapping=label,window=window,state=a.remote.read(state,1216).hex(),DC=a.remote.read(dc,212).hex(),front=a.remote.read(0x3c2580,9600).hex(),shadow=a.remote.read(0x3c0000,9600).hex()))
                unused,events=a.run(ns[role]['native_gui_ReleaseDC'],[dc]);assert not events
                assert a.run(ns[role]['native_gui_DestroyControl'],[window])[0]==1
                assert a.run(ns[role]['native_gui_DestroyMainWindow'],[parent])[0]==1
                a.run(ns[role]['native_gui_MainWindowCleanup'],[parent])
                before_term=a.remote.read(0x231a790,20).hex();a.run(ns[role]['native_gui_TerminateGUI'],[])
                assert M.U(a.remote,0x231a7a0)==0,'real GUI owners remain; never reset heap to hide this'
                lifecycle.append(dict(role=role,initialization_policy=0 if role==0 else 1,raw_heap_before_TerminateGUI=before_term,raw_heap_after_TerminateGUI=a.remote.read(0x231a790,20).hex(),real_heap_owner_count_after=0))
                assert len(values)==24 and len(slot_reports)==36
                entries.append(dict(collections.Counter(e['function']for e in a.remote.real_entries)))
        finally:
            with gzip.open(out/'raw24-threeway.json.gz','wt',encoding='utf-8')as stream:json.dump(all_values,stream)
            (out/'raw-field-call-reports.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
            (out/'real-GUI-heap-lifecycle.json').write_text(json.dumps(lifecycle,indent=2)+'\n',encoding='utf-8')
            for role,a in enumerate(adapters):
                with gzip.open(out/f'packed-observations-{role}.json.gz','wt',encoding='utf-8')as stream:
                    json.dump(dict(retired=a.remote.retired,active=a.remote.active,DMA=a.remote.dmas,safety=a.remote.safety_entries,raw_normalizations=a.remote.raw_normalizations),stream)
            for a in reversed(adapters):M.stop_observer(a)
            for remote,before in reversed(extra):remote.write(SCRATCH,before);assert remote.read(SCRATCH,0x300)==before
    assert len(all_values)==3 and all_values[0]==all_values[1]==all_values[2],'strict24 DC/state/pixel differences retained'
    return dict(result='PASS_REAL_TABLE_MAPPED4_24_INPUTS_WHOLE_IMAGES_SCOPED',cases_per_role=24,actual_API_field_invocations_per_role=36,
        raw_field_reports_preserved=True,actual_entry_counts=entries,real_GUI_heap_cleanup=lifecycle,heap_or_scratch_masks_added=False,
        ROM_or_C_module_written=False,physical_device=False,complete_global_raw_state_equality_claimed=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group();mode.add_argument('--check-only',action='store_true');mode.add_argument('--execute',action='store_true',help='Separate future VM gate; never selected by check-only/default')
    parser.add_argument('--out',default='mapping-whole-check-r1');parser.add_argument('--old-evidence',type=Path,help='optional original private archive cross-check; default uses the exact source recipe fixture')
    parser.add_argument('--main',type=Path);parser.add_argument('--moved',type=Path)
    args=parser.parse_args()
    if args.old_evidence is not None:assert args.old_evidence.is_file(),'explicit frozen MappedDC4 archive not found'
    out=(F/'build/mapping-whole-proof'/args.out).resolve();assert out.is_relative_to((F/'build').resolve());out.mkdir(parents=True,exist_ok=False)
    cfg,sdk,profile,spec,images,modules=configuration(args)
    watched=[*sorted((F/'src').rglob('*.c')),*sorted((F/'src').rglob('*.h')),profile,*images,F/'tools/test_dictionary_selector_actual.py',F/'tools/test_multiedit_lifecycle_actual.py']
    if args.old_evidence is None:watched.append(REFERENCE_RECIPE)
    before={str(p):sha(p)for p in watched}
    for p in (Path(__file__),F/'tools/mapping_whole_actual_probe.py'):ast.parse(p.read_text(encoding='utf-8'))
    certificate=input_certificate(args.old_evidence);(out/'input-reuse-certificate.json').write_text(json.dumps(certificate,indent=2)+'\n',encoding='utf-8')
    payload,app,application=compile_probe(out/'application',F,cfg.TOOLCHAIN,sdk)
    application['ELF_path']=str(out/'application/application.elf')
    slots=static_slots(images,modules,spec);code=static_load_store_proof(images,modules,spec,application)
    report=dict(result='PASS_CHECK_ONLY_GENUINE_SDK_PAYLOAD_AND_FIXED_TABLE_INPUTS_NOT_RUNTIME',inputs=certificate,
        genuine_SDK_application=application,whole_image_fixed_slots=slots,actual_load_before_store=code,
        source_initialization_policies=[0,1,1],readonly_whole_image_owner='test_dictionary_selector_actual.WholeImages',
        no_child_C_module_link_or_load=True,provider_pointer_consumer_argument=False,new_heap_or_scratch_masks=False,
        VM_started=False,actual_whole_image_API_runtime_verified=False,physical_device=False,tool_sha256=sha(__file__),
        new_probe_source_sha256=sha(F/'tools/mapping_whole_actual_probe.py'),new_application_source_sha256=sha(F/'tools/fixtures/mapping_whole_sdk_application.c'),
        scope='Prepared24-case actual GUI/DC test. This invocation only syntax/type/SDK application compile+link and read-only payload/fixed-image-slot analysis; no VM or whole firmware build.')
    if args.execute:
        import test_dictionary_selector_actual as U
        from test_dictionary_apps_actual import full_image_identity
        from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
        from guest_cleanup import cleanup_resources,finish_cleanup
        ns=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})})for m in modules[1:]]]
        ns=[expand_provider_aliases(spec,n)for n in ns];gs=[];owner=None
        try:
            for role,image in enumerate(images):gs.append(U.D.OracleGuest(image,out,('factory','main','moved')[role],qemu_args=(*U.REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/f'IRQ-{role}.log'))))
            (out/'whole-images-before.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=True),indent=2)+'\n')
            owner=U.WholeImages(gs,images,modules,ns,spec);(out/'readonly-ownership-before.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
            report['runtime']=exercise(gs,ns,modules,images,spec,out,payload,app,certificate)
            (out/'readonly-ownership-after.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
            (out/'whole-images-after.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=False),indent=2)+'\n')
        finally:finish_cleanup(cleanup_resources(ownership=owner,guests=gs),sys.exc_info()[1])
        assert all((out/f'IRQ-{i}.log').read_bytes()==b''for i in range(3))
        report.update(result=report['runtime']['result'],VM_started=True,actual_whole_image_API_runtime_verified=True)
    assert before=={str(p):sha(p)for p in watched},'frozen production/test inputs changed'
    report['frozen_input_hashes_unchanged']=before
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(result=report['result'],cases=24,payload_bytes=len(payload),fixed_slot_words_checked=12,VM_started=report['VM_started'],out=str(out))))
if __name__=='__main__':main()
