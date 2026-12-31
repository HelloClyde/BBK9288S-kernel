"""Observe actual callback cells and two typed indirect calls on the candidate."""
from legacy_sources import flat_sources
from pathlib import Path
import argparse,hashlib,json,struct,subprocess
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import OracleGuest
from c33_assembly import symbols
from c33_link_relocations import repair
from native_flow import Image
from build_system_c import validated_ROM_pointer_slots
import gzip

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def ordinary_selectors(spec):return [*spec.get('ROM_dictionary_API_slots',[]),*spec.get('ROM_audio_API_slots',[]),*spec.get('ROM_provider_slots',[]),*spec.get('ROM_font_operation_slots',[]),*spec.get('ROM_font_lifecycle_slots',[]),*spec.get('ROM_gui_lifecycle_slots',[]),*spec.get('ROM_gui_event_slots',[])]

def runtime_inventory(spec,metadata,receipt,slots):
    """Separate normal CALL cells, initialized RAM fields and IRQ-only words."""
    assert receipt['ROM_pointer_slots_validated']==len(slots),'typed position receipt differs'
    normal={at:row for at,row in slots.items()if 'provider'in row}
    vectors={at:row for at,row in slots.items()if 'interrupt_provider'in row}
    courses={at:row for at,row in slots.items()if 'course_app_provider'in row}
    builtins={at:row for at,row in slots.items()if 'builtin_app_provider'in row}
    dictionary={at:row for at,row in slots.items()if 'dictionary_method_provider'in row}
    counts={at:row for at,row in slots.items()if 'dictionary_count_provider'in row}
    configures={at:row for at,row in slots.items()if 'dictionary_configure_provider'in row}
    classifiers={at:row for at,row in slots.items()if 'dictionary_classify_provider'in row}
    assert len(set(courses)|set(normal)|set(vectors)|set(builtins)|set(dictionary)|set(counts)|set(configures)|set(classifiers))==len(courses)+len(normal)+len(vectors)+len(builtins)+len(dictionary)+len(counts)+len(configures)+len(classifiers),'typed pointer classifications overlap'
    for key,actual in [('ROM_provider_slots',normal),('ROM_interrupt_vector_slots',vectors),('ROM_builtin_app_slots',builtins)]:
        selections=ordinary_selectors(spec)if key=='ROM_provider_slots'else ([*spec.get('ROM_interrupt_vector_slots',[]),*spec.get('ROM_input_interrupt_vector_slots',[]),*spec.get('ROM_uart_interrupt_vector_slots',[]),*spec.get('ROM_timer_interrupt_vector_slots',[]),*spec.get('ROM_fault_vector_slots',[])]if key=='ROM_interrupt_vector_slots'else spec.get(key,[]))
        selected={int(row['address'],16):row for row in selections}
        assert len(selected)==len(selections)and set(selected)==set(actual),'selector inventory differs'
        for at,row in selected.items():
            provider=actual[at].get('provider',actual[at].get('interrupt_provider',actual[at].get('builtin_app_provider')))
            assert row['provider']==provider and row['original_target']==actual[at]['original_target'],'selector identity differs'
            if key=='ROM_builtin_app_slots':
                assert row['registry_index']==actual[at]['registry_index']and row['original_symbol']==actual[at]['original_symbol'],'builtin registry identity differs'
    assert receipt['typed_ROM_callback_slots']==len(normal),'ordinary callback count differs'
    assert receipt.get('typed_ROM_interrupt_vector_slots',0)==len(vectors),'IRQ vector count differs'
    assert receipt.get('typed_ROM_builtin_app_slots',0)==len(builtins),'builtin AppEntry count differs'
    selected_courses={int(row['address'],16):row for row in spec.get('ROM_course_app_slots',[])}
    assert len(selected_courses)==len(spec.get('ROM_course_app_slots',[])) and set(selected_courses)==set(courses)
    assert receipt.get('typed_ROM_course_app_slots',0)==len(courses)
    course_records=[]
    for at,row in sorted(courses.items()):
        field=selected_courses[at]
        name=row['course_app_provider']
        assert name==field['provider'] and row['attr']==field['attr'] in (2,3)
        assert field['original_target']==row['original_target'] and field['registry_index']==row['registry_index']
        assert row['PFUN_C_signature']=={'return':'int','parameters':['int'],'variadic':False,'unspecified_parameters':False}
        course_records.append(dict(ROM=hex(at),provider=name,target=metadata['symbols'][name],attr=row['attr'],
                                   registry_index=row['registry_index'],entry_invoked_by_this_tool=False))
    selected_dictionary={int(row['address'],16):row for row in spec.get('ROM_dictionary_method_slots',[])}
    assert set(selected_dictionary)==set(dictionary),'dictionary method positions differ'
    assert receipt.get('typed_dictionary_method_slots',0)==len(dictionary),'dictionary method count differs'
    for at,row in selected_dictionary.items():
        assert row['provider']==dictionary[at]['dictionary_method_provider']and row['original_target']==dictionary[at]['original_target'],'dictionary method identity differs'
    selected_count={int(row['address'],16):row for row in spec.get('ROM_dictionary_count_method_slots',[])}
    assert len(selected_count)==len(spec.get('ROM_dictionary_count_method_slots',[]))and set(selected_count)==set(counts),'Count method positions differ'
    assert receipt.get('typed_dictionary_count_method_slots',0)==len(counts),'Count method count differs'
    for at,row in selected_count.items():
        assert row['provider']==counts[at]['dictionary_count_provider']and row['original_target']==counts[at]['original_target'],'Count method identity differs'
        assert counts[at]['C_signature']=={'return':'void','parameters':['unsigned int *'],'variadic':False,'unspecified_parameters':False},'Count is not Open callback type'
    selected_configure={int(row['address'],16):row for row in spec.get('ROM_dictionary_configure_method_slots',[])}
    assert len(selected_configure)==len(spec.get('ROM_dictionary_configure_method_slots',[]))and set(selected_configure)==set(configures),'Configure positions differ'
    assert receipt.get('typed_dictionary_configure_method_slots',0)==len(configures),'Configure count differs'
    for at,row in selected_configure.items():
        assert row['provider']==configures[at]['dictionary_configure_provider']and row['original_target']==configures[at]['original_target'],'Configure identity differs'
        assert configures[at]['C_signature']=={'return':'void','parameters':['unsigned int','unsigned char *'],'variadic':False,'unspecified_parameters':False},'Configure differs from byte-output contract'
    selected_classify={int(row['address'],16):row for row in spec.get('ROM_dictionary_classify_method_slots',[])}
    assert len(selected_classify)==len(spec.get('ROM_dictionary_classify_method_slots',[]))and set(selected_classify)==set(classifiers),'Classify positions differ'
    assert receipt.get('typed_dictionary_classify_method_slots',0)==len(classifiers),'Classify count differs'
    for at,row in selected_classify.items():
        assert row['provider']==classifiers[at]['dictionary_classify_provider']and row['original_target']==classifiers[at]['original_target'],'Classify identity differs'
        assert classifiers[at]['C_signature']=={'return':'void','parameters':['unsigned int *'],'variadic':False,'unspecified_parameters':False},'Classify word-output type differs'
    provenance={int(row['address'],16):row for row in receipt['ROM_pointer_provenance']}
    assert len(provenance)==len(receipt['ROM_pointer_provenance']),'duplicate observed provenance'
    recovered={int(f['start'],16)for f in spec['functions']}
    assert set(provenance)=={at for at,row in slots.items()if int(row['original_target'],16)in recovered},'actual relocated positions differ'
    for at,row in provenance.items():assert {key:row[key]for key in slots[at]}==slots[at],'actual provenance differs'
    callbacks=[];initialized=[];interrupts=[];apps=[]
    for at,row in sorted(normal.items()):
        name=row['provider'];target=int(metadata['symbols'][name],16)
        callbacks.append({'ROM':hex(at),'provider':name,'target':hex(target)})
        proof=row['native_consumer_proof']
        if 'initialized_RAM_address'in proof:
            ram=int(proof['initialized_RAM_address'],16)
            selector=next(r for r in ordinary_selectors(spec)if int(r['address'],16)==at)
            assert int(selector['initialized_RAM_address'],16)==ram,'initialized RAM selector differs'
            initialized.append({'ROM':hex(at),'RAM':hex(ram),'provider':name,'target':hex(target)})
    assert len({row['RAM']for row in initialized})==len(initialized),'duplicate initialized RAM field'
    assert len(initialized)==sum('initialized_RAM_address'in row for row in ordinary_selectors(spec)),'initialized RAM inventory differs'
    for at,row in sorted(vectors.items()):
        assert row['ordinary_CALL_ABI']is False,'IRQ vector cannot be treated as a CALL callback'
        name=row['interrupt_provider'];target=int(metadata['symbols'][name],16)
        interrupts.append({'ROM':hex(at),'interrupt_provider':name,'target':hex(target),'vector_number':row['vector_number'],
            'hardware_role':row['hardware_role'],'ordinary_CALL_ABI':False,'entry_invoked_by_this_tool':False})
    for at,row in sorted(builtins.items()):
        name=row['builtin_app_provider'];target=int(metadata['symbols'][name],16)
        alias=row['original_symbol']
        assert alias in metadata['symbols']and int(metadata['symbols'][alias],16)==target,'builtin alias differs from actual C target'
        assert row['PFUN_C_signature']=={'return':'int','parameters':['int'],'variadic':False,'unspecified_parameters':False},'builtin PFUN signature differs'
        apps.append({'ROM':hex(at),'provider':name,'target':hex(target),'original_symbol':alias,
            'registry_index':row['registry_index'],'PFUN_C_signature':row['PFUN_C_signature'],'entry_invoked_by_this_tool':False})
    methods=[dict(ROM=hex(at),provider=row['dictionary_method_provider'],target=metadata['symbols'][row['dictionary_method_provider']],
        C_signature=row['C_signature'],entry_invoked_by_this_tool=False)for at,row in sorted(dictionary.items())]
    count_methods=[dict(ROM=hex(at),provider=row['dictionary_count_provider'],target=metadata['symbols'][row['dictionary_count_provider']],
        C_signature=row['C_signature'],entry_invoked_by_this_tool=False)for at,row in sorted(counts.items())]
    configure_methods=[dict(ROM=hex(at),provider=row['dictionary_configure_provider'],target=metadata['symbols'][row['dictionary_configure_provider']],C_signature=row['C_signature'],entry_invoked_by_this_tool=False)for at,row in sorted(configures.items())]
    classify_methods=[dict(ROM=hex(at),provider=row['dictionary_classify_provider'],target=metadata['symbols'][row['dictionary_classify_provider']],C_signature=row['C_signature'],entry_invoked_by_this_tool=False)for at,row in sorted(classifiers.items())]
    return {'dictionary_classify_methods':classify_methods,'dictionary_configure_methods':configure_methods,'dictionary_count_methods':count_methods,'ordinary_callbacks':callbacks,'initialized_RAM_fields':initialized,'IRQ_vectors':interrupts,
        'course_app_entries':course_records,'builtin_app_entries':apps,'dictionary_methods':methods,'typed_positions':len(slots)}
def invoke_real(guest,entry,tracked):
    remote=guest.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
    before[15]=0;before[16]=entry;before[17]=0;before[18]=STACK
    remote.write(STACK,struct.pack('<I',STOP));remote.setregs(before)
    for pc in tracked:assert remote.command(f'Z0,{pc:x},2')=='OK'
    hits=[]
    try:
        while True:
            assert remote.command('c').startswith(('T05','S05'))
            after=remote.regs();pc=after[16]
            if pc==STOP:break
            assert pc in tracked,('unexpected callback/original guard',hex(pc))
            hits.append(hex(pc));assert remote.command(f'z0,{pc:x},2')=='OK'
            assert remote.command('s').startswith(('T05','S05'))
            assert remote.regs()[16]!=pc,'real callback entry instruction must execute'
            assert remote.command(f'Z0,{pc:x},2')=='OK'
        assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4
        return after[4],hits
    finally:
        for pc in tracked:assert remote.command(f'z0,{pc:x},2')=='OK'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/kernel-system-C.bin')
    parser.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/typed-callback-runtime');args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=read(profile);metadata=read(args.kernel.with_suffix('.json'))
    assert sha(args.kernel)==metadata['output_sha256']
    receipt=read(args.kernel.parent/'system-C-build-validation.json');module=read(args.kernel.parent/'C/C-probe.json')
    assert receipt['result']=='PASS'and receipt['output_sha256']==sha(args.kernel)
    assert receipt['C_profile_sha256']==sha(profile)==module['profile_sha256']
    assert receipt['input_sha256']==spec['source_sha256']==sha(config.SOURCE)
    assert sha(args.kernel.parent/'C/C-probe.bin')==module['sha256']
    assert len(spec['functions'])==receipt['C_functions_linked']==len(module['symbols'])
    for name,at in module['symbols'].items():assert metadata['symbols'][name]==at
    with gzip.open(args.kernel.parent/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
    body=config.SOURCE.read_bytes()[64:];memory=Image(body,0x2000000,0x2000e54,0x2099016,op)
    api=read(ROOT/'firmware-rebuild/profiles/subsystems-9288s.json')
    slots=validated_ROM_pointer_slots(body,0x2000000,spec,api,memory)
    inventory=runtime_inventory(spec,metadata,receipt,slots)
    import prefix_hardware as early
    prefix_types=None
    if early.active(spec):
        import prefix_storage as fixed_data
        prefix_storage_proof=fixed_data.validate(args.kernel.parent/'system-C.elf',args.kernel.read_bytes()[64:],body,spec)
        early.require(prefix_storage_proof==receipt['fixed_prefix_storage'],'prefix storage')
        early.require(sha(flat_sources(ROOT/'firmware-rebuild/src')/fixed_data.SOURCE)==receipt['C_data_sources_sha256'][fixed_data.SOURCE],'prefix storage source')
        prefix_types=early.types(flat_sources(ROOT/'firmware-rebuild/src'),out/'prefix-types')
        block,entries=early.inspect(args.kernel.parent/'system-C.elf')
        early.require((block,entries)==early.inspect(args.kernel.parent/'C/C-probe.elf'),'typed ELF')
        early.require(block==args.kernel.read_bytes()[64+early.FIRST-early.BASE:64+early.LAST-early.BASE],'typed ROM')
        early.require(receipt['fixed_ROM_prefix']['types']==prefix_types and module['fixed_ROM_prefix']==entries,'typed contract')
        for n,row in early.REGIONS.items():
            early.require(int(metadata['symbols'][n],0)==row[0],'typed entry')

    tc=config.TOOLCHAIN;source=ROOT/'firmware-rebuild/tests/fixtures/typed_callback_probe.c'
    obj=out/'probe.o';elf=out/'probe.elf';binary=out/'probe.bin';script=out/'probe.ld'
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
        '-I',str(flat_sources(ROOT/'firmware-rebuild/src')),'-c',str(source),'-o',str(obj)],check=True)
    script.write_text('ENTRY(probe_initialized_GAL_callback)\nSECTIONS { . = 0x027c0000; .probe : { *(.probe*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
    subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    found=symbols(elf,tc/'llvm-readelf.exe');guest=OracleGuest(args.kernel,out,'candidate')
    try:
        r=guest.remote
        for row in inventory['ordinary_callbacks']+inventory['IRQ_vectors']+inventory['course_app_entries']+inventory['builtin_app_entries']+inventory['dictionary_methods']+inventory['dictionary_count_methods']+inventory['dictionary_configure_methods']+inventory['dictionary_classify_methods']:
            assert int.from_bytes(r.read(int(row['ROM'],16),4),'little')==int(row['target'],16),'actual candidate ROM pointer differs'
        from initialized_data_state import run_initialized_data
        from oracle_provider_aliases import selected_C_provider_symbols,expand_provider_aliases
        data_lookup=expand_provider_aliases(spec,selected_C_provider_symbols(spec,{**module['symbols'],**module.get('C_support',{}),**module.get('CPU_labels',{})}))
        init=data_lookup['native_runtime_initialize_data']
        run_initialized_data(guest,data_lookup,spec,module,1)
        initialized=[]
        for row in inventory['initialized_RAM_fields']:
            at=int(row['RAM'],16);assert int.from_bytes(r.read(at,4),'little')==int(row['target'],16),'actual initialized callback field differs'
            initialized.append(row)
        r.write(0x27c0000,binary.read_bytes())
        old_guards=[0x2019252,0x20857c2]
        for at in old_guards:assert r.command(f'Z0,{at:x},2')=='OK'
        arena=bytes([0xa5])*168;r.write(0x27d0000,arena)
        gal=int(metadata['symbols']['native_gui_gal_DisableClipping'],16)
        value,hits=invoke_real(guest,found['probe_initialized_GAL_callback'],{gal})
        expected=bytearray(arena);expected[40:44]=bytes(4)
        assert value==0 and r.read(0x27d0000,168)==expected and hits==[hex(gal)]
        base=0x2308b00;state=bytearray([0xa5])*0x10b00
        state[0x2318dcc+32-base]=1;state[0x2308c35-base]=3;r.write(base,state)
        usb=int(metadata['symbols']['native_usb_bot_wait_csw'],16)
        usb_value,usb_hits=invoke_real(guest,found['probe_ROM_USB_callback'],{usb})
        state[0x2318dcc+32-base]=0;state[0x2308c35-base]=0
        assert usb_value==0 and r.read(base,len(state))==state and usb_hits==[hex(usb)]
        for at in old_guards:assert r.command(f'z0,{at:x},2')=='OK'
        result={'result':'PASS_TYPED_CALLBACK_STORAGE_AND_SELECTED_REAL_INDIRECT_CALLS','kernel_sha256':sha(args.kernel),
            'profile_sha256':sha(profile),'C_module_sha256':module['sha256'],'C_module_bytes':module['bytes'],
            'build_receipt_sha256':sha(args.kernel.parent/'system-C-build-validation.json'),
            'ordinary_callback_catalog_sha256':sorted({row['catalog_sha256']for row in slots.values()if 'provider'in row}),
            'IRQ_vector_catalog_sha256':sorted({row['catalog_sha256']for row in slots.values()if 'interrupt_provider'in row}),
            'runtime_tool_sha256':sha(Path(__file__)),
            'C_functions_linked':receipt['C_functions_linked'],'ROM_pointer_positions_validated':inventory['typed_positions'],
            'ROM_slots_read':len(inventory['ordinary_callbacks']),'ordinary_ROM_callback_slots_verified':inventory['ordinary_callbacks'],
            'ROM_interrupt_vector_slots_read':len(inventory['IRQ_vectors']),'IRQ_ROM_vector_slots_verified':inventory['IRQ_vectors'],
            'ROM_course_AppEntry_slots_read':len(inventory['course_app_entries']),'course_AppEntry_slots_verified':inventory['course_app_entries'],
            'ROM_builtin_AppEntry_slots_read':len(inventory['builtin_app_entries']),'builtin_AppEntry_slots_verified':inventory['builtin_app_entries'],
            'ROM_dictionary_classify_method_slots_read':len(inventory['dictionary_classify_methods']),'dictionary_Classify_method_slots_verified':inventory['dictionary_classify_methods'],
            'ROM_dictionary_configure_method_slots_read':len(inventory['dictionary_configure_methods']),'dictionary_Configure_method_slots_verified':inventory['dictionary_configure_methods'],
            'ROM_dictionary_count_method_slots_read':len(inventory['dictionary_count_methods']),'dictionary_Count_method_slots_verified':inventory['dictionary_count_methods'],
            'actual_initializer_executed':hex(init),'RAM_slots_verified':initialized,'RAM_slot_count':len(initialized),
            'RAM_slots_expected':sum('initialized_RAM_address'in row for row in ordinary_selectors(spec)),
            'real_indirect_C_entries_observed':[hex(gal),hex(usb)],'real_indirect_callback_cases':2,'real_indirect_callback_invocations':2,
            'all_callbacks_executed_claimed':False,'all_typed_slots_dynamically_executed_claimed':False,
            'IRQ_entries_invoked_by_this_tool':0,'hardware_interrupt_arbitration_tested':False,
            'coverage':'All selected ordinary ROM callback words, separate IRQ vector words and AppEntry PFUN fields read from the actual candidate; actual native initializer and all selected initialized callback RAM fields verified. Only GAL DisableClipping and USB BOT wait-CSW are called indirectly and execute full C bodies. IRQ and AppEntry entries are not invoked by this tool.',
            'old_entries_guarded':list(map(hex,old_guards)),'test_C_source_sha256':sha(source),'test_probe_part_of_firmware':False,
            'C_entry_instruction_single_stepped_before_full_body':True,'callback_return_stubs':False,'NAND_opened':False,'physical_device':False}
        if prefix_types:result['fixed_ROM_prefix_types']=prefix_types
        if prefix_types:result['fixed_prefix_storage']=prefix_storage_proof
        (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:v for k,v in result.items()if k!='RAM_slots_verified'},indent=2))
    finally:
        guest.close();(out/'terminal.json').write_text('{"all_private_guests_terminated":true,"guest_count":1}\n')

if __name__=='__main__':main()
