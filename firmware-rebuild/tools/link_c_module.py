"""Link the recovered C functions at a different RAM address for QEMU only.

This is a relocation experiment, not part of the firmware or a device loader.
The tested RAM address lies outside the original image and original heap.
"""
from legacy_sources import flat_sources
from pathlib import Path
from llvm_response_link import run_linker
import fixed_ram
import dictionary_probe
import window_probe
import geometry_probe
import nls_probe
import usb_probe
import media_probe
import display_probe
import launcher_probe
import mmio_ports
import compiler_integer_exports
import ros_roots
import argparse,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config
from c33_assembly import symbols,sha
from c33_link_relocations import repair
from typed_fs_physical import module_data_sources

def validate_provider_imports(spec):
    """Reject numeric imports/builtin bindings that bypass recovered C."""
    ranges=[(int(f['start'],16),int(f['end'],16),f['name'])for f in spec['functions']]
    for f in spec['functions']:
        for alias in f.get('proven_runtime_entry_aliases',[]):
            start=int(alias,16);ranges.append((start,start+int(f['end'],16)-int(f['start'],16),f['name']+' actual boot runtime alias'))
    for namespace in ('imports','bindings'):
        for name,value in spec.get(namespace,{}).items():
            try:address=int(value,16)
            except ValueError:
                # Builtin aliases can resolve to a compiled C symbol instead
                # of pinning an obsolete numeric implementation address.
                if namespace=='bindings':continue
                raise ValueError('native imports must be numeric: '+name)
            owner=next((primary for first,last,primary in ranges if first<=address<last),None)
            if owner is not None:
                raise ValueError(f'native {namespace} {name} bypasses recovered C provider {owner}: {value}')

CPU_ONLY_KINDS=frozenset(('usb_halt3','usb_ie_set','usb_ie_clear'))

# Each CPU prefix must flow directly into the declared C body.
REGISTER_PREFIXES={
    'native_system_ResetEntry':('native_system_ResetEntry_body',26,'cold_reset'),
    'native_dictionary_OpenDictSelection':('native_dictionary_OpenDictSelection_body',2,'dict_selection_saved_kind'),
    'native_dictionary_ProcessSelectedText':('native_dictionary_ProcessSelectedTextWithState',2,'dict_text_saved_kind'),
    'native_dictionary_ProcessRelatedSelection':('native_dictionary_ProcessRelatedSelectionWithState',2,'dict_related_saved_line'),
    'native_input_GetGlyph':('native_input_GetGlyph_body',4,'glyph_implicit_gpr_arguments'),
}

def register_prefix_checks(function):
    name=function['name']
    boundary=function['cpu_boundary']
    if name not in REGISTER_PREFIXES:
        if boundary['kind'] in {x[2] for x in REGISTER_PREFIXES.values()}:
            raise ValueError('unknown register prefix: '+name)
        return []
    body,size,kind=REGISTER_PREFIXES[name]
    text='.c_'+name
    section='.c_body_'+name
    if boundary!={'kind':kind,'body':body,'body_section':section}:
        raise ValueError('unexpected register prefix binding: '+name)
    return [
        f' ASSERT(SIZEOF({text}) == {size} && ADDR({text}) == {name}, "register prefix size or start: {name}")',
        f' ASSERT(SIZEOF({section}) > 0 && ADDR({section}) == {body}, "missing or displaced register body: {name}")',
        f' ASSERT(ADDR({text}) + SIZEOF({text}) == ADDR({section}), "gap after register prefix: {name}")',
        f' ASSERT(LOADADDR({text}) + SIZEOF({text}) == LOADADDR({section}), "gap in register load addresses: {name}")',
    ]

def CPU_body_provider(function,functions):
    """A CPU frame may call one separately recovered ordinary C provider."""
    boundary=function['cpu_boundary']
    if 'fixed_prefix_entry'in function:
        import prefix_hardware as early
        early.require(function in early.PROFILE and early.REGIONS[function['name']][4],'timed ROM boundary')
        return None
    if 'fixed_wake_entry'in function:
        import iram_wake as wake
        wake.require(function in wake.PROFILE,'unexpected wake CPU contract')
        return None
    if 'fixed_speech_entry'in function:
        import iram_speech as speech
        if speech.cpu_operation(function):return None
        raise ValueError('unapproved fixed speech CPU boundary')
    if boundary['kind']in CPU_ONLY_KINDS:
        if set(boundary)!={'kind'}or function.get('return')!='void'or function.get('noreturn'):
            raise ValueError('CPU-only leaf must be void, potentially returning, and have no body fields')
        return None
    if 'body_provider'not in boundary:return boundary['body']
    if boundary['kind'].startswith('fault_'):
        import typed_fault_vectors as fault
        if function['name'] not in fault.CAT or function!=fault.provider(function['name']) or [f for f in functions if f['name']==fault.BODY]!=[fault.PROVIDER]:
            raise ValueError('fault entry must use the recovered C display provider')
        return fault.BODY
    if boundary['kind']not in ('usb_irq_register_frame','usb_task_register_frame'):
        raise ValueError('ordinary C body-provider schema requires a verified USB CPU frame')
    if 'body'in boundary or'body_section'in boundary:
        raise ValueError('ordinary C provider must not duplicate an internal body section')
    name=boundary['body_provider'];providers={f['name']:f for f in functions}
    if name==function['name']or name not in providers or providers[name].get('cpu_boundary'):
        raise ValueError('CPU body_provider must name a separate ordinary C provider')
    return name

def build(out,address=0x2700000,profile=None,image_link=False):
    out=Path(out).resolve()
    image_end=0x2000000+config.SOURCE.stat().st_size-64
    lower,upper=(0x2396000,0x2400000)if image_link else(0x2700000,0x27e0000)
    if not lower<=address<upper or address&3:raise ValueError('code address outside isolated scratch window or image/heap bounds')
    profile=Path(profile or ROOT/'firmware-rebuild/profiles/c-recovery-9288s.json').resolve();spec=json.loads(profile.read_text())
    validate_provider_imports(spec)
    compiler_integer_exports.owned(spec)
    import iram_idle as idle
    fixed_idle=idle.active(spec)
    import iram_speech as speech
    fixed_speech=speech.active(spec)
    import iram_power as power
    fixed_power=power.active(spec)
    import prefix_hardware as early
    fixed_prefix=early.active(spec)
    from typed_api_adapters import ordinary_C_support
    support=ordinary_C_support(spec)
    for f in spec['functions']:
        if f.get('cpu_boundary'):CPU_body_provider(f,spec['functions'])
    if any(f['source']not in {entry['source']for entry in spec['functions']}for f in spec.get('cpu_support',[])):
        raise ValueError('CPU support must belong to a compiled and hash-bound C source')
    if spec['source_sha256']!=sha(config.SOURCE):raise ValueError('C recovery source mismatch')
    if config.SOURCE.resolve().is_relative_to(out)or profile.is_relative_to(out):raise ValueError('output contains input')
    out.mkdir(parents=True,exist_ok=True);objects=[]
    readonly_sources=module_data_sources(spec)
    if set(readonly_sources)&{f['source']for f in spec['functions']}:raise ValueError('readonly data must not duplicate function TUs')
    # Keep input and link order stable while compiling independent translation units.
    import concurrent.futures, os
    files=sorted({f['source'] for f in spec['functions']} | set(readonly_sources))
    if len(set(Path(f).stem.casefold() for f in files))!=len(files):
        raise ValueError('overlapping C object names')
    def compile_file(filename):
        source=flat_sources(ROOT/'firmware-rebuild/src')/filename
        obj=out/(source.stem+'.o')
        subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
            *idle.compile_options(source),'-I',str(source.parent),'-c',str(source),'-o',str(obj)],check=True)
        return obj
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get('BBK9288S_C_JOBS','4'))) as pool:
        objects.extend(pool.map(compile_file,files))
    if fixed_speech:
        if any(p.name==speech.tables.OBJECT for p in objects):raise ValueError('duplicate IRAM tables')
        objects.append(speech.tables.compile_data(config.SOURCE,flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
        objects.sort(key=lambda p:p.name)
    window_data=window_probe.enabled(spec)
    if window_data:
        objects.append(window_probe.compile_object(config.SOURCE,
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
    launcher_data=launcher_probe.enabled(spec)
    if launcher_data:
        objects.append(launcher_probe.compile_object(config.SOURCE,
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
    dictionary_data=dictionary_probe.enabled(spec)
    if dictionary_data:
        objects.extend(dictionary_probe.compile_objects(
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
    fixed_tables=dictionary_probe.layout() if dictionary_data else ''
    if launcher_data:fixed_tables=launcher_probe.layout()+fixed_tables
    if window_data:fixed_tables=window_probe.layout()+fixed_tables
    display_data=display_probe.enabled(spec)
    if display_data:
        objects.append(display_probe.compile_object(config.SOURCE,
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
        fixed_tables=display_probe.layout()+fixed_tables
    media_data=media_probe.enabled(spec)
    if media_data:
        objects.extend(media_probe.compile_objects(config.SOURCE,
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
        fixed_tables+=''.join(media_probe.layout(i)for i in range(4))
    nls_data=nls_probe.enabled(spec)
    if nls_data:
        objects.append(nls_probe.compile_object(
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
        fixed_tables+=nls_probe.layout(nls_probe.TABLES[:7])
    geometry_data=geometry_probe.enabled(spec)
    if geometry_data:
        objects.append(geometry_probe.compile_object(
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
        fixed_tables+=geometry_probe.layout()
    if media_data:fixed_tables+=media_probe.layout(4)
    if nls_data:fixed_tables+=nls_probe.layout(nls_probe.TABLES[7:])
    if media_data:fixed_tables+=media_probe.layout(5)
    usb_data=usb_probe.enabled(spec)
    if usb_data:
        objects.append(usb_probe.compile_object(config.SOURCE,
            flat_sources(ROOT/'firmware-rebuild/src'),out,config.TOOLCHAIN/'clang.exe'))
        fixed_tables+=usb_probe.layout()
    registry_data=fixed_ram.active(spec)
    if registry_data:
        ros_roots.names(spec)
        directory=out/'ros'
        directory.mkdir(exist_ok=True)
        objects.append(ros_roots.compile_data(flat_sources(ROOT/'firmware-rebuild/src'),directory,config.TOOLCHAIN/'clang.exe'))
        fixed_tables+=ros_roots.probe_layout()
    lines=['ENTRY(native_usb_get_max_lun)','SECTIONS {',fixed_tables+fixed_ram.layout(spec),f' . = {address:#x};']
    reused=None
    if image_link:
        import reclaimed_text as rt
        import reclaimed_aux as aux
        import media_sections as ms
        lines.insert(2,''.join(ms.rule(i,address)for i in ms.EARLY)+rt.section(address)+''.join(ms.rule(i,address) for i in ms.ORDER[:4])+aux.section(address)+''.join(ms.rule(i,address) for i in ms.ORDER[4:]))
    for f in spec['functions']:
        if fixed_prefix and f['name']in early.REGIONS:continue
        if fixed_idle and f['name']==idle.NAME:continue
        if fixed_speech and f['name']in speech.REGIONS:continue
        if fixed_power and (f['name']==power.NAME or f['name']in power.wake.REGIONS):continue
        lines.append(f' .c_{f["name"]} : {{ *(.c_{f["name"]}) }}')
        if f.get('cpu_boundary'):
            if CPU_body_provider(f,spec['functions'])is not None and 'body_provider'not in f['cpu_boundary']:
                section=f['cpu_boundary']['body_section'];lines.append(f' {section} : {{ *({section}) }}')
                lines.extend(register_prefix_checks(f))
    for f in spec.get('cpu_support',[]):
        section=f['section'];lines.append(f' {section} : {{ *({section}) }}')
    lines+=[' .c_support : { *(.text*) *(.rodata*) . = ALIGN(4); }',
        ' .other : { *(.data*) *(.bss*) }',
        ' ASSERT(SIZEOF(.other) == 0, "unexpected C support section")',
        f' ASSERT(. < {upper:#x}, "C code exceeds allowed memory bounds")',
        ' /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) }','}']
    if media_data:lines.append(media_probe.FIELD.rstrip())
    lines+=[f'{name} = {at};'for name,at in mmio_ports.bindings(spec).items()]
    lines+=[f'{name} = {at};'for name,at in spec.get('imports',{}).items()]
    if fixed_idle:lines=[idle.layout('\n'.join(lines),False)]
    if fixed_power:lines=[power.layout('\n'.join(lines),False)]
    if fixed_speech:lines=[speech.layout('\n'.join(lines),False)]
    if fixed_prefix:lines=[early.layout('\n'.join(lines),False)]
    script=out/'C-probe.ld';script.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    elf=out/'C-probe.elf';binary=out/'C-probe.bin'
    run_linker(config.TOOLCHAIN/'ld.lld.exe',['--emit-relocs','-T',str(script),*map(str,objects),'-Map='+str(out/'C-probe.map'),'-o',str(elf)],out/'C-probe-link.rsp')
    relocations=repair(elf)
    import soft_entry_audit
    soft_entry_audit.verify_link(spec,elf,config.TOOLCHAIN)
    import dictionary_pcm_transfer
    dictionary_pcm_transfer.verify_link(spec,elf)
    ram_report=fixed_ram.audit(spec,elf)
    if ram_report:elf.with_suffix(".ram.json").write_text(json.dumps(ram_report,indent=2)+"\n",encoding="utf8")
    if fixed_idle:
        payload,low_idle=idle.inspect(elf,relocations)
        (out/'C-idle.bin').write_bytes(payload)
    strip=['--strip-all'] if not dictionary_data and (registry_data or geometry_data or nls_data or window_data) else []
    if window_data:
        strip.extend(window_probe.REMOVE)
        window_proof=window_probe.split(elf)
    if nls_data:
        strip.extend(nls_probe.REMOVE)
        nls_proof=nls_probe.split(elf)
    if geometry_data:
        strip.append(geometry_probe.REMOVE)
        geometry_proof=geometry_probe.split(elf)
    if launcher_data:
        strip.extend(launcher_probe.REMOVE)
        launcher_proof=launcher_probe.split(elf)
    if display_data:
        strip.extend(display_probe.REMOVE)
        display_proof=display_probe.split(elf)
    if media_data:
        strip.extend(media_probe.REMOVE)
        media_proof=media_probe.split(elf)
    if usb_data:
        strip.extend(usb_probe.REMOVE)
        usb_proof=usb_probe.split(elf)
    if registry_data:strip.append('--remove-section=.ros_roots')
    if registry_data:
        registry_proof=ros_roots.split(elf)
    if dictionary_data:
        fragment_proof=dictionary_probe.split(elf,binary,spec,config.TOOLCHAIN/'llvm-objcopy.exe',strip)
    else:
        subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),*strip,'-O','binary',str(elf),str(binary)],check=True)
    if fixed_prefix:prefix_entries=early.split(binary)
    if fixed_power:
        power_code,power_metadata=power.inspect(elf,relocations,isolated=not image_link)
        (out/'C-power.bin').write_bytes(power_code)
        power.split_probe(binary,power_code)
    if fixed_speech:
        speech_code,speech_metadata=speech.inspect(elf,relocations,isolated=not image_link)
        (out/'C-speech.bin').write_bytes(speech_code)
        speech.extract_probe(binary,speech_code)
    if fixed_idle:idle.split_probe(binary,payload,ms.ORIGIN if image_link else address)
    if image_link:
        # Retain the full ELF and keep both load ranges independently hashable.
        flat=binary.read_bytes()
        low=out/'C-private.bin'
        subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'--only-section=.c_reused','-O','binary',str(elf),str(low)],check=True)
        cursor=0
        for i in ms.EARLY:
            a,z=ms.REGIONS[i][:2]
            assert cursor<=a-ms.ORIGIN and not any(flat[cursor:a-ms.ORIGIN])
            (out/ms.filename(i)).write_bytes(flat[a-ms.ORIGIN:z-ms.ORIGIN])
            cursor=z-ms.ORIGIN
        assert cursor<=rt.START-ms.ORIGIN and not any(flat[cursor:rt.START-ms.ORIGIN])
        all_sections=flat
        flat=flat[rt.START-ms.ORIGIN:]
        fragment=low.read_bytes()
        split=address-rt.START
        assert 0<len(fragment)<=rt.EXTENT and len(flat)>split
        second=aux.extract(elf,config.TOOLCHAIN,flat,rt.START)
        cut=aux.START-rt.START
        assert flat.startswith(fragment)
        cursor=len(fragment)
        for i in ms.ORDER:
            a,z=ms.REGIONS[i][:2]
            if i==ms.PLAYER_REGIONS:
                assert cursor==cut
                cursor=cut+second['bytes']
            assert cursor<=a-rt.START
            assert not any(flat[cursor:a-rt.START])
            (out/ms.filename(i)).write_bytes(flat[a-rt.START:z-rt.START])
            cursor=z-rt.START
        assert cursor<split and not any(flat[cursor:split])
        binary.write_bytes(flat[split:])
        reused=dict(address=hex(rt.START),bytes=len(fragment),sha256=sha(low),unoccupied=rt.EXTENT-len(fragment))
    found=symbols(elf,config.TOOLCHAIN/'llvm-readelf.exe')
    entries={f['name']:hex(found[f['name']])for f in spec['functions']}
    if image_link:media=ms.seal(all_sections,ms.ORIGIN,entries)
    for name,at in entries.items():
        if fixed_prefix and name in early.REGIONS:
            early.require(int(at,16)==early.REGIONS[name][0],'fixed ROM address')
            continue
        if fixed_power and name==power.NAME:
            if int(at,16)!=power.VMA:raise ValueError('incorrect staged C power address')
            continue
        if fixed_power and name in power.wake.REGIONS:
            if int(at,16)!=power.wake.REGIONS[name][0]:raise ValueError('wrong wake address')
            continue
        if fixed_speech and name in speech.REGIONS:
            if int(at,16)!=speech.REGIONS[name][0]:raise ValueError('wrong speech entry')
            continue
        if fixed_idle and name==idle.NAME:
            if int(at,16)!=idle.VMA:raise ValueError('wrong boot-copied C idle entry')
            continue
        if address<=int(at,16)<address+binary.stat().st_size:continue
        if not image_link or ms.owner(int(at,16)) is None or name not in ms.names(ms.owner(int(at,16))):
            raise ValueError('C function outside verified image sections: '+name)
    body_names=[CPU_body_provider(f,spec['functions'])for f in spec['functions']if f.get('cpu_boundary')]
    bodies={name:hex(found[name])for name in body_names if name is not None}
    labels={n:hex(found[n])for f in spec['functions']for n in f.get('cpu_boundary',{}).get('labels',[])}
    labels.update({f['name']:hex(found[f['name']])for f in spec.get('cpu_support',[])})
    C_support={name:hex(found[name])for name in support}
    if not all(address<=int(at,16)<address+binary.stat().st_size for at in C_support.values()):
        raise ValueError('ordinary C helper outside linked module')
    report={'result':'PASS','C_readonly_data_sources_sha256':{n:sha(flat_sources(ROOT/'firmware-rebuild/src')/n)for n in readonly_sources},'C_support':C_support,'address':hex(address),'bytes':binary.stat().st_size,'symbols':entries,'C_bodies':bodies,'CPU_labels':labels,
        'sha256':sha(binary),'profile_sha256':sha(profile),'relative_calls_corrected':sum(r['changed']for r in relocations),
        'purpose':'linked image C code'if image_link else'isolated QEMU relocation experiment only; not in firmware image'}
    if nls_data:report['filename_tables']=nls_proof
    if geometry_data:report['nand_geometry']=geometry_proof
    compiler_integer_exports.verify(elf,spec,script)
    if mmio_ports.active(spec):report['peripheral_ports']=mmio_ports.verify(elf,script)
    if launcher_data:report['launcher_fields']=launcher_proof
    if display_data:report['clock_fields']=display_proof
    if media_data:report['media_fields']=media_proof
    if usb_data:report['usb_descriptors']=usb_proof
    if registry_data:report['ros_registry']=registry_proof
    if window_data:report['window_fields']=window_proof
    if dictionary_data:report['dictionary_tables']=fragment_proof
    if fixed_idle:report['fixed_IRAM_idle']=low_idle
    if fixed_speech:report['fixed_IRAM_speech']=speech_metadata
    if fixed_power:report['fixed_IRAM_power']=power_metadata
    if fixed_prefix:report['fixed_ROM_prefix']=prefix_entries
    if reused:report.update(private_text=reused,auxiliary_text=second,media_text=media)
    binary.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n');return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/C-relocated')
    p.add_argument('--address',type=lambda s:int(s,0),default=0x2700000);p.add_argument('--profile',type=Path)
    a=p.parse_args();print(json.dumps(build(a.out,a.address,a.profile),indent=2))
if __name__=='__main__':main()
