"""Six named assembly modules, guarded switch tables and C export tables.

This remains a fixed-address, zero-change reconstruction. Dynamic callbacks
are preserved as register calls; unresolved edges and unclassified words are
reported. Assembly recovery is not claimed as a complete C decompilation.
"""
from legacy_sources import flat_sources
from pathlib import Path
import argparse,collections,gzip,hashlib,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config
from knl_format import checksum,validate_knl
from c33_assembly import qualify,symbols,sha
from rebuild_native import generate_sources,validate_profile,profile_symbols
from native_flow import Image,recover,encoded_branch
from native_api_registry import generate_for_profile as generate_api_registry

MACROS=r'''.macro NATIVE_REL n, pc, op, target, keep
 .if ((\target)-(\pc)) & 1
  .error "odd native branch"
 .endif
 .if \n == 0
  .if ((\target)-(\pc)) < -256 || ((\target)-(\pc)) > 254
   .error "native short branch overflow"
  .endif
 .endif
 .if \n == 1
  .if ((\target)-(\pc)) < -2097152 || ((\target)-(\pc)) > 2097150
   .error "native extended branch overflow"
  .endif
 .endif
 .if \n == 2
  .short 0xc000 | ((((((\target)-(\pc)) & 0xffffffff) >> 22) << 3) & 0x1fff) | (\keep)
 .endif
 .if \n >= 1
  .short 0xc000 | ((((\target)-(\pc)) >> 9) & 0x1fff)
 .endif
 .short (\op) | ((((\target)-(\pc)) >> 1) & 0xff)
.endm
'''

def write(path,text):path.write_text(text,encoding='utf-8',newline='\n')

def validate_spec(image,profile,spec):
    if spec['source_sha256']!=hashlib.sha256(image).hexdigest():
        raise ValueError('native subsystem source hash mismatch')
    base=int(profile['base'],16);body=image[64:]
    start=int(profile['candidate_instruction_start'],16);end=int(profile['candidate_instruction_end'],16)
    code_end=int(spec['executable_end'],16)
    if code_end&1 or not start<code_end<=end:raise ValueError('invalid executable boundary')
    names=profile_symbols(profile)
    for module in spec['modules'].values():
        for name,text in module['roots'].items():
            address=int(text,16)
            if address&1 or not start<=address<code_end:raise ValueError('root outside executable code')
            if name in names and names[name]!=address:raise ValueError('conflicting API alias')
            names[name]=address
    ranges=[]
    for table in spec['api_tables']:
        address=int(table['address'],16)
        if address&3 or len(table['entries'])!=table['count']:raise ValueError('invalid native API size/alignment')
        if any(a<address+table['count']*4 and address<b for a,b in ranges):raise ValueError('overlapping native API tables')
        ranges.append((address,address+table['count']*4))
        for index,entry in enumerate(table['entries']):
            if int(entry['offset'],16)!=index*4:raise ValueError('native API offset mismatch')
            actual=struct.unpack_from('<I',body,address-base+index*4)[0]
            if actual!=int(entry['address'],16):raise ValueError('native API profile mismatch')
            if actual and names.get(entry['symbol'])!=actual:raise ValueError('native API has no matching named code root')
    return names

def subsystem_layout(profile,spec,body,segments,c_spec=None,labels=None):
    return subsystem_layout_for_size(profile,spec,len(body),segments,c_spec,labels)

def subsystem_layout_for_size(profile,spec,body_size,segments,c_spec=None,labels=None):
    if not isinstance(body_size,int) or body_size<=0:
        raise ValueError('invalid native body size')
    base=int(profile["base"],16);start=int(profile["candidate_instruction_start"],16)
    layout=[f'ENTRY(native_reset)\nSECTIONS {{ . = {base:#x};',
        ' .native_prefix : { *(.native_prefix) }']
    for table in sorted(spec['api_tables'],key=lambda t:int(t['address'],16)):
        layout += [f' ASSERT(. == {int(table["address"],16):#x}, "API start mismatch")',
            f' .native_api_{table["id"]} : {{ *(.native_api_{table["id"]}) }}',
            f' ASSERT(SIZEOF(.native_api_{table["id"]}) == {table["count"]*4}, "API size mismatch")']
    layout += [' .native_prefix_tail : { *(.native_prefix_tail) }',f' ASSERT(. == {start:#x}, "native text start mismatch")']
    for section in segments:
        if section.get('kind')=='c':
            layout += [f' ASSERT(. == {section["start"]:#x}, "C entry address mismatch")',
                f' {section["section"]} : {{ *({section["section"]}) }}',
                f' ASSERT(. <= {section["end"]:#x}, "C implementation exceeds native slot")',
                f' .c_padding_{section["name"]} : {{ . += {section["end"]:#x} - .; }}']
            for alias in labels[section['start']]:
                if alias!=section['name']:layout.append(f' {alias} = {section["name"]};')
            continue
        layout += [f' ASSERT(. == {section["start"]:#x}, "module address mismatch")',
            f' {section["section"]} : {{ *({section["section"]}) }}',
            f' ASSERT(. == {section["end"]:#x}, "module size mismatch")']
    table_address=int(profile['registry']['address'],16);n=len(profile['registry']['records'])
    layout += [' .native_rodata_head : { *(.native_rodata_head) }',
        f' ASSERT(. == {table_address:#x}, "app registry moved")',
        ' .native_apps : { *(.native_apps) }',f' ASSERT(SIZEOF(.native_apps) == {n*344}, "app ABI changed")',
        ' .native_rodata_tail : { *(.native_rodata_tail) }',f' ASSERT(. == {base+body_size:#x}, "native body size mismatch")',
        ' /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) }','}']
    for name,value in spec['globals'].items():layout.append(f'{name} = {value};')
    if c_spec:
        for name,value in c_spec['bindings'].items():layout.append(f'{name} = {value};')
    return layout

def build(out,c_profile=None):
    out=Path(out).resolve()
    if c_profile and out==ROOT/'firmware-rebuild/build/subsystems':
        raise ValueError('C recovery requires a separate output directory')
    profile_path=ROOT/'firmware-rebuild/profiles/9288s-20060802.json'
    spec_path=ROOT/'firmware-rebuild/profiles/subsystems-9288s.json'
    if any(p.resolve().is_relative_to(out)for p in (config.SOURCE,profile_path,spec_path)):
        raise ValueError('build output must not contain an input')
    image=config.SOURCE.read_bytes();body=image[64:]
    profile=json.loads(profile_path.read_text(encoding='utf-8'));validate_profile(image,profile)
    spec=json.loads(spec_path.read_text(encoding='utf-8'))
    names=validate_spec(image,profile,spec);out.mkdir(parents=True,exist_ok=True)
    base=int(profile['base'],16);start=int(profile['candidate_instruction_start'],16);end=int(profile['candidate_instruction_end'],16)
    opcodes=qualify(config.QEMU,config.SOURCE,config.TOOLCHAIN,out)
    memory=Image(body,base,start,end,opcodes['entries'])
    memory.code_end=int(spec.get('executable_end',hex(end)),16);flow=recover(memory,spec)
    replacements={};c_spec=None
    if c_profile:
        c_profile=Path(c_profile).resolve()
        if c_profile.is_relative_to(out):raise ValueError('build output must not contain an input')
        c_spec=json.loads(c_profile.read_text(encoding='utf-8'))
        if c_spec['source_sha256']!=sha(config.SOURCE):raise ValueError('C recovery source mismatch')
        for name,value in c_spec.get('imports',{}).items():
            at=int(value,16)
            if not memory.inside(at)or(name in names and names[name]!=at):raise ValueError('invalid native C import')
            names[name]=at
        for item in c_spec['functions']:
            first,last=int(item['start'],16),int(item['end'],16)
            if names.get(item['name'])!=first or last&1 or not first<last<=memory.code_end:
                raise ValueError('invalid C recovery entry/range')
            if any(first<b and a<last for a,b in replacements):raise ValueError('overlapping C ranges')
            if any(first<a<last for a in names.values()):raise ValueError('C recovery hides another named entry')
            traced=memory.trace(first)
            expected_calls={names[n]for n in item.get('native_calls',[])}
            if set(traced['calls'])!=expected_calls or traced['unresolved']or traced['external_transfers']:
                raise ValueError('C recovery has unverified calls or unresolved transfers')
            if max(i.end for i in traced['instructions'].values())!=last:
                raise ValueError('C recovery boundary disagrees with native return')
            replacements[(first,last)]=item
        for p in flow['procedures'].values():
            for ins in p['instructions'].values():
                if ins.relative and any(a<ins.target<b and not a<=ins.address<b for a,b in replacements):
                    raise ValueError('external branch enters C recovery interior')
    profile['symbols']={name:hex(address)for name,address in names.items()}
    generate_sources(image,profile,opcodes,out)
    labels=collections.defaultdict(list)
    for name,address in names.items():labels[address].append(name)
    references={address:sorted(values,key=lambda n:(n.startswith('native_gui_unknown'),n))[0]for address,values in labels.items()}
    def ref(address):
        if address not in references:references[address]=f'native_loc_{address:08x}'
        return 'REF_'+references[address]
    word_owners=collections.defaultdict(set)
    for address,owners in flow['membership'].items():
        instruction=memory.decode(address)
        for word in range(address,instruction.end,2):word_owners[word].update(owners)
    switch_words={};switches={}
    for procedure in flow['procedures'].values():
        for table in procedure['switch_tables']:
            switches[table['jump']]=table
            owners=flow['membership'].get(table['jump'],set())
            for i,target in enumerate(table['targets']):
                address=table['address']+i*4
                if address in switch_words and switch_words[address]['target']!=target:raise ValueError('overlapping switch entries disagree')
                item=switch_words.setdefault(address,{'target':target,'owners':set()})
                item['owners'].update(owners);ref(target)
    if any(address in word_owners or address+2 in word_owners for address in switch_words):
        raise ValueError('recovered switch data overlaps reachable instructions')
    modules=list(spec['modules'])+['shared','unclassified']
    chunks={module:[]for module in modules};segments=[];counts=collections.Counter();branch_count=0
    current=None;address=start;segment=None
    while address<end:
        replacement=next((item for (first,last),item in replacements.items()if address==first),None)
        if replacement:
            if segment:segment['end']=address
            segments.append({'start':address,'end':int(replacement['end'],16),'owner':'c_recovered',
                'section':'.c_'+replacement['name'],'name':replacement['name'],'kind':'c'})
            address=int(replacement['end'],16);current=None;segment=None;continue
        table_item=switch_words.get(address)
        instruction=None if table_item else memory.decode(address)
        following=address+4 if table_item else instruction.end
        owners=set(table_item['owners'])if table_item else set().union(*(word_owners[a]for a in range(address,following,2)))
        owner=next(iter(owners))if len(owners)==1 else'shared'if owners else'unclassified'
        if owner!=current:
            if segment:segment['end']=address
            section=f'.recovered_{len(segments):04d}';segment={'start':address,'section':section,'owner':owner};segments.append(segment)
            chunks[owner].append(f'.section {section},"ax",@progbits');current=owner
        for alias in labels.get(address,[]):chunks[owner]+=[f'.globl {alias}',f'.type {alias},@function',alias+':']
        if table_item:
            chunks[owner].append(f' .long {ref(table_item["target"])} ; {address:08x}: bounded switch target')
            counts[(owner,'table_bytes')]+=4
        else:
            interior=[a for a in range(address+2,following,2)if a in labels]
            if instruction.relative and owner!='unclassified'and not interior:
                assert encoded_branch(instruction.word,instruction.ext,instruction.pc,instruction.target)==list(struct.unpack_from('<'+str((following-address)//2)+'H',body,address-base))
                chunks[owner].append(f' NATIVE_REL {len(instruction.ext)}, {instruction.pc:#x}, {instruction.word&0xff00:#x}, {ref(instruction.target)}, {(instruction.ext[0]&7)if len(instruction.ext)==2 else 0} ; {address:08x} {instruction.text}')
                branch_count+=1
            else:
                for at in range(address,following,2):
                    if at!=address:
                        for alias in labels.get(at,[]):chunks[owner]+=[f'.globl {alias}',f'.type {alias},@function',alias+':']
                    word=struct.unpack_from('<H',body,at-base)[0];item=opcodes['entries'][word]
                    asm=item['assembly']if item['fallback']is None else f'.short {word:#06x}'
                    chunks[owner].append(f' {asm} ; {at:08x} {item["disassembly"]}')
                    if item['fallback']:counts[(owner,'raw_words')]+=1
            counts[(owner,'instruction_bytes')]+=following-address
        address=following
    if segment:segment['end']=end
    write(out/'flow_macros.inc',MACROS)
    for address in spec['globals'].values():ref(int(address,16))
    include='\n'.join(f'.equ REF_{name}, {address:#x}'for address,name in sorted(references.items()))+'\n'
    write(out/'native_references.inc',include)
    for module in modules:
        write(out/(module+'.s'),'.include "flow_macros.inc"\n.include "native_references.inc"\n'+'\n'.join(chunks[module])+'\n')

    # Recover the complete FS/GUI/ROS pointer tables as C, including unknown
    # GUI names. All entries relocate to real assembly labels, not Hook stubs.
    api_registry=generate_api_registry(spec,out,c_spec,flat_sources(ROOT/'firmware-rebuild/src'))
    write(out/'abi_checks.c','#include "native_subsystems.h"\n')
    write(out/'prefix.s','.section .native_prefix,"a",@progbits\n.long native_reset\n.incbin "original-body.bin", 4, 508\n.long native_api_ros\n.long native_api_gui\n.long native_api_fs\n.incbin "original-body.bin", 524, 160\n')
    # 0x200..208 contain OS/GUI/FS roots; FS starts at +0x2ac.
    assert 4+508+12+160==0x2ac
    ros_end=int(spec['api_tables'][1]['address'],16)+spec['api_tables'][1]['count']*4
    write(out/'prefix_tail.s',f'.section .native_prefix_tail,"a",@progbits\n.incbin "original-body.bin", {ros_end-base}, {start-ros_end}\n')
    layout=subsystem_layout(profile,spec,body,segments,c_spec,labels)
    write(out/'subsystems.ld','\n'.join(layout)+'\n')
    objects=[];tc=config.TOOLCHAIN
    for name in ['prefix','prefix_tail','data','native_registry','native_api_tables','abi_checks']+modules:
        is_c=name in ('native_registry','native_api_tables','abi_checks');source=out/(name+('.c'if is_c else'.s'));obj=out/(name+'.o');objects.append(obj)
        flags=['-O0','-ffreestanding','-fno-builtin','-fno-stack-protector']if is_c else[]
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf',*flags,'-I',str(flat_sources(ROOT/'firmware-rebuild/src')),'-c',str(source),'-o',str(obj)],cwd=out,check=True)
    if c_spec:
        for filename in sorted({i['source']for i in c_spec['functions']}):
            source=flat_sources(ROOT/'firmware-rebuild/src')/filename
            if source.parent!=flat_sources(ROOT/'firmware-rebuild/src'):raise ValueError('C source outside source directory')
            obj=out/(source.stem+'.o');objects.append(obj)
            subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
                '-I',str(source.parent),'-c',str(source),'-o',str(obj)],cwd=out,check=True)
    subprocess.run([str(tc/'ld.lld.exe'),'-T',str(out/'subsystems.ld'),'-Map='+str(out/'subsystems.map'),*map(str,objects),'-o',str(out/'subsystems.elf')],cwd=out,check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(out/'subsystems.elf'),str(out/'subsystems-body.bin')],check=True)
    rebuilt=(out/'subsystems-body.bin').read_bytes()
    if not c_spec and rebuilt!=body:
        at=next((i for i,(a,b)in enumerate(zip(rebuilt,body))if a!=b),min(len(rebuilt),len(body)))
        raise ValueError(f'module rebuild differs at {base+at:#x}')
    if c_spec:
        if len(rebuilt)!=len(body):raise ValueError('C rebuild changed image length')
        changed=[base+i for i,(a,b)in enumerate(zip(body,rebuilt))if a!=b]
        if not changed or any(not any(a<=at<b for a,b in replacements)for at in changed):
            raise ValueError('C rebuild changed bytes outside declared native functions')
    header=bytearray(image[:64]);struct.pack_into('<I',header,20,len(rebuilt));struct.pack_into('<Q',header,24,checksum(rebuilt))
    binary=bytes(header)+rebuilt;validate_knl(binary)
    if not c_spec:assert binary==image
    target=out/'kernel-9288s-subsystems-rebuilt.bin';target.write_bytes(binary)
    linked=symbols(out/'subsystems.elf',tc/'llvm-readelf.exe')
    assert all(linked.get(name)==address for name,address in names.items())
    target.with_suffix('.json').write_text(json.dumps({'output_sha256':sha(target),'symbols':{n:hex(a)for n,a in linked.items()}},indent=2)+'\n',encoding='utf-8',newline='\n')
    statuses={};serialized={}
    for module,entries in flow['module_procedures'].items():
        procedures=[flow['procedures'][a]for a in entries]
        statuses[module]={'label':spec['modules'][module]['label'],'named_roots':len(spec['modules'][module]['roots']),
            'procedures_traced':len(entries),'reachable_instruction_starts':len({a for p in procedures for a in p['instructions']}),
            'indirect_edges':sum(len(p['unresolved'])for p in procedures),
            'candidate_callbacks':len({a for p in procedures for a in p['callback_candidates']}),
            'exclusive_instruction_bytes':counts[(module,'instruction_bytes')],
            'switch_data_bytes':counts[(module,'table_bytes')],'assembly_sha256':sha(out/(module+'.s')),
            'C_implementation_recovered':False,'freely_relocatable':False}
    for address,procedure in flow['procedures'].items():
        serialized[hex(address)]={'names':labels.get(address,[]),'instructions':[hex(a)for a in sorted(procedure['instructions'])],
            'calls':{hex(a):v for a,v in procedure['calls'].items()},'unresolved':procedure['unresolved'],
            'callback_candidates':{hex(a):v for a,v in procedure['callback_candidates'].items()},
            'external_transfers':procedure['external_transfers'],'memory':[hex(a)for a in procedure['memory']],
            'switch_tables':procedure['switch_tables']}
    with gzip.open(out/'procedures.json.gz','wt',encoding='utf-8')as f:json.dump(serialized,f)
    write(out/'switch-tables.json',json.dumps(list(switches.values()),indent=2)+'\n')
    write(out/'module-sections.json',json.dumps(segments,indent=2)+'\n')
    report={'result':'PASS','input_sha256':sha(config.SOURCE),'output_sha256':sha(target),'byte_identical':binary==image,
        'spec_sha256':sha(spec_path),'script_sha256':sha(Path(__file__)),'modules':statuses,
        'independently_assembled_code_objects':modules,'native_API_entries_compiled_from_C':sum(t['count']for t in spec['api_tables']),
        'symbolic_native_branches':branch_count,'guarded_switch_tables':len(switches),'linked_sections':len(segments),
        'shared_instruction_bytes':counts[('shared','instruction_bytes')],
        'unclassified_instruction_view_bytes':counts[('unclassified','instruction_bytes')],
        'new_hooks':0,'new_extension_bytes':0,'physical_device':False,
        'API_function_address_registry':api_registry,
        'scope':'fixed-address modular assembly and typed ABI recovery; indirect edges and unclassified regions remain; not full C decompilation'}
    if c_spec:
        report.update(C_functions_compiled=c_spec['functions'],C_bindings=c_spec['bindings'],
            changed_body_bytes=len(changed),unchanged_outside_C_slots=True,
            C_profile_sha256=sha(c_profile),C_sources_sha256={n:sha(flat_sources(ROOT/'firmware-rebuild/src')/n)for n in sorted({i['source']for i in c_spec['functions']})},
            scope=f'{len(replacements)} original functions replaced in-place by directly linked C; no trampoline or extension; not full C recovery')
    write(out/'subsystems-validation.json',json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    assert sha(config.SOURCE)==spec['source_sha256']
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/subsystems')
    p.add_argument('--c-profile',type=Path);a=p.parse_args()
    if a.c_profile and a.out.resolve()==ROOT/'firmware-rebuild/build/subsystems':
        p.error('use a separate --out for a C recovery experiment')
    report=build(a.out,a.c_profile);print(json.dumps({k:report[k]for k in ('result','output_sha256','byte_identical','native_API_entries_compiled_from_C','symbolic_native_branches','guarded_switch_tables','linked_sections')},indent=2,ensure_ascii=True))

if __name__=='__main__':main()
