"""Link recovered C outside original slots, relocate audited native references.

Old implementation bytes remain as an explicitly reported fallback until all
dynamic references are understood. No entry jump/Hook is installed. Public
API slots retain their addresses and point directly to the linked C symbols.
"""
from pathlib import Path
from fixed_c_data_symbols import verify_elf as verify_fixed_data_elf, verify_layout as verify_fixed_data_layout
from typed_status_callbacks import verify_status_batch_link
from typed_codec_close_status import verify_codec_batch_link
from llvm_response_link import run_linker
import argparse,hashlib,json,re,shutil,struct,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config
from c33_assembly import qualify,symbols,sha
from native_flow import Image,encoded_branch,signed
from native_api_registry import generate_for_profile as generate_api_registry
from rebuild_subsystems import build as native_build
from link_c_module import build as link_C,CPU_body_provider
from knl_format import checksum,validate_knl
from c33_link_relocations import repair
from typed_rom_callbacks import validated_callback_slots,validate_C_callback_contracts,rewrite_ROM_incbin
from typed_font_callbacks import validated_font_operation_slots
from typed_font_lifecycle_callbacks import validated_font_lifecycle_slots
from typed_gui_lifecycle_callbacks import validated_gui_lifecycle_slots
from typed_gui_event_callbacks import validated_gui_event_slots
from typed_usb_vectors import validated_vector_slots,validate_vector_C_types,validate_vector_module
from typed_input_vectors import validated_input_vector_slots,validate_input_vector_C_types,validate_input_vector_module
from typed_api_adapters import validated_API_adapter_slots,validate_API_adapter_C_types
from typed_builtin_apps import validated_builtin_slots,validate_builtin_C_contracts,verify_builtin_C_registry
from typed_dictionary_methods import (validated_dictionary_slots,validate_dictionary_C_types,
    split_dictionary_data_source,dictionary_layout,verify_dictionary_C_table)
from typed_dictionary_configure_methods import (validated_configure_slots,validate_configure_C_types,
    split_configure_data_source,configure_layout,verify_configure_C_table)
from typed_dictionary_count_methods import (validated_count_slots,validate_count_C_types,
    split_count_data_source,count_layout,verify_count_C_table)
from typed_dictionary_classifier import (validated_classify_slots,validate_classify_C_types,
    split_classify_data_source,classify_layout,verify_classify_C_table)
from typed_fs_physical import (physical_profile,validate_physical_original,validate_physical_C_types,
    split_physical_geometry_source,physical_geometry_layout,verify_physical_data_link,all_C_data_sources)

def immediate_value(ins):
    if ins.word&0xff00==0x2200 and (ins.word>>4)&15==15 and ins.ext:
        return (ins.ext[0]<<13)|ins.ext[1]if len(ins.ext)==2 else ins.ext[0]
    if ins.word&0xfc00==0x6c00:
        value=(ins.word>>4)&63
        for i,e in enumerate(reversed(ins.ext)):value|=e<<(6+13*i)
        return signed(value,min(32,6+13*len(ins.ext)))&0xffffffff
    return None

def encode_immediate(ins,value):
    if len(ins.ext)!=2:raise ValueError('relocated code pointer needs two EXT words')
    if ins.word&0xff00==0x2200:
        if value>=1<<26:raise ValueError('13-bit-form code pointer too large')
        return [0xc000|((value>>13)&8191),0xc000|(value&8191),ins.word]
    return [0xc000|((value>>19)&8191),0xc000|((value>>6)&8191),(ins.word&0xfc0f)|((value&63)<<4)]

def validated_ROM_pointer_slots(body,base,spec,api_spec,memory=None):
    """Recognize pointers by pinned table position, never by a matching value."""
    if api_spec['source_sha256']!=spec['source_sha256']:
        raise ValueError('ROM pointer manifests have different original inputs')
    slots={}
    def add(at,expected,kind,evidence,include=True):
        if at&3 or not base<=at<=base+len(body)-4:
            raise ValueError('invalid typed ROM pointer slot')
        if struct.unpack_from('<I',body,at-base)[0]!=expected:
            raise ValueError('typed ROM pointer input mismatch')
        if at in slots:raise ValueError('duplicate typed ROM pointer slot')
        if include:slots[at]={'original_target':hex(expected),'table_kind':kind,'evidence':evidence}
    for table in api_spec['api_tables']:
        if len(table['entries'])!=table['count']:raise ValueError('invalid typed API table length')
        for index,entry in enumerate(table['entries']):
            if int(entry['offset'],16)!=index*4:raise ValueError('invalid typed API offset')
            add(int(table['address'],16)+index*4,int(entry['address'],16),table['id']+'_API',
                f"profiles/subsystems-9288s.json api_tables[{table['id']}].entries[{index}]")
    runtime=spec.get('runtime_table')
    if runtime:
        functions={f['name']:int(f['start'],16)for f in spec['functions']}
        for index,name in enumerate(runtime['entries']):
            add(int(runtime['address'],16)+index*4,functions[name]if name else 0,'CRTL',
                f'profiles/system-c-recovery-9288s.json runtime_table.entries[{index}]',include=name is not None)
    callbacks=validated_callback_slots(body,base,spec,memory)
    font_callbacks=validated_font_operation_slots(body,base,spec,memory)
    lifecycle_callbacks=validated_font_lifecycle_slots(body,base,spec,memory)
    gui_lifecycle_callbacks=validated_gui_lifecycle_slots(body,base,spec,memory)
    if set(callbacks)&set(gui_lifecycle_callbacks)or set(font_callbacks)&set(gui_lifecycle_callbacks)or set(lifecycle_callbacks)&set(gui_lifecycle_callbacks):raise ValueError('GUI lifecycle typed callback overlap')
    callbacks.update(gui_lifecycle_callbacks)
    if set(font_callbacks)&set(lifecycle_callbacks):raise ValueError("font callback catalog overlap")
    font_callbacks.update(lifecycle_callbacks)
    if set(callbacks)&set(font_callbacks):raise ValueError('font and existing callback fields overlap')
    callbacks.update(font_callbacks)
    event_callbacks=validated_gui_event_slots(body,base,spec,memory)
    if set(callbacks)&set(event_callbacks):raise ValueError('GUI event typed callback overlap')
    callbacks.update(event_callbacks)
    for at,row in callbacks.items():
        if at in slots:raise ValueError('typed callback overlaps existing API/CRTL slot')
        slots[at]=row
    vectors=validated_vector_slots(body,base,spec,memory)
    input_vectors=validated_input_vector_slots(body,base,spec,memory)
    if set(vectors)&set(input_vectors):raise ValueError("input/USB interrupt vector overlap")
    vectors.update(input_vectors)
    for at,row in vectors.items():
        if at in slots:raise ValueError('typed interrupt vector overlaps existing pointer slot')
        slots[at]=row
    builtins=validated_builtin_slots(body,base,spec,memory)
    for at,row in builtins.items():
        if at in slots:raise ValueError('typed builtin AppEntry overlaps existing pointer slot')
        slots[at]=row
    dictionary=validated_dictionary_slots(body,base,spec,memory)
    for at,row in dictionary.items():
        if at in slots:raise ValueError('typed dictionary method overlaps existing pointer slot')
        slots[at]=row
    count=validated_count_slots(body,base,spec,memory)
    for at,row in count.items():
        if at in slots:raise ValueError('typed Count method overlaps existing pointer slot')
        slots[at]=row
    configure=validated_configure_slots(body,base,spec,memory)
    for at,row in configure.items():
        if at in slots:raise ValueError("typed Configure method overlaps existing pointer slot")
        slots[at]=row
    classify=validated_classify_slots(body,base,spec,memory)
    for at,row in classify.items():
        if at in slots:raise ValueError('typed Classify method overlaps pointer slot')
        slots[at]=row
    return slots

def classify_ROM_matches(body,base,code_start,code_end,destinations,slots):
    """Return proven slots separately from unclassified, unchanged literals."""
    pointers=[];unclassified=[]
    for offset in range(0,len(body)-3,4):
        value=struct.unpack_from('<I',body,offset)[0];at=base+offset
        if value not in destinations or code_start<=at<code_end:continue
        if at in slots:
            if int(slots[at]['original_target'],16)!=value:raise ValueError('ROM pointer classification mismatch')
            pointers.append({'address':hex(at),**slots[at]})
        else:unclassified.append({'address':hex(at),'original_word':hex(value),'action':'left_unchanged'})
    return pointers,unclassified

def retained_native_declaration(line,alias_map):
    """Rename only actual owned declarations; avoid scanning names per word."""
    if line.startswith('.globl '):name=line[7:]
    elif line.startswith('.type '):name=line[6:].partition(',')[0]
    elif line.endswith(':'):name=line[:-1]
    else:return line
    return line.replace(name,'legacy_'+name)if name in alias_map else line

# Owned footprints of the complete, oracle-verified original soft family.
# Alternate entries/shared RETs still have their full native CFG checked below.
SOFT_LEGACY_RANGES=[
    ('double_sub',0x20980ae,0x20980b4),('double_add',0x20980b4,0x20982bc),
    ('float_sub',0x20982bc,0x20982c2),('float_add',0x20982c2,0x2098426),
    ('double_div',0x2098426,0x2098644),('float_div',0x2098644,0x20987b2),
    ('float_to_double',0x20987b2,0x209888c),
    *[(f'double_compare_wrapper_{i}',0x209888c+12*i,0x209888c+12*(i+1))for i in range(6)],
    ('double_compare_flags',0x20988d4,0x209891a),
    *[(f'float_compare_wrapper_{i}',0x209891a+12*i,0x209891a+12*(i+1))for i in range(6)],
    ('float_compare_flags',0x2098962,0x20989b4),('double_to_int',0x20989b4,0x2098a30),
    ('float_to_int',0x2098a30,0x2098a90),('int_to_double',0x2098a90,0x2098b0c),
    ('int_to_float',0x2098b0c,0x2098b7e),('double_mul',0x2098b7e,0x2098d7e),
    ('float_mul',0x2098d7e,0x2098ec6),('double_neg',0x2098ec6,0x2098ed2),
    ('float_neg',0x2098ed2,0x2098edc),('normalize64',0x2098edc,0x2098f00),
    ('double_to_float',0x2098f00,0x2098f8e)]

class LegacySoftCallRetention:
    """A narrow legacy-closure exception, never a relocated-C call edge."""
    def __init__(self,spec,native,C_memory,sections,module):
        self.native,self.C_memory,self.sections,self.module=native,C_memory,sections,module
        expected={'native_soft_'+n:(a,b)for n,a,b in SOFT_LEGACY_RANGES}
        actual={f['name']:f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')=='soft_register_frame'}
        self.complete=set(actual)==set(expected)and all(
            (int(actual[n]['start'],16),int(actual[n]['end'],16))==bounds and
            actual[n]['cpu_boundary']['body']==n+'_body'and
            actual[n]['cpu_boundary']['body_section']=='.c_body_'+n for n,bounds in expected.items())
        self.by_start={int(f['start'],16):f for f in actual.values()}
        self.flows={};self.audits={}

    def flow(self,entry):
        if entry not in self.flows:self.flows[entry]=self.native.trace(entry)
        flow=self.flows[entry]
        if entry not in flow['instructions']or flow['instructions'][entry]!=self.native.decode(entry):
            raise ValueError('legacy soft entry is not a real native CFG entry')
        return flow

    def audit_C(self,f):
        name=f['name']
        if name in self.audits:return self.audits[name]
        from audit_c_stack import cpu_boundary,soft_body_policy
        entry,size=self.sections['.c_'+name];body,body_size=self.sections['.c_body_'+name]
        if entry!=int(self.module['symbols'][name],16)or body!=int(self.module['C_bodies'][name+'_body'],16):
            raise ValueError('legacy exception C symbols disagree with actual linked sections')
        if not self.C_memory.inside(entry)or not self.C_memory.inside(body):
            raise ValueError('legacy exception C provider points outside actual module')
        bridge=cpu_boundary(self.C_memory,entry,entry+size,'soft_register_frame',body)
        policy=soft_body_policy(self.C_memory,body,body+body_size)
        self.audits[name]={'name':name,'entry':hex(entry),'body':hex(body),'body_end':hex(body+body_size),
            'exact_CPU_bridge':bridge,'closed_C_body_policy':policy,'module_sha256':self.module['sha256']}
        return self.audits[name]

    def retain(self,ins):
        if not self.complete:raise ValueError('legacy short CALL requires the exact complete 31-entry soft family')
        if not ins.relative or ins.base!='call'or ins.delayed or ins.ext or ins.end-ins.address!=2:
            raise ValueError('legacy exception only permits non-delayed no-EXT short CALL')
        owners=[f for f in self.by_start.values()if int(f['start'],16)<=ins.address and ins.end<=int(f['end'],16)]
        if len(owners)!=1:raise ValueError('legacy short CALL source is outside recovered soft owned ranges')
        owner=owners[0];source_entry=int(owner['start'],16);flow=self.flow(source_entry)
        if ins.address not in flow['instructions']:
            raise ValueError('legacy short CALL source byte is not in its owner native CFG')
        if flow['instructions'][ins.address]!=ins or self.native.decode(ins.address)!=ins:
            raise ValueError('legacy short CALL instruction differs from original CFG bytes')
        if not any(int(site['address'],16)==ins.address and site['resolution']=='encoded_relative'
            for site in flow['calls'].get(ins.target,[])):
            raise ValueError('legacy short CALL is not a proven direct native CFG call edge')
        target=self.by_start.get(ins.target)
        if target is None:raise ValueError('legacy short CALL target is not an exact recovered soft entry')
        self.flow(ins.target)
        source_audit=self.audit_C(owner);target_audit=self.audit_C(target)
        try:encoded_branch(ins.word,ins.ext,ins.pc,int(target_audit['entry'],16))
        except ValueError as error:
            if str(error)!='native branch width overflow':raise
        else:raise ValueError('legacy exception is unnecessary for an encodable C target')
        raw=self.native.body[ins.address-self.native.base:ins.end-self.native.base]
        return {'address':hex(ins.address),'original_bytes':raw.hex(),'word':hex(ins.word),'EXT':list(ins.ext),
            'instruction':ins.text,'source_owner':owner['name'],'source_entry':hex(source_entry),
            'original_target':hex(ins.target),'target_owner':target['name'],
            'linked_C_source':source_audit['entry'],'linked_C_target':target_audit['entry'],
            'source_in_actual_native_CFG':True,'target_is_actual_native_entry':True,
            'source_and_target_C_bodies_audited_closed':True,'action':'retain_original_bytes',
            'reason':'legacy-only closed soft-family edge retained for unresolved dynamic references; normal C bodies are closed',
            'counts_as_relocated_C_edge':False}

def legacy_soft_retention(spec,native,C_directory,module,opcodes):
    """Bind the exception to real linked code/ELF extents, not profile claims."""
    listing=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(C_directory/'C-probe.elf')],text=True)
    sections={}
    for line in listing.splitlines():
        match=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if match:sections[match[1]]=(int(match[2],16),int(match[3],16))
    raw=(C_directory/'C-probe.bin').read_bytes();base=int(module['address'],16)
    if sha(C_directory/'C-probe.bin')!=module['sha256']:raise ValueError('legacy exception module hash mismatch')
    return LegacySoftCallRetention(spec,native,Image(raw,base,base,base+len(raw),opcodes),sections,module)

def build(out,profile=None,c_address=0x2396000):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    if config.SOURCE.resolve().is_relative_to(out):raise ValueError('output contains original input')
    native=out/'native';native_build(native)
    profile=Path(profile or ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').resolve();spec=json.loads(profile.read_text())
    default_source_root=ROOT/'firmware-rebuild/src'
    source_parents={(default_source_root/f['source']).resolve().parent for f in spec['functions']}
    source_root=next(iter(source_parents))if len(source_parents)==1 else default_source_root
    image=config.SOURCE.read_bytes();body=image[64:];base=0x2000000;old_end=base+len(body)
    # Native data initializer 02004772 copies ROM 0225270C..02268084 to
    # RAM 02380000..02395978. The low static area begins at old ROM end;
    # appended C must live ABOVE all native static RAM, below original heap.
    c=link_C(out/'C',address=c_address,profile=profile,image_link=True)
    destinations={int(f['start'],16):int(c['symbols'][f['name']],16)for f in spec['functions']}
    primaries={int(f['start'],16):f['name']for f in spec['functions']}
    meta=json.loads((native/'kernel-9288s-subsystems-rebuilt.json').read_text());original_names={n:int(a,16)for n,a in meta['symbols'].items()}
    alias_map={n:primaries[a]for n,a in original_names.items()if a in destinations}
    opcodes=qualify(config.QEMU,config.SOURCE,config.TOOLCHAIN,native)
    memory=Image(body,base,0x2000e54,0x209a000,opcodes['entries']);memory.code_end=0x2099016
    changes={};patches=[];address=memory.start;retained_legacy=[]
    legacy=legacy_soft_retention(spec,memory,out/'C',c,opcodes['entries'])
    def note(at,raw,kind,target):
        for i,b in enumerate(raw):changes[at-base+i]=b
        patches.append({'address':hex(at),'bytes':len(raw),'kind':kind,'new_target':hex(target)})
    while address<memory.code_end:
        try:ins=memory.decode(address)
        except ValueError:address+=2;continue
        if ins.relative and ins.target in destinations:
            try:words=encoded_branch(ins.word,ins.ext,ins.pc,destinations[ins.target])
            except ValueError as error:
                if str(error)!='native branch width overflow':raise
                # No widening, trampoline or generic recovered-body skip.
                # Any failed qualification remains a hard build failure.
                try:retained_legacy.append(legacy.retain(ins))
                except ValueError as refusal:
                    raise ValueError(f'native branch width overflow at {ins.address:#x}; legacy exception rejected: {refusal}')from refusal
            else:note(address,struct.pack('<'+'H'*len(words),*words),'relative_transfer',destinations[ins.target])
        else:
            value=immediate_value(ins)
            if value in destinations:
                words=encode_immediate(ins,destinations[value]);note(address,struct.pack('<'+'H'*len(words),*words),'code_address_constructor',destinations[value])
        address=ins.end
    # A word equal to a function address may instead be font/resource data.
    # Only exact API/CRTL or independently catalogued callback slots qualify.
    api_spec=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
    slots=validated_ROM_pointer_slots(body,base,spec,api_spec,memory)
    API_adapters=validated_API_adapter_slots(body,base,spec,api_spec)
    API_adapter_types=validate_API_adapter_C_types(spec,API_adapters,source_root,out/'ROM-API-adapter-C-types')
    for at,row in API_adapters.items():
        if at not in slots or int(slots[at]['original_target'],16)!=int(row['original_target'],16):
            raise ValueError('exact SDK adapter is not an already validated API slot')
        slots[at]['api_adapter_provider']=row['provider']
        alias_map[row['original_symbol']]=row['provider']
    callback_slots={at:row for at,row in slots.items()if 'provider'in row}
    callback_C_types=validate_C_callback_contracts(spec,callback_slots,source_root,out/'ROM-callback-C-types')
    vector_slots={at:row for at,row in slots.items()if 'interrupt_provider'in row}
    USB_vectors={a:r for a,r in vector_slots.items()if not r.get('input_irq_body_helper')}
    input_vectors={a:r for a,r in vector_slots.items()if r.get('input_irq_body_helper')}
    vector_C_types=validate_vector_C_types(spec,USB_vectors,source_root,out/'ROM-vector-C-types')
    vector_C_types+=validate_input_vector_C_types(spec,input_vectors,source_root,out/'ROM-input-vector-C-types')
    vector_module_proof=validate_vector_module(spec,USB_vectors,out/'C',c,opcodes['entries'])if USB_vectors else []
    vector_module_proof+=validate_input_vector_module(spec,input_vectors,out/'C',c,opcodes['entries'])if input_vectors else []
    builtin_slots={at:row for at,row in slots.items()if 'builtin_app_provider'in row}
    builtin_C_types=validate_builtin_C_contracts(spec,builtin_slots,source_root,out/'ROM-builtin-C-types')
    dictionary_slots={at:row for at,row in slots.items()if 'dictionary_method_provider'in row}
    dictionary_C_types=validate_dictionary_C_types(spec,dictionary_slots,source_root,out/'ROM-dictionary-C-types')
    count_slots={at:row for at,row in slots.items()if 'dictionary_count_provider'in row}
    count_C_types=validate_count_C_types(spec,count_slots,source_root,out/'ROM-count-C-types')
    configure_slots={at:row for at,row in slots.items()if 'dictionary_configure_provider'in row}
    configure_C_types=validate_configure_C_types(spec,configure_slots,source_root,out/'ROM-configure-C-types')
    classify_slots={at:row for at,row in slots.items()if 'dictionary_classify_provider'in row}
    classify_C_types=validate_classify_C_types(spec,classify_slots,source_root,out/'ROM-classify-C-types')
    physical=physical_profile(spec)
    physical_original=validate_physical_original(body,base,spec)
    physical_C_types=validate_physical_C_types(spec,source_root,out/'physical-C-types',config.TOOLCHAIN)
    ROM_pointers,unclassified_ROM_matches=classify_ROM_matches(body,base,memory.start,memory.code_end,destinations,slots)
    pointer_names={}
    for pointer in ROM_pointers:
        absolute=int(pointer['address'],16);value=int(pointer['original_target'],16)
        provider=pointer.get('api_adapter_provider',primaries[value])
        target=int(c['C_support'][provider],16)if 'api_adapter_provider'in pointer else destinations[value]
        pointer_names[absolute]=provider
        note(absolute,struct.pack('<I',target),'ROM_pointer',target)
    # Rewrite generated assembly records, preserving every non-reference byte.
    # Each changed instruction word has an original-address comment. Replaced
    # logical NATIVE_REL records span all EXT words and are handled together.
    callback_assembly_references=[]
    vector_assembly_references=[]
    def rewrite_assembly(path):
        # Runtime prefix generation replaces prefix.s after the first pass.
        # Track the final source, not superseded emission of the same file.
        callback_assembly_references[:]=[r for r in callback_assembly_references if r['assembly_source']!=path.name]
        vector_assembly_references[:]=[r for r in vector_assembly_references if r['assembly_source']!=path.name]
        result=[]
        text=path.read_text()
        if path.name=='data.s':
            text=split_dictionary_data_source(text,bool(dictionary_slots))
            text=split_configure_data_source(text,bool(configure_slots))
            text=split_count_data_source(text,bool(count_slots))
            text=split_classify_data_source(text,bool(classify_slots))
            text=split_physical_geometry_source(text,physical)
        for line in text.splitlines():
            m=re.search(r'; ([0-9a-f]{8})(?: |:)',line)
            if m:
                at=int(m[1],16)
                if 'NATIVE_REL'in line:
                    n=int(line.strip().split()[1].rstrip(','));size=2*(n+1)
                else:size=2
                if any(at-base+i in changes for i in range(size)):
                    raw=bytes(changes.get(at-base+i,body[at-base+i])for i in range(size))
                    result.append(' .short '+','.join(hex(x)for x in struct.unpack('<'+'H'*(size//2),raw))+f' ; {at:08x} relocated reference')
                    continue
            # Original function bodies retain legacy_* labels. Calls in this
            # assembly use audited bytes above, not jump stubs at old entries.
            line=retained_native_declaration(line,alias_map)
            rewritten=rewrite_ROM_incbin(line,pointer_names,base)
            if rewritten is not None:
                emitted,references=rewritten;result.extend(emitted)
                callback_assembly_references.extend({**row,'assembly_source':path.name}for row in references
                    if int(row['address'],16)in callback_slots)
                vector_assembly_references.extend({**row,'assembly_source':path.name,'ordinary_CALL_ABI':False}for row in references
                    if int(row['address'],16)in vector_slots)
                continue
            result.append(line)
        return '\n'.join(result)+'\n'
    modules=['desktop','ui_controls','resource_manager','usb','system_settings','background_tasks','shared','unclassified']
    for name in ['prefix','prefix_tail','data']+modules:
        (out/(name+'.s')).write_text(rewrite_assembly(native/(name+'.s')),encoding='utf-8',newline='\n')
    runtime=spec.get('runtime_table')
    if runtime:
        if runtime['address']!='0x200021c' or runtime['root_slot']!='0x2000210':raise ValueError('unsupported CRTL layout')
        words=struct.unpack_from('<6I',body,0x21c)
        expected=[int(next(f['start']for f in spec['functions']if f['name']==n),16)if n else 0 for n in runtime['entries']]
        if list(words)!=expected or struct.unpack_from('<I',body,0x210)[0]!=0x200021c:raise ValueError('CRTL input mismatch')
        prefix=out/'prefix.s'
        prefix.write_text('.section .native_prefix,"a",@progbits\n.long native_reset\n'
            '.incbin "original-body.bin",4,508\n.long native_api_ros\n.long native_api_gui\n.long native_api_fs\n'
            '.incbin "original-body.bin",524,4\n.long native_runtime_table\n.incbin "original-body.bin",532,8\n'
            '.section .native_prefix_runtime_tail,"a",@progbits\n.incbin "original-body.bin",564,120\n',encoding='utf-8',newline='\n')
        prefix.write_text(rewrite_assembly(prefix),encoding='utf-8',newline='\n')
    emitted_callback_addresses=[int(row['address'],16)for row in callback_assembly_references]
    if len(emitted_callback_addresses)!=len(callback_slots)or set(emitted_callback_addresses)!=set(callback_slots):
        raise ValueError('typed ROM callbacks were not each emitted once as actual assembly symbols')
    emitted_vector_addresses=[int(row['address'],16)for row in vector_assembly_references]
    if len(emitted_vector_addresses)!=len(vector_slots)or set(emitted_vector_addresses)!=set(vector_slots):
        raise ValueError('typed interrupt vectors were not each emitted once as actual assembly symbols')
    for name in ['original-body.bin','flow_macros.inc','native_references.inc','native_api_tables.c','native_registry.c','abi_checks.c']:
        shutil.copy2(native/name,out/name)
    api_registry=generate_api_registry(api_spec,out,spec,source_root)
    layout=(native/'subsystems.ld').read_text()
    layout=dictionary_layout(layout,bool(dictionary_slots))
    layout=configure_layout(layout,bool(configure_slots))
    layout=count_layout(layout,bool(count_slots))
    layout=classify_layout(layout,bool(classify_slots))
    layout=physical_geometry_layout(layout,physical)
    if runtime:
        layout=layout.replace(' .native_prefix : { *(.native_prefix) }',
            ' .native_prefix : { *(.native_prefix) }\n ASSERT(. == 0x200021c, "CRTL start mismatch")\n'
            ' .native_runtime_table : { *(.native_runtime_table) }\n'
            ' ASSERT(SIZEOF(.native_runtime_table) == 24, "CRTL size mismatch")\n'
            ' .native_prefix_runtime_tail : { *(.native_prefix_runtime_tail) }')
    marker=' /DISCARD/ :'
    extra=f' . = {c_address:#x};\n'
    for f in spec['functions']:
        extra+=f' .c_{f["name"]} : {{ *(.c_{f["name"]}) }}\n'
        if f.get('cpu_boundary')and CPU_body_provider(f,spec['functions'])is not None and 'body_provider'not in f['cpu_boundary']:
            section=f['cpu_boundary']['body_section'];extra+=f' {section} : {{ *({section}) }}\n'
    for f in spec.get('cpu_support',[]):
        section=f['section'];extra+=f' {section} : {{ *({section}) }}\n'
    extra+=' .c_support : { *(.text*) *(.rodata*) . = ALIGN(4); }\n'
    extra+=' ASSERT(. < 0x2400000, "linked C code overlaps original heap")\n'
    layout=layout.replace(marker,extra+marker)
    layout+='\n'+'\n'.join(f'{n} = {primary};'for n,primary in alias_map.items()if n!=primary)+'\n'
    # The C-only probe needs fixed external address aliases. The complete
    # image instead owns these arrays through the actual data objects below;
    # an unconditional linker assignment would erase OBJECT type/size/section.
    owned_fixed_C_data=set()
    if dictionary_slots:owned_fixed_C_data.add('native_dictionary_open_methods')
    if count_slots:owned_fixed_C_data.add('native_dictionary_count_methods')
    if configure_slots:owned_fixed_C_data.add('native_dictionary_configure_methods')
    if physical:owned_fixed_C_data.add('native_fs_nand_geometries')
    if classify_slots:owned_fixed_C_data.add('native_dictionary_classify_methods')
    layout+='\n'.join(f'{n} = {at};'for n,at in spec['bindings'].items()if n not in owned_fixed_C_data)+'\n'
    for name,at in spec.get('imports',{}).items():
        if name not in original_names:layout+=f'{name} = {at};\n'
    fixed_data_layout_proof=verify_fixed_data_layout(layout,mode='whole',active_names=sorted(owned_fixed_C_data))if owned_fixed_C_data else None
    script=out/'system-C.ld';script.write_text(layout,encoding='utf-8',newline='\n');objects=[];tc=config.TOOLCHAIN
    for name in ['prefix','prefix_tail','data','native_registry','native_api_tables','abi_checks']+modules:
        is_c=name in ('native_registry','native_api_tables','abi_checks');source=out/(name+('.c'if is_c else'.s'));obj=out/(name+'.o');objects.append(obj)
        flags=['-O0','-ffreestanding','-fno-builtin','-fno-stack-protector']if is_c else[]
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf',*flags,'-I',str(source_root),'-c',str(source),'-o',str(obj)],cwd=out,check=True)
    objects += sorted((out/'C').glob('*.o'))
    if runtime:
        source=source_root/'native_runtime_table.c';obj=out/'native_runtime_table.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin',
            '-I',str(source.parent),'-c',str(source),'-o',str(obj)],check=True)
    if dictionary_slots:
        source=source_root/'dictionary_method_table.c';obj=out/'dictionary_method_table.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin',
            '-Wall','-Wextra','-Werror','-I',str(source_root),'-c',str(source),'-o',str(obj)],check=True)
    if configure_slots:
        source=source_root/'dictionary_configure_table.c';obj=out/'dictionary_configure_table.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin',
            '-Werror','-Werror=incompatible-function-pointer-types','-I',str(source_root),'-c',str(source),'-o',str(obj)],check=True)
    if count_slots:
        source=source_root/'dictionary_count_table.c';obj=out/'dictionary_count_table.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin',
            '-Werror','-Werror=incompatible-function-pointer-types','-I',str(source_root),'-c',str(source),'-o',str(obj)],check=True)
    if classify_slots:
        source=source_root/'dictionary_classifier_table.c';obj=out/'dictionary_classifier_table.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin','-Werror','-Werror=incompatible-function-pointer-types','-I',str(source_root),'-c',str(source),'-o',str(obj)],check=True)
    if physical:
        source=source_root/'fs_physical_geometry.c';obj=out/'fs_physical_geometry.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin',
            '-Werror','-I',str(source_root),'-c',str(source),'-o',str(obj)],check=True)
    elf=out/'system-C.elf';binary=out/'system-C-body.bin'  
    run_linker(tc/'ld.lld.exe',['--emit-relocs','-T',str(script),'-Map='+str(out/'system-C.map'),*map(str,objects),'-o',str(elf)],out/'system-C-link.rsp')
    link_relocations=repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    rebuilt=binary.read_bytes();found=symbols(elf,tc/'llvm-readelf.exe')
    fixed_data_definition_proof=None
    if owned_fixed_C_data:
        active=sorted(owned_fixed_C_data)
        fixed_data_definition_proof=dict(whole=verify_fixed_data_elf(elf,mode='whole',active_names=active),probe=verify_fixed_data_elf(out/'C/C-probe.elf',mode='probe',active_names=active),whole_layout=fixed_data_layout_proof,probe_layout=verify_fixed_data_layout((out/'C/C-probe.ld').read_text(encoding='utf-8'),mode='probe',active_names=active))
    builtin_registry_proof=verify_builtin_C_registry(body,base,spec,builtin_slots,source_root,out,found,rebuilt)
    dictionary_registry_proof=verify_dictionary_C_table(dictionary_slots,out,found,rebuilt,base,tc)
    count_registry_proof=verify_count_C_table(count_slots,out,found,rebuilt,base,tc)
    configure_registry_proof=verify_configure_C_table(configure_slots,out,found,rebuilt,base,tc)
    classify_registry_proof=verify_classify_C_table(classify_slots,out,found,rebuilt,base,tc)
    physical_data_proof=verify_physical_data_link(spec,out,found,rebuilt,base,tc)
    status_batch_proof=verify_status_batch_link(out,spec,body,base)
    codec_batch_proof=verify_codec_batch_link(out,spec,body,base)
    for name,address in original_names.items():
        if name in alias_map:assert found[name]==found[alias_map[name]],name
        else:assert found[name]==address,name
    assert all(found[n]==int(a,16)for n,a in {**c['symbols'],**c.get('C_support',{})}.items())
    expected=bytearray(body)
    for at,value in changes.items():expected[at]=value
    if rebuilt[:len(body)]!=expected:raise ValueError('unexpected changes outside audited references')
    for retained in retained_legacy:
        at=int(retained['address'],16)-base;raw=bytes.fromhex(retained['original_bytes'])
        if rebuilt[at:at+len(raw)]!=raw:raise ValueError('retained legacy soft CALL bytes changed')
    if rebuilt[int(c['address'],16)-base:]!=(out/'C/C-probe.bin').read_bytes():raise ValueError('final C layout differs from prelink')
    header=bytearray(image[:64]);struct.pack_into('<I',header,20,len(rebuilt));struct.pack_into('<Q',header,24,checksum(rebuilt))
    target=out/'kernel-system-C.bin';target.write_bytes(header+rebuilt);validate_knl(target.read_bytes())
    target.with_suffix('.json').write_text(json.dumps({'output_sha256':sha(target),'symbols':{n:hex(a)for n,a in found.items()}},indent=2)+'\n',encoding='utf-8')
    report={'result':'PASS','input_sha256':sha(config.SOURCE),'output_sha256':sha(target),'C_profile_sha256':sha(profile),
        'ordinary_C_helpers_not_original_entries':c.get('C_support',{}),
        'typed_ROM_API_adapter_slots':len(API_adapters),'typed_ROM_API_adapter_C_types':API_adapter_types,
        'C_functions_linked':len(destinations),'image_growth_bytes':len(rebuilt)-len(body),'C_code_start':c['address'],
        'entries_with_required_CPU_assembly_boundary':{f['name']:f['cpu_boundary']for f in spec['functions']if f.get('cpu_boundary')},
        'CPU_support':spec.get('cpu_support',[]),
        'C_sources_sha256':{n:sha(ROOT/'firmware-rebuild/src'/n)for n in sorted({f['source']for f in spec['functions']})},
        'C_headers_sha256':{p.name:sha(p)for p in sorted(source_root.glob('*.h'))},
        'C_data_sources_sha256':{n:sha(source_root/n)for n in
            all_C_data_sources(spec)},
        'C_data_source_root':str(source_root),
        'CRTL_API_slots_compiled_from_typed_C':6 if runtime else 0,
        'API_function_address_registry':api_registry,
        'heap_first':'0x2400000','native_initialized_RAM_end':'0x2395978','original_API_slot_addresses_preserved':True,'new_entry_trampolines':0,
        'C_relative_calls_audited':len(link_relocations),'C_relative_calls_corrected':sum(r['changed']for r in link_relocations),
        'old_implementations_retained':True,'unresolved_dynamic_references_exist':True,'whole_system_C_complete':False,
        'relocations':patches,'relocation_counts':dict(__import__('collections').Counter(p['kind']for p in patches)),
        'ROM_pointer_policy':'exact validated API/CRTL, independently catalogued GAL/USB CALL callbacks, separately typed hardware IRQ vectors, and exact SDK builtin AppEntry PFUN fields emitted by C registry; unclassified value matches are unchanged',
        'typed_ROM_callback_slots':len(callback_slots),'typed_ROM_callback_actual_C_contracts':callback_C_types,
        'typed_ROM_callback_assembly_symbol_references':callback_assembly_references,
        'typed_ROM_interrupt_vector_slots':len(vector_slots),'typed_ROM_interrupt_vector_actual_C_contracts':vector_C_types,
        'typed_ROM_interrupt_vector_actual_module_proof':vector_module_proof,
        'typed_ROM_interrupt_vector_assembly_symbol_references':vector_assembly_references,
        'typed_ROM_builtin_app_slots':len(builtin_slots),'typed_ROM_builtin_app_actual_C_contracts':builtin_C_types,
        'typed_builtin_app_registry_C_proof':builtin_registry_proof,
        'typed_dictionary_method_slots':len(dictionary_slots),'typed_dictionary_method_actual_C_types':dictionary_C_types,
        'typed_dictionary_method_C_table_proof':dictionary_registry_proof,
        'typed_dictionary_count_method_slots':len(count_slots),'typed_dictionary_count_actual_C_types':count_C_types,
        'typed_dictionary_count_C_table_proof':count_registry_proof,
        'typed_dictionary_configure_method_slots':len(configure_slots),'typed_dictionary_configure_actual_C_types':configure_C_types,
        'typed_dictionary_configure_C_table_proof':configure_registry_proof,
        'typed_dictionary_classify_method_slots':len(classify_slots),'typed_dictionary_classify_actual_C_types':classify_C_types,
        'typed_dictionary_classify_C_table_proof':classify_registry_proof,
        'physical_complete_original_body_proof':physical_original,
        'physical_actual_C_types_and_RAM_slot_producer':physical_C_types,
        'physical_actual_fixed_and_module_C_data_proof':physical_data_proof,
        'fixed_C_data_definition_proof':fixed_data_definition_proof,
        'typed_status_batch_callback_proof':status_batch_proof,
        'typed_codec_close_status_ordinary_C_proof':codec_batch_proof,
        'retained_legacy_soft_internal_calls':retained_legacy,
        'retained_legacy_soft_C_body_audits':list(legacy.audits.values()),
        'retained_legacy_soft_edges_are_not_relocated_C_edges':True,
        'retained_legacy_soft_bytes_verified_unchanged':True,
        'unapproved_native_branch_overflows':0,
        'ROM_pointer_slots_validated':len(slots),'ROM_pointer_provenance':ROM_pointers,
        'unclassified_ROM_value_matches_unchanged':unclassified_ROM_matches,
        'unclassified_ROM_matches_require_semantic_audit_before_completion':True,
        'scope':__doc__}
    (out/'system-C-build-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/system-linked')
    p.add_argument('--c-profile',type=Path);p.add_argument('--c-address',type=lambda x:int(x,0),default=0x2396000,help='C link base for private whole-image relocation checks; original bounds unchanged');a=p.parse_args()
    r=build(a.out,a.c_profile,a.c_address);print(json.dumps({k:v for k,v in r.items()if k not in ('relocations','scope')},indent=2))
if __name__=='__main__':main()
