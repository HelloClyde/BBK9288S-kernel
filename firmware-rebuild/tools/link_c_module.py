"""Link the recovered C functions at a different RAM address for QEMU only.

This is a relocation experiment, not part of the firmware or a device loader.
The tested RAM address lies outside the original image and original heap.
"""
from pathlib import Path
from llvm_response_link import run_linker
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

def CPU_body_provider(function,functions):
    """A CPU frame may call one separately recovered ordinary C provider."""
    boundary=function['cpu_boundary']
    if boundary['kind']in CPU_ONLY_KINDS:
        if set(boundary)!={'kind'}or function.get('return')!='void'or function.get('noreturn'):
            raise ValueError('CPU-only leaf must be void, potentially returning, and have no body fields')
        return None
    if 'body_provider'not in boundary:return boundary['body']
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
    for filename in sorted({f['source']for f in spec['functions']}|set(readonly_sources)):
        source=ROOT/'firmware-rebuild/src'/filename;obj=out/(source.stem+'.o');objects.append(obj)
        subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
            '-I',str(source.parent),'-c',str(source),'-o',str(obj)],check=True)
    lines=['ENTRY(native_usb_get_max_lun)','SECTIONS {',f' . = {address:#x};']
    for f in spec['functions']:
        lines.append(f' .c_{f["name"]} : {{ *(.c_{f["name"]}) }}')
        if f.get('cpu_boundary'):
            if CPU_body_provider(f,spec['functions'])is not None and 'body_provider'not in f['cpu_boundary']:
                section=f['cpu_boundary']['body_section'];lines.append(f' {section} : {{ *({section}) }}')
    for f in spec.get('cpu_support',[]):
        section=f['section'];lines.append(f' {section} : {{ *({section}) }}')
    lines+=[' .c_support : { *(.text*) *(.rodata*) . = ALIGN(4); }',
        ' .other : { *(.data*) *(.bss*) }',
        ' ASSERT(SIZEOF(.other) == 0, "unexpected C support section")',
        f' ASSERT(. < {upper:#x}, "C code exceeds allowed memory bounds")',
        ' /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) }','}']
    lines+=[f'{name} = {at};'for name,at in spec['bindings'].items()]
    lines+=[f'{name} = {at};'for name,at in spec.get('imports',{}).items()]
    script=out/'C-probe.ld';script.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    elf=out/'C-probe.elf';binary=out/'C-probe.bin'
    run_linker(config.TOOLCHAIN/'ld.lld.exe',['--emit-relocs','-T',str(script),*map(str,objects),'-Map='+str(out/'C-probe.map'),'-o',str(elf)],out/'C-probe-link.rsp')
    relocations=repair(elf)
    subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    found=symbols(elf,config.TOOLCHAIN/'llvm-readelf.exe')
    entries={f['name']:hex(found[f['name']])for f in spec['functions']}
    if not all(address<=int(at,16)<address+binary.stat().st_size for at in entries.values()):raise ValueError('C function outside RAM probe')
    body_names=[CPU_body_provider(f,spec['functions'])for f in spec['functions']if f.get('cpu_boundary')]
    bodies={name:hex(found[name])for name in body_names if name is not None}
    labels={n:hex(found[n])for f in spec['functions']for n in f.get('cpu_boundary',{}).get('labels',[])}
    labels.update({f['name']:hex(found[f['name']])for f in spec.get('cpu_support',[])})
    C_support={name:hex(found[name])for name in support}
    if not all(address<=int(at,16)<address+binary.stat().st_size for at in C_support.values()):
        raise ValueError('ordinary C helper outside linked module')
    report={'result':'PASS','C_readonly_data_sources_sha256':{n:sha(ROOT/'firmware-rebuild/src'/n)for n in readonly_sources},'C_support':C_support,'address':hex(address),'bytes':binary.stat().st_size,'symbols':entries,'C_bodies':bodies,'CPU_labels':labels,
        'sha256':sha(binary),'profile_sha256':sha(profile),'relative_calls_corrected':sum(r['changed']for r in relocations),
        'purpose':'linked image C code'if image_link else'isolated QEMU relocation experiment only; not in firmware image'}
    binary.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n');return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/C-relocated')
    p.add_argument('--address',type=lambda s:int(s,0),default=0x2700000);p.add_argument('--profile',type=Path)
    a=p.parse_args();print(json.dumps(build(a.out,a.address,a.profile),indent=2))
if __name__=='__main__':main()
