"""Audit original ROS coverage and the actual linked kernel's C providers.

Read-only analysis of the pinned factory input, profiles, generated opcode
map, and linked image/metadata/receipt. No QEMU, NAND or device is opened.
Static references do not prove dynamic RETI contexts or whole-system C.
"""
from pathlib import Path
import argparse,collections,gzip,json,struct
from test_c_recovery import ROOT,config
from native_flow import Image
from build_system_c import immediate_value
from c33_assembly import sha

BASE=0x2000000
CORE_START=0x209252a;CORE_END=0x2095212
CODE_START=0x2000e54;CODE_END=0x2099016
C_START=0x2396000;C_END=0x2400000
SOURCE_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
GAP_START=0x2094e9a;GAP_END=0x2094ea6
# These are shared CPU paths, not omitted business function entries. Their
# replacements have separate scheduler/IRQ CPU-boundary and dynamic tests.
SHARED={
    (0x2094ebc,0x2094f32):'scheduler deferred RETI; native_ros_schedule CPU boundary',
    (0x2094f5e,0x20950b6):'IRQ/timer common exit; native_ros_irq_finish CPU support',
    (0x20950b0,0x2094f64):'IRQ/timer common exit; native_ros_irq_finish CPU support',
}

def require(condition,message):
    if not condition:raise ValueError(message)

def word(body,address):
    offset=address-BASE
    require(0<=offset<=len(body)-4,'word outside image: '+hex(address))
    return struct.unpack_from('<I',body,offset)[0]

def dump(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')

def audit_API_slots(original,candidate,spec,sub,symbols,kernel):
    from typed_api_adapters import validated_API_adapter_slots
    adapters=validated_API_adapter_slots(original,BASE,spec,sub)
    seen_adapters=set()
    all_functions={int(f['start'],16):f for f in spec['functions']}
    provider_slots=[];ros_slots=[];ros_tables=[t for t in sub['api_tables']if t['id']=='ros']
    require(len(ros_tables)==1,'ROS API table is missing or duplicated')
    ros_table=ros_tables[0]
    require(int(ros_table['address'],16)==0x2000a7c and ros_table['count']==57 and len(ros_table['entries'])==57,
        'unexpected ROS export-table layout')
    for table in sub['api_tables']:
        table_at=int(table['address'],16)
        for index,entry in enumerate(table['entries']):
            offset=int(entry['offset'],16);address=table_at+offset;old=int(entry['address'],16)
            require(word(original,address)==old,'subsystem table differs from pinned factory input: '+hex(address))
            f=all_functions.get(old)
            if table['id']=='ros':
                require(offset==index*4,'non-contiguous ROS export slots')
                require(f is not None and CORE_START<=old<CORE_END,'ROS export lacks recovered C provider: '+entry['symbol'])
            if f is None:continue
            owner=f['name'];selection=adapters.get(address)
            name=selection['provider']if selection else owner
            if selection:
                seen_adapters.add(address)
                require(selection['owning_provider']==owner and selection['original_symbol']==entry['symbol'],
                    'SDK adapter differs from the exact table owner/symbol')
            expected=symbols.get(name,0);actual=word(candidate,address)
            proof=None
            if not C_START<=expected<C_END:
                from low_provider import check
                proof=check(kernel,candidate,name,expected)
            require(actual==expected and actual!=old,'linked API slot points away from its C provider: '+hex(address))
            require(symbols.get(entry['symbol'])==expected,'metadata API alias points away from C provider: '+entry['symbol'])
            row={'table':table['id'],'index':index,'slot':hex(address),'API_name':entry['name'],
                'API_symbol':entry['symbol'],'provider':name,'original_target':hex(old),'linked_target':hex(actual),
                'expected_C_symbol':hex(expected),'owning_original_provider':owner,
                'ordinary_C_slot_adapter':selection is not None}
            if proof:row['verified_ELF_provider']=proof
            provider_slots.append(row)
            if table['id']=='ros':ros_slots.append(row)
    require(len(ros_slots)==57,'not all 57 ROS slots were verified')
    require(seen_adapters==set(adapters),'not all exact SDK API adapters were inspected')
    return provider_slots,ros_slots,ros_table

def audit(out,kernel,profile,subsystems,opcode_map):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    kernel,profile,subsystems,opcode_map=map(lambda p:Path(p).resolve(),(kernel,profile,subsystems,opcode_map))
    source_sha=sha(config.SOURCE)
    require(source_sha==SOURCE_SHA256,'factory input is not the pinned 9288S image')
    spec=json.loads(profile.read_text(encoding='utf-8'));sub=json.loads(subsystems.read_text(encoding='utf-8'))
    require(spec['source_sha256']==source_sha and sub['source_sha256']==source_sha,'profile factory digest mismatch')
    metadata_path=kernel.with_suffix('.json')
    receipt_path=kernel.parent/'system-C-build-validation.json'
    metadata=json.loads(metadata_path.read_text(encoding='utf-8'));receipt=json.loads(receipt_path.read_text(encoding='utf-8'))
    kernel_sha=sha(kernel)
    require(metadata['output_sha256']==kernel_sha and receipt['output_sha256']==kernel_sha,'stale kernel metadata/build receipt')
    require(receipt['input_sha256']==source_sha and receipt['C_profile_sha256']==sha(profile),'linked kernel has a different factory/profile input')
    require(receipt['C_functions_linked']==len(spec['functions']),'linked C function count does not match profile')
    symbols={name:int(at,16)for name,at in metadata['symbols'].items()}
    original=config.SOURCE.read_bytes()[64:];candidate=kernel.read_bytes()[64:]
    with gzip.open(opcode_map,'rt',encoding='utf-8')as stream:op=json.load(stream)
    require(len(op['entries'])==65536,'incomplete generated opcode map')
    require(all(e['word']==i for i,e in enumerate(op['entries'])),'opcode map order mismatch')
    image=Image(original,BASE,CODE_START,0x209a000,op['entries'])
    image.code_end=CODE_END
    built=Image(candidate,BASE,CODE_START,BASE+len(candidate),op['entries'])
    all_functions={int(f['start'],16):f for f in spec['functions']}
    require(len(all_functions)==len(spec['functions']),'duplicate C provider start address')
    functions=sorted((f for at,f in all_functions.items()if CORE_START<=at<CORE_END),key=lambda f:int(f['start'],16))
    require(functions,'no recovered ROS functions in unified profile')
    intervals=[];cursor=CORE_START;gaps=[]
    for f in functions:
        start,end=int(f['start'],16),int(f['end'],16)
        require(cursor<=start<end<=CORE_END,'overlapping or invalid ROS function range: '+f['name'])
        if cursor<start:gaps.append((cursor,start))
        require(f['name']in symbols and C_START<=symbols[f['name']]<C_END,'ROS provider is missing or points to native code: '+f['name'])
        intervals.append({'start':hex(start),'end':hex(end),'name':f['name'],'source':f['source'],
            'C_symbol':hex(symbols[f['name']]),'cpu_boundary':f.get('cpu_boundary')})
        cursor=end
    if cursor<CORE_END:gaps.append((cursor,CORE_END))
    require(gaps==[(GAP_START,GAP_END)],'unclassified ROS ranges: '+str([(hex(a),hex(b))for a,b in gaps]))
    require(any(f['name']=='native_ros_irq_finish'for f in spec.get('cpu_support',[])),
        'shared IRQ/timer exit lacks declared CPU support')
    require(C_START<=symbols.get('native_ros_irq_finish',0)<C_END,'shared IRQ support not linked as C CPU boundary')
    def owner(address):
        return next((f for f in intervals if int(f['start'],16)<=address<int(f['end'],16)),None)
    # Decode the original whole candidate code view using the same conservative
    # instruction model as the linker; do not pretend data-like words are a
    # proven global disassembly. All ROS boundaries are separately checked.
    decoded=[];by_address={};decode_failures=[];address=CODE_START
    while address<CODE_END:
        try:ins=image.decode(address)
        except ValueError as error:
            decode_failures.append({'address':hex(address),'reason':str(error)});address+=2;continue
        decoded.append(ins);by_address[address]=ins;address=ins.end
    for f in intervals:
        address=int(f['start'],16);end=int(f['end'],16)
        while address<end:
            require(address in by_address,'ROS start/interior is not a decoded instruction: '+hex(address))
            address=by_address[address].end
        require(address==end,'ROS end truncates an instruction: '+f['name'])
    references=[];outgoing=[];indirect=[]
    for ins in decoded:
        in_core=CORE_START<=ins.address<CORE_END
        if ins.relative:
            if CORE_START<=ins.target<CORE_END:
                references.append({'address':hex(ins.address),'target':hex(ins.target),'kind':ins.base,'delayed':ins.delayed})
            elif in_core:
                outgoing.append({'address':hex(ins.address),'target':hex(ins.target),'kind':ins.base})
        if in_core and ins.base in ('call','jp')and not ins.relative:
            indirect.append({'address':hex(ins.address),'instruction':ins.text,'EXT':list(ins.ext)})
        immediate=immediate_value(ins)
        if immediate is not None:
            if CORE_START<=immediate<CORE_END:
                references.append({'address':hex(ins.address),'target':hex(immediate),'kind':'code-address-constructor'})
            elif in_core and CODE_START<=immediate<CODE_END:
                outgoing.append({'address':hex(ins.address),'target':hex(immediate),'kind':'code-address-constructor'})
    for offset in range(0,len(original)-3,4):
        target=struct.unpack_from('<I',original,offset)[0];address=BASE+offset
        if CORE_START<=target<CORE_END and not CODE_START<=address<CODE_END:
            references.append({'address':hex(address),'target':hex(target),'kind':'aligned-ROM-pointer'})
    require(not outgoing,'ROS has external direct/code-constructor dependencies; inspect reference details')
    require(not indirect,'unclassified register call/jump inside ROS core')
    from check_moved_ros import moved_calls
    moved=moved_calls(original,candidate,receipt,symbols,all_functions,intervals,built,references,kernel)
    entry_redirects=0;shared=[]
    for ref in references:
        address,target=int(ref['address'],16),int(ref['target'],16)
        dst,src=owner(target),owner(address)
        require(dst is not None,'reference targets uncovered ROS bytes: '+hex(target))
        ref['target_owner']=dst['name'];ref['source_owner']=src['name']if src else None
        ref['target_at_entry']=target==int(dst['start'],16)
        if ref['target_at_entry']:
            ref['classification']='C-function-entry'
            expected=symbols[dst['name']]
            if ref['kind']=='aligned-ROM-pointer':actual=word(candidate,address)
            else:
                actual_site=address
                if address in moved:
                    actual_site,caller=moved[address]
                    ref.update(replaced_caller=caller,linked_call_site=hex(actual_site),
                               proof='same source and target provider, equal direct call count')
                new=built.decode(actual_site)
                if ref['kind']=='code-address-constructor':actual=immediate_value(new)
                else:
                    require(new.relative,'linked reference lost its encoded relative transfer: '+hex(address))
                    actual=new.target
            ref.update(linked_target=hex(actual)if actual is not None else None,expected_C_target=hex(expected))
            require(actual==expected,'linked ROS reference does not target C provider at '+hex(address))
            entry_redirects+=1
        elif src is not None and src['name']==dst['name']:
            ref['classification']='local-original-control'
        else:
            key=(address,target)
            require(key in SHARED,'unknown cross-function interior ROS target: '+hex(address)+' -> '+hex(target))
            ref['classification']='known-shared-CPU-path';ref['explanation']=SHARED[key];shared.append(ref)
    # Inspect every subsystem table, not merely its names or generated source.
    # Any table slot with an existing C provider must stay on that C symbol.
    provider_slots,ros_slots,ros_table=audit_API_slots(original,candidate,spec,sub,symbols,kernel)
    gap_instructions=[];address=GAP_START
    while address<GAP_END:
        ins=image.decode(address);gap_instructions.append({'address':hex(address),'word':hex(ins.word),
            'EXT':list(ins.ext),'instruction':ins.text});address=ins.end
    require([(i['word'],i['EXT'])for i in gap_instructions]==[
        ('0xa404',[]),('0xa405',[]),('0x73f4',[3]),('0xa040',[]),('0xa050',[])],
        'unreferenced CPU sequence changed')
    # This aligned raw scan also covers the candidate instruction view, but
    # reports only the unresolved gap; it is not an unaligned pointer proof.
    raw_gap_pointers=[]
    for offset in range(0,len(original)-3,4):
        value=struct.unpack_from('<I',original,offset)[0]
        if GAP_START<=value<GAP_END:raw_gap_pointers.append({'address':hex(BASE+offset),'target':hex(value)})
    require(not raw_gap_pointers,'aligned data/code word points into unresolved CPU sequence')
    details={'source_sha256':source_sha,'references':references,'outgoing_code_references':outgoing,
        'indirect_call_jump_instructions':indirect,'whole_code_view_decode_failures':decode_failures,
        'known_shared_interior_transfers':shared,'all_existing_C_provider_API_slots':provider_slots}
    detail_path=out/'ROS-core-reference-details.json';dump(detail_path,details)
    report={'result':'PASS','source_sha256':source_sha,'kernel_sha256':kernel_sha,
        'C_profile_sha256':sha(profile),'subsystems_profile_sha256':sha(subsystems),'opcode_map_sha256':sha(opcode_map),
        'metadata_sha256':sha(metadata_path),'build_receipt_sha256':sha(receipt_path),
        'core_start':hex(CORE_START),'core_end':hex(CORE_END),'C_functions_in_core':len(intervals),
        'functions':intervals,'static_reference_counts':dict(collections.Counter(r['kind']for r in references)),
        'static_references':len(references),'entry_references_checked_in_linked_image':entry_redirects,
        'verified_relocated_FS_calls':len(moved),'FS_cache_ROS_calls':sum(0x207cfc6<=p<0x207defe for p in moved),'uncovered_reference_targets':0,'unclassified_cross_function_interior_targets':0,
        'direct_outgoing_or_external_code_constructors':0,'register_call_or_jump_in_core':0,
        'ROS_export_table':hex(int(ros_table['address'],16)),'ROS_export_slots_verified':len(ros_slots),
        'verified_low_API_providers':[row['verified_ELF_provider']for row in provider_slots if 'verified_ELF_provider'in row],
        'ROS_slots':ros_slots,'existing_C_provider_API_slots_verified':len(provider_slots),
        'existing_C_provider_API_slots_rolled_back_to_native':0,
        'unresolved_native_ranges':[{'start':hex(GAP_START),'end':hex(GAP_END),'bytes':GAP_END-GAP_START,
            'classification':'CPU-only sequence without a known incoming static reference; unresolved cleanup candidate',
            'instructions':gap_instructions,'aligned_raw_incoming_pointers':raw_gap_pointers,
            'falls_through_to':hex(GAP_END),'rewritten_or_claimed_necessary':False}],
        'reference_details':detail_path.name,'whole_system_C_complete':False,'all_original_ROS_bytes_eliminated':False,
        'scope':{'description':__doc__,'instruction_view':f'linear native_flow decode {CODE_START:08X}..{CODE_END:08X}; not global code/data proof',
            'immediates':'build_system_c.immediate_value','ROM_pointer_scan':'aligned 32-bit words outside candidate code view; unresolved gap additionally checked across all aligned words',
            'RETI_and_return_targets':'dynamic stack/exception frames and callbacks; require existing runtime ABI tests',
            'dynamic_indirect_targets_fully_proven':False,'race_or_interrupt_nesting_proven':False,
            'runtime_differential_tests_replaced_by_this_audit':False,'NAND_opened':False,'physical_device':False}}
    dump(out/'ROS-core-recovery-audit.json',report)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/ros-core-audit')
    p.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/kernel-system-C.bin')
    p.add_argument('--profile',type=Path,default=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json')
    p.add_argument('--subsystems-profile',type=Path,default=ROOT/'firmware-rebuild/profiles/subsystems-9288s.json')
    p.add_argument('--opcode-map',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz')
    a=p.parse_args();r=audit(a.out,a.kernel,a.profile,a.subsystems_profile,a.opcode_map)
    print(json.dumps({k:v for k,v in r.items()if k not in ('functions','ROS_slots','scope','unresolved_native_ranges')},indent=2))
if __name__=='__main__':main()
