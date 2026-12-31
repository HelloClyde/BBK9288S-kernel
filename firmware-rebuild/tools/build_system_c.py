"""Link recovered C outside original slots, relocate audited native references.

Old implementation bytes remain as an explicitly reported fallback until all
dynamic references are understood. No entry jump/Hook is installed. Public
API slots retain their addresses and point directly to the linked C symbols.
"""
from legacy_sources import flat_sources
from pathlib import Path
from fixed_c_data_symbols import verify_elf as verify_fixed_data_elf, verify_layout as verify_fixed_data_layout
from typed_status_callbacks import verify_status_batch_link
from typed_codec_close_status import verify_codec_batch_link
from llvm_response_link import run_linker
import fixed_ram
import argparse,hashlib,json,re,shutil,struct,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config
from c33_assembly import qualify,symbols,sha
from native_flow import Image,encoded_branch,signed
from native_api_registry import generate_for_profile as generate_api_registry
from rebuild_subsystems import build as native_build
from link_c_module import build as link_C,CPU_body_provider,register_prefix_checks
from knl_format import checksum,validate_knl
from c33_link_relocations import repair
from typed_rom_callbacks import validated_callback_slots,validate_C_callback_contracts,rewrite_ROM_incbin
from typed_font_callbacks import validated_font_operation_slots
from typed_font_lifecycle_callbacks import validated_font_lifecycle_slots
from typed_gui_lifecycle_callbacks import validated_gui_lifecycle_slots
from typed_gui_event_callbacks import validated_gui_event_slots
from typed_usb_vectors import validated_vector_slots,validate_vector_C_types,validate_vector_module
import typed_timer_vectors as timer
import rom_tail
import rom_fs_usb
import nls_probe
import gui_rom_data
import ime_owners
import glyph_owners
import clock_owner
import display_probe
import rom_app_data
import launcher_owners
import launcher_probe
import mmio_ports
import compiler_integer_exports
import rom_media
import media_probe
import window_probe
import audio_rom
import format_rom
import ros_roots
import initial_records
import rom_calls
import typed_fault_vectors as fault
from typed_uart_vectors import validated_uart_slots,validate_uart_types,validate_uart_module
from typed_input_vectors import validated_input_vector_slots,validate_input_vector_C_types,validate_input_vector_module
from typed_api_adapters import validated_API_adapter_slots,validate_API_adapter_C_types
import typed_course_apps as courses
from typed_builtin_apps import validated_builtin_slots,validate_builtin_C_contracts,verify_builtin_C_registry,emit_builtin_registry
from boot_display_reference_catalog import validated_boot_references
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

from typed_dictionary_api import validated_dictionary_API_slots,verify_dictionary_API_link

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
    reset=[f for f in spec['functions']if f['name']=='native_system_ResetEntry']
    if reset:
        assert len(reset)==1 and int(reset[0]['start'],16)==0x200468a and reset[0]['cpu_boundary']['kind']=='cold_reset'
        add(base,0x200468a,'KNL_reset_entry','Original KNL first word and typed cold-reset entry')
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
    dictionary_API=validated_dictionary_API_slots(body,base,spec)
    if set(callbacks)&set(dictionary_API):raise ValueError('dictionary API callback overlap')
    callbacks.update(dictionary_API)
    for at,row in callbacks.items():
        if at in slots:raise ValueError('typed callback overlaps existing API/CRTL slot')
        slots[at]=row
    vectors=validated_vector_slots(body,base,spec,memory)
    input_vectors=validated_input_vector_slots(body,base,spec,memory)
    if set(vectors)&set(input_vectors):raise ValueError("input/USB interrupt vector overlap")
    vectors.update(input_vectors)
    uart_vectors=validated_uart_slots(body,base,spec,memory)
    if set(vectors)&set(uart_vectors):raise ValueError('UART vector overlaps input/USB vector')
    vectors.update(uart_vectors)
    timer_vectors=timer.validate_slots(body,base,spec,memory)
    if set(vectors)&set(timer_vectors):raise ValueError('timer vector overlaps existing slot')
    vectors.update(timer_vectors)
    fault_vectors=fault.validate_slots(body,base,spec,memory)
    if set(vectors)&set(fault_vectors):raise ValueError('fault vector overlaps existing slot')
    vectors.update(fault_vectors)
    for at,row in vectors.items():
        if at in slots:raise ValueError('typed interrupt vector overlaps existing pointer slot')
        slots[at]=row
    for at,row in courses.validated_course_slots(body,base,spec,memory).items():
        if at in slots:raise ValueError('typed course AppEntry overlaps existing pointer slot')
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

def verify_low_byte_scan(spec,memory,rebuilt,found,edges):
    """The only incoming edge is this leaf's own JRNE.d to its entry."""
    start,end=0x207aec6,0x207aed0
    name='native_fs_ScanWideLowBytes'
    owners=[r for r in spec['functions']if r['name']==name or
            int(r['start'],16)<end and int(r['end'],16)>start]
    if not owners:return None
    if owners!=[dict(name=name,start=hex(start),end=hex(end),source='fs_clock_bits.c',**{'return':'unsigned'})]:
        raise ValueError('wrong low-byte scanner provider')
    if edges!=[(0x207aeca,start,0x1bfe,())]:
        raise ValueError('unexpected low-byte scanner transfer or address constructor')
    base=memory.base
    old=bytes.fromhex('64240468fe1b26604006')
    compiled=bytes.fromhex('6a2426600a68fd1a4007046c')
    if base!=0x2000000 or memory.body[start-base-2:end-base]!=bytes.fromhex('4006')+old:
        raise ValueError('factory scan or previous RET changed')
    if rebuilt[start-base:end-base]!=old:
        raise ValueError('original local JRNE.d or delay slot changed')
    for data in (memory.body,rebuilt):
        if any(struct.pack('<I',a)in data for a in range(start,end)):
            raise ValueError('literal points into superseded scanner')
    target=found[name]
    if target==start or not base<=target<=base+len(rebuilt)-len(compiled) or rebuilt[target-base:target-base+len(compiled)]!=compiled:
        raise ValueError('linked scanner did not match its own C leaf')
    final=Image(rebuilt,base,base,base+len(rebuilt),memory.opcodes)
    for at,jump,size,delay in [(start,start+4,10,True),(target,target+6,12,False)]:
        flow=final.trace(at)
        ins=flow['instructions'][jump]
        if (ins.base,ins.target,ins.delayed)!=('jrne',at,delay) or flow['calls'] or flow['unresolved'] or flow['external_transfers'] or set(flow['instructions'])!=set(range(at,at+size,2)):
            raise ValueError('non-local low-byte scan loop')
    return dict(original=hex(start),retained_JRNE_d='0x207aeca',word='0x1bfe',C_leaf=hex(target),
        native_bytes=old.hex(),compiled_bytes=compiled.hex(),incoming_external=0,
        scope='One internal back edge only. No claim for unknown dynamic consumers of private offsets.')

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
        from soft_entry_audit import NEGATE,leaf_signature
        members=[f for f in spec['functions'] if f['name'].startswith('native_soft_') or
                 f.get('cpu_boundary',{}).get('kind')=='soft_register_frame']
        actual={f['name']:f for f in members}
        def correct_kind(n,f):
            if n in NEGATE:return leaf_signature(f)
            return f.get('cpu_boundary')==dict(kind='soft_register_frame',body=n+'_body',body_section='.c_body_'+n)
        self.complete=len(members)==len(expected) and set(actual)==set(expected) and all(
            (int(actual[n]['start'],16),int(actual[n]['end'],16))==bounds and
            correct_kind(n,actual[n]) for n,bounds in expected.items())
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
        from soft_entry_audit import NEGATE,verify_leaf
        entry,size=self.sections['.c_'+name]
        if name in NEGATE:
            if (not self.complete or entry!=int(self.module['symbols'][name],16) or
                '.c_body_'+name in self.sections or name+'_body' in self.module['C_bodies'] or
                not self.C_memory.inside(entry) or not self.C_memory.inside(entry+size-2)):
                raise ValueError('negate leaf layout '+name)
            offset=entry-self.C_memory.base
            digest=verify_leaf(name,self.C_memory.body[offset:offset+size])
            self.audits[name]=dict(name=name,entry=hex(entry),entry_bytes=size,leaf_sha256=digest,
                                   module_sha256=self.module['sha256'])
            return self.audits[name]
        body,body_size=self.sections['.c_body_'+name]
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

def whole_layout(layout,spec,c_address,alias_map,original_names,runtime,course_slots,dictionary_slots,configure_slots,count_slots,classify_slots,physical,fixed_idle,fixed_speech,fixed_power,fixed_prefix):
    import reclaimed_text as rt,reclaimed_aux as aux,media_sections as ms
    import iram_idle as idle,iram_speech as speech,iram_power as power
    import prefix_hardware as early,prefix_storage as fixed_data
    layout=courses.course_layout(layout,bool(course_slots))
    if course_slots:layout=gui_rom_data.layout(layout)
    layout=dictionary_layout(layout,bool(dictionary_slots))
    layout=configure_layout(layout,bool(configure_slots))
    layout=count_layout(layout,bool(count_slots))
    layout=classify_layout(layout,bool(classify_slots))
    layout=rom_tail.layout(physical_geometry_layout(layout,physical))
    layout=rom_fs_usb.layout(layout)
    if course_slots:layout=rom_app_data.layout(layout)
    if course_slots:layout=rom_media.layout(layout)
    if runtime:
        layout=layout.replace(' .native_prefix : { *(.native_prefix) }',
            ' .native_prefix : { *(.native_prefix) }\n ASSERT(. == 0x200021c, "CRTL start mismatch")\n'
            ' .native_runtime_table : { *(.native_runtime_table) }\n'
            ' ASSERT(SIZEOF(.native_runtime_table) == 24, "CRTL size mismatch")\n'
            ' .native_prefix_runtime_tail : { *(.native_prefix_runtime_tail) }')
    marker=' /DISCARD/ :'
    # The legacy subsystem script supplies these as absolute addresses.
    # The unified build owns their storage and exposes only the old aliases.
    layout=fixed_ram.subsystem_aliases(layout)
    extra=fixed_ram.layout(spec)+f' . = {c_address:#x};\n'
    for f in spec['functions']:
        if fixed_prefix and f['name']in early.REGIONS:continue
        if fixed_idle and f['name']==idle.NAME:continue
        if fixed_speech and f['name']in speech.REGIONS:continue
        if fixed_power and (f['name']==power.NAME or f['name']in power.wake.REGIONS):continue
        extra+=f' .c_{f["name"]} : {{ *(.c_{f["name"]}) }}\n'
        if f.get('cpu_boundary')and CPU_body_provider(f,spec['functions'])is not None and 'body_provider'not in f['cpu_boundary']:
            section=f['cpu_boundary']['body_section'];extra+=f' {section} : {{ *({section}) }}\n'
            for check in register_prefix_checks(f):extra+=check+'\n'
    for f in spec.get('cpu_support',[]):
        section=f['section'];extra+=f' {section} : {{ *({section}) }}\n'
    extra+=' .c_support : { *(.text*) *(.rodata*) . = ALIGN(4); }\n'
    extra+=' ASSERT(. < 0x2400000, "linked C code overlaps original heap")\n'
    layout=ms.insert(aux.insert(rt.insert(layout,c_address),c_address),c_address)
    layout=layout.replace(marker,extra+marker)
    if fixed_idle:layout=idle.layout(layout,True)
    if fixed_speech:layout=speech.layout(layout,True)
    if fixed_power:layout=power.layout(layout,True)
    if fixed_prefix:layout=early.layout(layout,True)
    layout=audio_rom.layout(layout)
    layout=format_rom.layout(layout)
    layout=ros_roots.layout(layout)
    layout=initial_records.layout(layout)
    if fixed_prefix:layout=fixed_data.layout(layout)
    layout+='\n'+'\n'.join(f'{n} = {primary};'for n,primary in alias_map.items()if n!=primary)+'\n'
    # The C-only probe needs fixed external address aliases. The complete
    # image instead owns these arrays through the actual data objects below;
    # an unconditional linker assignment would erase OBJECT type/size/section.
    owned_fixed_C_data=set()
    nls_usb_owners=nls_probe.names(spec)
    nls_usb_owners.update(display_probe.names(spec))
    if course_slots:
        nls_usb_owners.update(media_probe.names(spec))
        layout+=media_probe.FIELD
    if course_slots:nls_usb_owners.update(launcher_probe.names(spec))
    if course_slots:nls_usb_owners.update(ime_owners.names(spec))
    if course_slots:nls_usb_owners.update(glyph_owners.names(spec))
    ros_owners=ros_roots.names(spec)
    if dictionary_slots:owned_fixed_C_data.add('native_dictionary_open_methods')
    if count_slots:owned_fixed_C_data.add('native_dictionary_count_methods')
    if configure_slots:owned_fixed_C_data.add('native_dictionary_configure_methods')
    if physical:owned_fixed_C_data.add('native_fs_nand_geometries')
    if classify_slots:owned_fixed_C_data.add('native_dictionary_classify_methods')
    layout+='\n'.join(f'{n} = {at};'for n,at in mmio_ports.bindings(spec).items()if n not in owned_fixed_C_data and n not in nls_usb_owners and n not in ros_owners)+'\n'
    for name,at in spec.get('imports',{}).items():
        if name not in original_names:layout+=f'{name} = {at};\n'
    fixed_data_layout_proof=verify_fixed_data_layout(layout,mode='whole',active_names=sorted(owned_fixed_C_data))if owned_fixed_C_data else None
    return layout,owned_fixed_C_data,fixed_data_layout_proof

def whole_objects(out,source_root,spec,runtime,course_slots,dictionary_slots,configure_slots,count_slots,classify_slots,physical,callback_C_types,fixed_prefix,leading,modules,*,omit_jump_tables=False):
    import prefix_storage as fixed_data
    tc=config.TOOLCHAIN;objects=[]
    for name in leading+['native_registry','native_api_tables','abi_checks']+modules:
        is_c=name in ('native_registry','native_api_tables','abi_checks');source=out/(name+('.c'if is_c else'.s'));obj=out/(name+'.o');objects.append(obj)
        flags=['-O0','-ffreestanding','-fno-builtin','-fno-stack-protector']if is_c else[]
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf',*flags,'-I',str(source_root),'-c',str(source),'-o',str(obj)],cwd=out,check=True)
    if course_slots:
        source=out/'native_course_registry.c';obj=out/'native_course_registry.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin',
            '-Werror','-Werror=incompatible-function-pointer-types','-I',str(source_root),'-c',str(source),'-o',str(obj)],check=True)
    objects.append(rom_tail.compile_data(config.SOURCE,source_root,out,tc/'clang.exe',omit_jump_tables=omit_jump_tables))
    objects.append(rom_fs_usb.compile_data(config.SOURCE,source_root,out,tc/'clang.exe',omit_jump_tables=omit_jump_tables))
    if course_slots:
        gui_rom_data.owners(spec)
        objects.append(gui_rom_data.compile_data(config.SOURCE,source_root,out,tc/'clang.exe',omit_jump_tables=omit_jump_tables))
        rom_app_data.owners(spec)
        objects.append(rom_app_data.compile_data(config.SOURCE,source_root,out,tc/'clang.exe',omit_jump_tables=omit_jump_tables))
        objects.append(rom_media.compile_data(config.SOURCE,source_root,out,tc/'clang.exe'))
    objects.append(audio_rom.compile_data(config.SOURCE,source_root,out,tc/'clang.exe',omit_jump_tables=omit_jump_tables))
    objects.append(format_rom.compile_data(config.SOURCE,source_root,out,tc/'clang.exe',omit_jump_tables=omit_jump_tables))
    objects.append(ros_roots.compile_data(source_root,out,tc/'clang.exe'))
    objects.append(initial_records.compile_data(config.SOURCE,source_root,out,tc/'clang.exe'))
    objects.append(rom_calls.compile_data(source_root,out,tc/'clang.exe',callback_C_types))
    objects.append(initial_records.compile_callbacks(source_root,out,tc/'clang.exe',spec))
    if fixed_prefix:objects.append(fixed_data.compile_data(source_root,out,tc/'clang.exe'))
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
    return objects

def build(out,profile=None,c_address=0x2396000):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    if config.SOURCE.resolve().is_relative_to(out):raise ValueError('output contains original input')
    native=out/'native';native_build(native)
    profile=Path(profile or ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').resolve();spec=json.loads(profile.read_text())
    default_source_root=flat_sources(ROOT/'firmware-rebuild/src')
    source_parents={(default_source_root/f['source']).resolve().parent for f in spec['functions']}
    source_root=next(iter(source_parents))if len(source_parents)==1 else default_source_root
    image=config.SOURCE.read_bytes();body=image[64:];base=0x2000000;old_end=base+len(body)
    # Native data initializer 02004772 copies ROM 0225270C..02268084 to
    # RAM 02380000..02395978. The low static area begins at old ROM end;
    # appended C must live ABOVE all native static RAM, below original heap.
    c=link_C(out/'C',address=c_address,profile=profile,image_link=True)
    import reclaimed_text as rt
    import reclaimed_aux as aux
    import uart_tx_retirement as tx_guard
    tx_active=tx_guard.active(spec);tx_incoming=[]
    scan_edges=[]
    incoming=[]
    auxiliary_edges=[]
    import media_sections as ms
    media_edges=[[] for _ in ms.REGIONS]
    destinations={int(f['start'],16):int(c['symbols'][f['name']],16)for f in spec['functions']}
    primaries={int(f['start'],16):f['name']for f in spec['functions']}
    meta=json.loads((native/'kernel-9288s-subsystems-rebuilt.json').read_text());original_names={n:int(a,16)for n,a in meta['symbols'].items()}
    alias_map={n:primaries[a]for n,a in original_names.items()if a in destinations}
    opcodes=qualify(config.QEMU,config.SOURCE,config.TOOLCHAIN,native)
    memory=Image(body,base,0x2000e54,0x209a000,opcodes['entries']);memory.code_end=0x2099016
    boot_calls,boot_proof=validated_boot_references(spec,image,memory)
    import iram_idle as idle
    fixed_idle=idle.active(spec)
    import iram_speech as speech
    fixed_speech=speech.active(spec)
    import iram_power as power
    fixed_power=power.active(spec)
    import prefix_hardware as early
    fixed_prefix=early.active(spec)
    import prefix_storage as fixed_data
    boot_alias_destinations={0x74:destinations[0x2001bfc]}if boot_proof else {}
    low_destinations=set(boot_alias_destinations);unqualified_low_calls=[];retained_low_numbers=[]
    changes={};patches=[];address=memory.start;retained_legacy=[]
    legacy=legacy_soft_retention(spec,memory,out/'C',c,opcodes['entries'])
    def note(at,raw,kind,target):
        for i,b in enumerate(raw):changes[at-base+i]=b
        patches.append({'address':hex(at),'bytes':len(raw),'kind':kind,'new_target':hex(target)})
    while address<memory.code_end:
        try:ins=memory.decode(address)
        except ValueError:address+=2;continue
        original_target=ins.target if ins.relative else immediate_value(ins)
        if tx_active:tx_guard.observe(tx_incoming,ins,original_target)
        if original_target is not None and 0x207aec6<=original_target<0x207aed0:
            scan_edges.append((ins.address,original_target,ins.word,ins.ext))
        survives=not(rt.START<=address<rt.END or aux.START<=address<aux.END)
        if survives:ms.record(address,original_target,destinations,media_edges)
        # Include the five formerly live outgoing FS calls in the exact
        # pre-omission auxiliary checks. Do not keep the original sites.
        survives=survives and ms.owner(address) in (None,ms.FS_CORE)
        if survives and original_target and aux.START<=original_target<aux.END:
            if original_target not in destinations:
                raise ValueError(f'unclassified auxiliary edge {address:#x}->{original_target:#x}')
            auxiliary_edges.append(dict(site=hex(address),old=hex(original_target),new=hex(destinations[original_target])))
        if survives and original_target and rt.START<=original_target<rt.END:
            if original_target not in destinations:
                raise ValueError(f'unclassified edge into reused code {address:#x}->{original_target:#x}')
            incoming.append(dict(site=hex(address),old=hex(original_target),new=hex(destinations[original_target])))
        if ins.relative and ins.target in low_destinations and boot_calls.get(ins.address)!=ins.target:
            unqualified_low_calls.append({'address':hex(ins.address),'target':hex(ins.target),'action':'left_unchanged_unqualified'})
        elif ins.relative and ins.target in boot_alias_destinations:
            words=encoded_branch(ins.word,ins.ext,ins.pc,boot_alias_destinations[ins.target]);note(address,struct.pack('<'+'H'*len(words),*words),'proven_boot_runtime_alias_transfer',boot_alias_destinations[ins.target])
        elif ins.address==0x2068976 and tx_active:
            tx_guard.is_original_tail(ins)  # strict TX-specific proof repeated on the final image
        elif ins.address==0x207aeca and 0x207aec6 in destinations:
            if (primaries[0x207aec6],ins.base,ins.delayed,ins.target,ins.word,ins.ext)!=(
                    'native_fs_ScanWideLowBytes','jrne',True,0x207aec6,0x1bfe,()):
                raise ValueError('unexpected low-byte scanner loop')
        elif ins.address in (0x200476e,0x200850a):
            # Back edges within superseded original loops are never calls.
            # The reset vector and all surviving incoming edges use C.
            name,entry,word,ext={
                0x200476e:('native_system_CopyBootstrap',0x2004768,0x08fd,()),
                0x200850a:('native_system_IdleTask',0x20084ee,0x1ef1,(8191,))
            }[ins.address]
            assert primaries[entry]==name and ins.relative and ins.base in ('jrgt','jp')
            assert (ins.target,ins.word,ins.ext)==(entry,word,ext)
        elif ins.address==0x2008754 and ins.address in destinations:
            # This one-instruction loop has a local label at its own start.
            # Re-emit the compiler's exact position-independent loop in place.
            # All incoming CALLs still go to the linked C function below.
            stop=next(x for x in spec['functions'] if int(x['start'],16)==ins.address)
            if (stop['name'],int(stop['end'],16),stop.get('noreturn'),ins.word,ins.ext,ins.target)!=(
                    'native_runtime_StopForever',0x2008756,True,0x1e00,(),ins.address):
                raise ValueError('invalid local StopForever loop contract')
            section=out/'C'/'StopForever.section'
            subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),
                '--dump-section','.c_native_runtime_StopForever='+str(section),
                str(out/'C'/'C-probe.elf'),str(out/'C'/'StopForever.checked')],check=True)
            code=section.read_bytes()
            if code!=struct.pack('<H',ins.word):
                raise ValueError('compiled StopForever must be exactly one position-independent self jump')
            note(ins.address,code,'C_compiled_local_self_loop',ins.address)
        elif fixed_power and ins.address in power.wake.COPIED:
            power.wake.verify_intra_overlay(ins,destinations)
        elif fixed_speech and ins.address in speech.COPIED:
            speech.verify_intra_overlay(ins,destinations)
        elif fixed_speech and ins.address==0x2003af4:
            # The staged InitSpeech calls the staged ResetSpeech at VMA 2608.
            # Recompiled in place and checked via actual ELF relocation.
            if not(ins.relative and ins.base=='call' and not ins.delayed and ins.ext==(0,0) and
                   ins.target==0x2003afe and destinations[ins.target]==0x2608):
                raise ValueError('unexpected original intra-overlay CALL')
        elif ins.relative and ins.target in destinations:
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
            if value in low_destinations:
                retained_low_numbers.append({'address':hex(ins.address),'value':hex(value),'action':'ordinary_numeric_not_audited_as_code_left_unchanged'})
            elif value in destinations:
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
    USB_vectors={a:r for a,r in vector_slots.items()if not r.get('input_irq_body_helper') and not r.get('uart_irq') and not r.get('timer_irq') and not r.get('fault_irq')}
    input_vectors={a:r for a,r in vector_slots.items()if r.get('input_irq_body_helper')}
    uart_vectors={a:r for a,r in vector_slots.items()if r.get('uart_irq')}
    timer_vectors={a:r for a,r in vector_slots.items()if r.get('timer_irq')}
    fault_vectors={a:r for a,r in vector_slots.items()if r.get('fault_irq')}
    vector_C_types=validate_vector_C_types(spec,USB_vectors,source_root,out/'ROM-vector-C-types')
    vector_C_types+=validate_input_vector_C_types(spec,input_vectors,source_root,out/'ROM-input-vector-C-types')
    vector_C_types+=validate_uart_types(spec,uart_vectors,source_root,out/'ROM-uart-C-types')if uart_vectors else []
    vector_C_types+=timer.validate_types(timer_vectors,source_root,out/'ROM-timer-C-types')if timer_vectors else []
    vector_C_types+=fault.validate_types(fault_vectors,source_root,out/'ROM-fault-C-types')if fault_vectors else []
    vector_module_proof=validate_vector_module(spec,USB_vectors,out/'C',c,opcodes['entries'])if USB_vectors else []
    vector_module_proof+=validate_input_vector_module(spec,input_vectors,out/'C',c,opcodes['entries'])if input_vectors else []
    vector_module_proof+=validate_uart_module(uart_vectors,out/'C',c,opcodes['entries'])if uart_vectors else []
    vector_module_proof+=timer.validate_module(timer_vectors,out/'C',c,opcodes['entries'])if timer_vectors else []
    vector_module_proof+=fault.validate_module(fault_vectors,out/'C',c,opcodes['entries'])if fault_vectors else []
    course_slots={at:row for at,row in slots.items() if 'course_app_provider'in row}
    course_types=courses.emit_registry(body,base,course_slots,source_root,out)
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
    assert len(incoming)==8
    for edge in incoming:
        assert any(row['address']==edge['site'] and row['new_target']==edge['new'] for row in patches),edge
    reclaimed=rt.check(spec,body,base,ROM_pointers,retained_legacy,incoming)
    reclaimed.update(c['private_text'])
    # Only edges whose source instructions survive are emitted.
    patches=[r for r in patches if not rt.START<=int(r['address'],16)<rt.END]
    changes={off:b for off,b in changes.items() if not rt.START<=off+base<rt.END}
    auxiliary=aux.check(spec,body,base,ROM_pointers,retained_legacy,auxiliary_edges,patches)
    auxiliary.update(c['auxiliary_text'])
    patches=[r for r in patches if not aux.START<=int(r['address'],16)<aux.END]
    changes={off:b for off,b in changes.items() if not aux.START<=off+base<aux.END}
    media=c['media_text']
    ms.verify(spec,body,base,retained_legacy,media_edges,patches,media)
    nand0_proof=ms.family0.validate(spec,memory,base,ROM_pointers,destinations,patches,media_edges[ms.FAMILY0],immediate_value)
    physical_proof=ms.physical.check_sources(spec,memory,base,ROM_pointers,destinations,patches,media_edges[ms.PHYSICAL])
    storage_proof=ms.storage_check.validate(spec,memory,base,ROM_pointers,destinations,patches,media_edges,ms.STORAGE,immediate_value)
    fs_proof=ms.fs_core_check.proof(spec,memory,ROM_pointers,destinations,patches,auxiliary_edges,media_edges,ms.FS_CORE)
    ms.requests.check_displaced(memory,destinations,patches)
    patches=[r for r in patches if ms.owner(int(r['address'],16)) is None]
    request_proof=ms.requests.validate(spec,memory,base,ROM_pointers,destinations,patches,media_edges[ms.USB_REQUESTS])
    changes={off:b for off,b in changes.items() if ms.owner(off+base) is None}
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
        if path.name=='resource_manager.s':text=ms.split_fs(text)
        if path.name=='unclassified.s':
            text=rom_tail.cut(ms.split_native(text))
            if fixed_idle:text=idle.cut_assembly(text)
            if fixed_speech:text=speech.cut_assembly(text)
            if fixed_power:text=power.cut_assembly(text)
        if path.name=='data.s':
            text=courses.split_course_data(text,bool(course_slots))
            if course_slots:text=gui_rom_data.cut(text)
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
        source_asm=rewrite_assembly(native/(name+'.s'))
        if name=='data':source_asm=rom_fs_usb.cut(source_asm)
        if name=='data' and course_slots:source_asm=rom_app_data.cut(source_asm)
        if name=='data' and course_slots:source_asm=rom_media.cut(source_asm)
        if fixed_prefix and name=='prefix_tail':source_asm=early.cut(source_asm)
        (out/(name+'.s')).write_text(source_asm,encoding='utf-8',newline='\n')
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
    if fixed_prefix:fixed_data.rewrite(out)
    audio_data=out/'data.s'
    audio_data.write_bytes(audio_rom.cut(audio_data.read_text()).encode('utf-8'))
    audio_data.write_bytes(format_rom.cut(audio_data.read_text()).encode('utf-8'))
    audio_data.write_bytes(ros_roots.cut(audio_data.read_text()).encode('utf-8'))
    audio_data.write_bytes(initial_records.cut(audio_data.read_text(),spec).encode('utf-8'))
    record_references=rom_calls.replace(out,callback_C_types,callback_assembly_references)
    boot_slots={initial_records.FIRST+k:v[0] for k,v in initial_records.slots(spec).items()}
    if len(callback_assembly_references)!=len(boot_slots) or boot_slots!={int(r['address'],16):r['provider']for r in callback_assembly_references}:
        raise ValueError('inconsistent startup table references')
    record_references.extend(dict(address=hex(k),provider=n,C_source=initial_records.TABLE_SOURCE)for k,n in sorted(boot_slots.items()))
    callback_assembly_references.clear()
    emitted_callback_addresses=[int(row['address'],16) for row in record_references]
    if len(emitted_callback_addresses)!=len(callback_slots)or set(emitted_callback_addresses)!=set(callback_slots):
        raise ValueError('typed ROM callback inventory mismatch')
    emitted_vector_addresses=[int(row['address'],16)for row in vector_assembly_references]
    if len(emitted_vector_addresses)!=len(vector_slots)or set(emitted_vector_addresses)!=set(vector_slots):
        raise ValueError('typed interrupt vector staging inventory mismatch')
    vector_c_references=fixed_data.consume_live(out,spec,vector_assembly_references)if fixed_prefix else []
    for name in ['original-body.bin','flow_macros.inc','native_references.inc','native_api_tables.c','abi_checks.c']:
        shutil.copy2(native/name,out/name)
    emit_builtin_registry(body,base,out)
    api_registry=generate_api_registry(api_spec,out,spec,source_root)
    layout=(native/'subsystems.ld').read_text()
    layout,owned_fixed_C_data,fixed_data_layout_proof=whole_layout(layout,spec,c_address,alias_map,original_names,runtime,course_slots,dictionary_slots,configure_slots,count_slots,classify_slots,physical,fixed_idle,fixed_speech,fixed_power,fixed_prefix)
    script=out/'system-C.ld';script.write_text(layout,encoding='utf-8',newline='\n');objects=[];tc=config.TOOLCHAIN
    objects=whole_objects(out,source_root,spec,runtime,course_slots,dictionary_slots,configure_slots,count_slots,classify_slots,physical,callback_C_types,fixed_prefix,['prefix','prefix_tail','data'],modules)
    elf=out/'system-C.elf';binary=out/'system-C-body.bin'  
    run_linker(tc/'ld.lld.exe',['--emit-relocs','-T',str(script),'-Map='+str(out/'system-C.map'),*map(str,objects),'-o',str(elf)],out/'system-C-link.rsp')
    link_relocations=repair(elf)
    import soft_entry_audit
    soft_entry_audit.verify_link(spec,elf,config.TOOLCHAIN)
    import dictionary_pcm_transfer
    dictionary_pcm_transfer.verify_link(spec,elf)
    ram_report=fixed_ram.audit(spec,elf)
    if ram_report:elf.with_suffix(".ram.json").write_text(json.dumps(ram_report,indent=2)+"\n",encoding="utf8")
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    rebuilt=binary.read_bytes();found=symbols(elf,tc/'llvm-readelf.exe')
    tail_proof=rom_tail.verify(elf,body,rebuilt)
    compiler_integer_exports.verify(elf,spec,script)
    tail_proof['peripheral_ports']=mmio_ports.verify(elf,script)
    tail_proof['clock_display']=display_probe.verify(elf,out/'C/C-probe.elf')
    nls_usb_proof=nls_probe.verify(elf,body,rebuilt,out/'C/C-probe.elf')
    gui_bank_proof=gui_rom_data.verify(elf,body,rebuilt)if course_slots else None
    if course_slots:gui_bank_proof['ime_objects']=ime_owners.verify(elf,out/'C/C-probe.elf')
    if course_slots:gui_bank_proof['glyph_objects']=glyph_owners.verify(elf,out/'C/C-probe.elf')
    if course_slots:
        gui_bank_proof['window_fields']=window_probe.verify(elf,out/'C/C-probe.elf',c['window_fields'])
    app_bank_proof=rom_app_data.verify(elf,body,rebuilt)if course_slots else None
    if course_slots:app_bank_proof['launcher_objects']=launcher_probe.verify(elf,out/'C/C-probe.elf')
    media_storage=media_probe.verify(elf,body,rebuilt,out/'C/C-probe.elf') if course_slots else None
    audio_data_proof=audio_rom.verify(elf,body,rebuilt)
    format_data_proof=format_rom.verify(elf,body,rebuilt)
    ros_registry=ros_roots.verify(elf,body,rebuilt)
    ros_roots.compare(out,ros_registry,c['ros_registry'])
    initial_proof=initial_records.verify(elf,body,rebuilt,spec)
    record_proof=rom_calls.verify(elf,callback_C_types,rebuilt)
    format_data_proof['switches']=format_rom.switches(body,opcodes['entries'])
    audio_data_proof['legacy_switch']=audio_rom.legacy_switch(body,opcodes['entries'])
    dictionary_API_proof=verify_dictionary_API_link(body,base,rebuilt,found)
    from typed_dictionary_api import partition_font_matches
    font_literals,pending_ROM_matches=partition_font_matches(
        unclassified_ROM_matches,dictionary_API_proof,rebuilt,base,slots)
    fixed_data_definition_proof=None
    if owned_fixed_C_data:
        active=sorted(owned_fixed_C_data)
        fixed_data_definition_proof=dict(whole=verify_fixed_data_elf(elf,mode='whole',active_names=active),probe=verify_fixed_data_elf(out/'C/C-probe.elf',mode='probe',active_names=active),whole_layout=fixed_data_layout_proof,probe_layout=verify_fixed_data_layout((out/'C/C-probe.ld').read_text(encoding='utf-8'),mode='probe',active_names=active))
    if dictionary_slots:
        import dictionary_probe
        fixed_data_definition_proof['dictionary_tables']=dictionary_probe.compare(
            out,spec,rebuilt,base,c['dictionary_tables'])
    course_proof=courses.verify_course_registry(body,base,course_slots,source_root,out,found,rebuilt)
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
    assert found['native_reset']==found['native_system_ResetEntry']==struct.unpack_from('<I',rebuilt)[0]
    expected=bytearray(body)
    for at,value in changes.items():expected[at]=value
    low_file=out/'C/C-private.bin'
    private=low_file.read_bytes()
    assert sha(low_file)==reclaimed['sha256'] and 0<len(private)<=rt.EXTENT
    # ld.lld emits the same private C section in the full link. Require
    # exact equality of every byte, including zero padding up to the next ROM section.
    expected[rt.START-base:rt.END-base]=private.ljust(rt.EXTENT,b'\0')
    assert rebuilt[rt.START-base:rt.END-base]==expected[rt.START-base:rt.END-base]
    aux.verify_output(out,auxiliary,base,rebuilt,expected)
    ms.compare(out,media,base,rebuilt,expected)
    ms.requests.check_link(elf,out/'C/C-probe.elf',base,Image(rebuilt,base,0x2000e54,0x209a000,opcodes['entries']),found,request_proof)
    ms.family0.check_link(elf,out/'C/C-probe.elf',base,Image(rebuilt,base,0x2000e54,0x209a000,opcodes['entries']),found,immediate_value,nand0_proof)
    ms.physical.check_link(elf,out/'C/C-probe.elf',base,Image(rebuilt,base,0x2000e54,0x209a000,opcodes['entries']),found,physical_proof)
    ms.storage_check.check_link(elf,out/'C/C-probe.elf',base,Image(rebuilt,base,0x2000e54,0x209a000,opcodes['entries']),found,immediate_value,storage_proof)
    ms.fs_core_check.verify_link(elf,out/'C/C-probe.elf',base,body,rebuilt,found,Image,opcodes['entries'],fs_proof)
    power_proof=None
    if fixed_power:
        power_proof=power.verify_image(elf,out/'C/C-probe.elf',body,rebuilt,expected,opcodes['entries'],link_relocations)
    speech_proof=None
    if fixed_speech:
        speech_proof=speech.verify_image(elf,out/'C/C-probe.elf',body,rebuilt,expected,opcodes['entries'],link_relocations)
    idle_proof=None
    if fixed_idle:
        idle_proof=idle.verify_image(elf,out/'C/C-probe.elf',body,rebuilt,expected,opcodes['entries'],link_relocations)
    fixed_data_proof=fixed_data.validate(elf,rebuilt,body,spec)if fixed_prefix else None
    prefix_proof=None
    if fixed_prefix:
        prefix_proof=early.verify(elf,out/'C/C-probe.elf',body,rebuilt,expected,opcodes['entries'],link_relocations,source_root,out/'ROM-prefix-C-types')
    if rebuilt[:len(body)]!=expected:raise ValueError('unexpected changes outside audited references')
    for retained in retained_legacy:
        at=int(retained['address'],16)-base;raw=bytes.fromhex(retained['original_bytes'])
        if rebuilt[at:at+len(raw)]!=raw:raise ValueError('retained legacy soft CALL bytes changed')
    if rebuilt[int(c['address'],16)-base:]!=(out/'C/C-probe.bin').read_bytes():raise ValueError('final C layout differs from prelink')
    tx_retirement=tx_guard.verify(spec,memory,rebuilt,found,tx_incoming,pointer_names,source_root,out/'UART-retirement-types')
    header=bytearray(image[:64]);struct.pack_into('<I',header,20,len(rebuilt));struct.pack_into('<Q',header,24,checksum(rebuilt))
    target=out/'kernel-system-C.bin';target.write_bytes(header+rebuilt);validate_knl(target.read_bytes())
    target.with_suffix('.json').write_text(json.dumps({'output_sha256':sha(target),'symbols':{n:hex(a)for n,a in found.items()}},indent=2)+'\n',encoding='utf-8')
    report={'result':'PASS','input_sha256':sha(config.SOURCE),'output_sha256':sha(target),'C_profile_sha256':sha(profile),
        'ordinary_C_helpers_not_original_entries':c.get('C_support',{}),
        'typed_ROM_API_adapter_slots':len(API_adapters),'typed_ROM_API_adapter_C_types':API_adapter_types,
        'fixed_ROM_prefix':prefix_proof,
        'fixed_prefix_storage':fixed_data_proof,
        'fixed_clock_input_and_drawing_data':tail_proof,
        'fixed_fs_name_and_usb_data':nls_usb_proof,
        'fixed_GUI_font_IME_and_window_data':gui_bank_proof,
        'fixed_application_images_and_text':app_bank_proof,
        'fixed_fs_byte_arrays':media_storage,
        'fixed_audio_tables':audio_data_proof,
        'fixed_format_tables':format_data_proof,
        'fixed_startup_records':initial_proof,
        'fixed_callback_records':record_proof,
        'typed_ROM_callback_C_symbol_references':record_references,
        'fixed_ROS_registry':ros_registry,
        'uart_retired_native_jump':tx_retirement,
        'fs_low_byte_scanner_loop':verify_low_byte_scan(spec,memory,rebuilt,found,scan_edges),
        'C_functions_linked':len(destinations),'heap_headroom_bytes':0x2400000-base-len(rebuilt),'image_growth_bytes':len(rebuilt)-len(body),'C_code_start':c['address'],
        'entries_with_required_CPU_assembly_boundary':{f['name']:f['cpu_boundary']for f in spec['functions']if f.get('cpu_boundary')},
        'CPU_support':spec.get('cpu_support',[]),
        'C_sources_sha256':{n:sha(flat_sources(ROOT/'firmware-rebuild/src')/n)for n in sorted({f['source']for f in spec['functions']})},
        'C_headers_sha256':{p.name:sha(p)for p in sorted(source_root.glob('*.h'))},
        'C_data_sources_sha256':{n:sha(source_root/n)for n in
            all_C_data_sources(spec)},
        'C_data_source_root':str(source_root),
        'CRTL_API_slots_compiled_from_typed_C':6 if runtime else 0,
        'API_function_address_registry':api_registry,
        'heap_first':'0x2400000','native_initialized_RAM_end':'0x2395978','original_API_slot_addresses_preserved':True,'new_entry_trampolines':0,
        'C_relative_calls_audited':len(link_relocations),'C_relative_calls_corrected':sum(r['changed']for r in link_relocations),
        'reclaimed_C_text':reclaimed,'auxiliary_C_text':auxiliary,'media_C_text':media,'retired_FS_cache':fs_proof,'retired_storage':storage_proof,'retired_physical':physical_proof,'retired_family0':nand0_proof,'retired_usb_requests':request_proof,'old_implementations_retained':True,'unresolved_dynamic_references_exist':True,'whole_system_C_complete':False,
        'relocations':patches,'relocation_counts':dict(__import__('collections').Counter(p['kind']for p in patches)),
        'ROM_pointer_policy':'exact validated API/CRTL, independently catalogued GAL/USB CALL callbacks, separately typed hardware IRQ vectors, and exact SDK builtin and course AppEntry PFUN fields emitted by C registries; unclassified value matches are unchanged',
        'typed_ROM_callback_slots':len(callback_slots),'typed_ROM_callback_actual_C_contracts':callback_C_types,
        'typed_ROM_callback_assembly_symbol_references':callback_assembly_references,
        'typed_ROM_interrupt_vector_slots':len(vector_slots),'typed_ROM_interrupt_vector_actual_C_contracts':vector_C_types,
        'typed_ROM_interrupt_vector_actual_module_proof':vector_module_proof,
        'typed_ROM_interrupt_vector_assembly_symbol_references':vector_assembly_references,
        'typed_ROM_interrupt_vector_C_symbol_references':vector_c_references,
        'typed_ROM_builtin_app_slots':len(builtin_slots),'typed_ROM_builtin_app_actual_C_contracts':builtin_C_types,
        'typed_builtin_app_registry_C_proof':builtin_registry_proof,
        'typed_ROM_course_app_slots':len(course_slots),'typed_ROM_course_app_actual_C_contracts':course_types,
        'typed_course_app_registry_C_proof':course_proof,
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
        'fixed_IRAM_power':power_proof,
        'fixed_IRAM_speech':speech_proof,
        'fixed_IRAM_idle':idle_proof,
        'boot_copied_provider_reference_proof':boot_proof,'unqualified_low_transfers_left_unchanged':unqualified_low_calls,'low_numeric_immediates_left_unchanged':retained_low_numbers,
        'ROM_pointer_slots_validated':len(slots),'ROM_pointer_provenance':ROM_pointers,
        'dictionary_API_link_and_GBK_resource_proof':dictionary_API_proof,
        'ROM_raw_non_slot_matches':unclassified_ROM_matches,
        'ROM_GBK16_pixel_matches':font_literals,
        'unclassified_ROM_value_matches_unchanged':pending_ROM_matches,
        'unclassified_ROM_matches_require_semantic_audit_before_completion':bool(pending_ROM_matches),
        'scope':__doc__}
    (out/'system-C-build-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/system-linked')
    p.add_argument('--c-profile',type=Path);p.add_argument('--c-address',type=lambda x:int(x,0),default=0x2396000,help='C link base for private whole-image relocation checks; original bounds unchanged');a=p.parse_args()
    r=build(a.out,a.c_profile,a.c_address);print(json.dumps({k:v for k,v in r.items()if k not in ('relocations','scope')},indent=2))
if __name__=='__main__':main()
