"""Build caller-owned augmented ELF probes; no private source/module paths.

The 678-case expression exercise uses these test modules, never firmware
payloads. Base modules and profile are explicit arguments. GDB PC bridging
is absent. Original base-module hashes and real CALL targets are reported.
"""
from pathlib import Path
import gzip,hashlib,json,re,subprocess
from test_c_recovery import ROOT,config
from c33_assembly import symbols,sha
from c33_link_relocations import repair
from native_flow import Image
from link_c_module import validate_provider_imports
from test_integer_builtin_expressions import ALIASES,PROBES
from integer_oracle_common import OLD

def prepare_modules(base_modules,profile,out,opcode_entries,source=None):
    """base_modules: two {label, directory} mappings containing C-probe artifacts."""
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    spec=json.loads(Path(profile).read_text());validate_provider_imports(spec)
    import compiler_integer_exports as integer
    if ALIASES!=integer.EXPORTS or not integer.owned(spec):
        raise ValueError('integer compiler export mapping')
    source=Path(source or ROOT/'firmware-rebuild/tests/fixtures/integer_compiler_expression_probe.c')
    flags=['--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector']
    obj=out/'integer_compiler_expression_probe.o';asm=out/'integer_compiler_expression_probe.s'
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'),*flags,'-c',str(source),'-o',str(obj)],check=True)
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'),*flags,'-S',str(source),'-o',str(asm)],check=True)
    modules=[]
    for item in base_modules:
        old=Path(item['directory']);meta=json.loads((old/'C-probe.json').read_text());base=int(meta['address'],16)
        if sha(old/'C-probe.bin')!=meta['sha256']:raise ValueError('stale base module')
        target=out/item['label'];target.mkdir(exist_ok=True)
        if target.resolve()==old.resolve():raise ValueError('output overwrites base module')
        script_text=(old/'C-probe.ld').read_text()
        integer.verify(old/'runtime_integer.o',spec)
        integer.verify(old/'C-probe.elf',spec,old/'C-probe.ld')
        script=target/'probe.ld';script.write_text(script_text);elf=target/'probe.elf';binary=target/'probe.bin'
        import window_probe
        import dictionary_probe, geometry_probe, ros_roots, fixed_ram, nls_probe, usb_probe, media_probe, display_probe, launcher_probe
        from llvm_response_link import run_linker
        inputs=sorted(old.glob('*.o'))
        tables=dictionary_probe.enabled(spec)
        if tables:
            inputs.extend(old/'dictionary'/k.object_file for k in dictionary_probe.TABLES)
            contract=meta['dictionary_tables']
            if sha(old/dictionary_probe.FILENAME)!=contract['sha256']:
                raise ValueError('stale dictionary module')
        strip=[]
        window=window_probe.enabled(spec)
        if window:
            inputs.append(window_probe.object_path(old))
            strip.extend(window_probe.REMOVE)
            window_probe.compare(old/'C-probe.elf',meta['window_fields'])
        launcher=launcher_probe.enabled(spec)
        if launcher:
            inputs.append(launcher_probe.object_path(old))
            strip.extend(launcher_probe.REMOVE)
            launcher_probe.compare(old/'C-probe.elf',meta['launcher_fields'])
        display=display_probe.enabled(spec)
        if display:
            inputs.append(display_probe.object_path(old))
            strip.extend(display_probe.REMOVE)
            display_probe.compare(old/'C-probe.elf',meta['clock_fields'])
        media=media_probe.enabled(spec)
        if media:
            inputs.extend(media_probe.object_paths(old))
            strip.extend(media_probe.REMOVE)
            media_probe.compare(old/'C-probe.elf',meta['media_fields'])
        nls=nls_probe.enabled(spec)
        if nls:
            inputs.append(nls_probe.object_path(old))
            strip.extend(nls_probe.REMOVE)
            nls_probe.compare(old/'C-probe.elf',meta['filename_tables'])
        geometry=geometry_probe.enabled(spec)
        registry=fixed_ram.active(spec)
        if geometry:
            inputs.append(geometry_probe.object_path(old))
            strip.append(geometry_probe.REMOVE)
            if meta['nand_geometry']!=geometry_probe.contract() or sha(old/geometry_probe.FILENAME)!=meta['nand_geometry']['sha256']:
                raise ValueError('stale geometry module')
        usb=usb_probe.enabled(spec)
        if usb:
            inputs.append(usb_probe.object_path(old))
            strip.extend(usb_probe.REMOVE)
            usb_probe.compare(old/'C-probe.elf',meta['usb_descriptors'])
        if registry:
            ros_roots.names(spec)
            inputs.append(old/'ros/ros_roots.o')
            strip.append('--remove-section=.ros_roots')
            if sha(old/ros_roots.FRAGMENT)!=meta['ros_registry']['sha256']:
                raise ValueError('stale ROS module')
        run_linker(config.TOOLCHAIN/'ld.lld.exe',
                   ['--emit-relocs','-T',str(script),*map(str,inputs),str(obj),
                    '-Map='+str(target/'probe.map'),'-o',str(elf)],target/'probe-link.rsp')
        repair(elf)
        integer.verify(elf,spec,script)
        import mmio_ports
        if mmio_ports.active(spec):mmio_ports.verify(elf,script)
        if launcher and launcher_probe.split(elf)!=meta['launcher_fields']:
            raise ValueError('launcher fragment mismatch')
        if window and window_probe.split(elf)!=meta['window_fields']:
            raise ValueError('window fragment mismatch')
        if display and display_probe.split(elf)!=meta['clock_fields']:
            raise ValueError('display fragment mismatch')
        if media and media_probe.split(elf)!=meta['media_fields']:
            raise ValueError('settings/media fragment mismatch')
        if usb and usb_probe.split(elf)!=meta['usb_descriptors']:
            raise ValueError('USB descriptor fragment mismatch')
        if nls and nls_probe.split(elf)!=meta['filename_tables']:
            raise ValueError('NLS fragment mismatch')
        if geometry and geometry_probe.split(elf)!=meta['nand_geometry']:
            raise ValueError('geometry fragment mismatch')
        if registry and ros_roots.split(elf)!=meta['ros_registry']:
            raise ValueError('ROS fragment mismatch')
        if tables:
            # The entry code is the last loaded region. The augmented ELF
            # can also include IRAM and low reused code. Select the high
            # region at its linked address for the expression-only guest.
            dictionary_probe.split(elf,binary,spec,config.TOOLCHAIN/'llvm-objcopy.exe',strip)
            from elftools.elf.elffile import ELFFile
            with elf.open('rb') as stream:
                code=ELFFile(stream)
                sections=[s for s in code.iter_sections() if s['sh_type']=='SHT_PROGBITS'
                          and s['sh_flags']&2 and s['sh_addr']>=base and s.data_size]
                size=max(s['sh_addr']+s.data_size for s in sections)-base
                region=binary.read_bytes()[-size:]
                if len(region)!=size or min(s['sh_addr']for s in sections)!=base:
                    raise ValueError('invalid integer probe range')
                for s in sections:
                    pos=s['sh_addr']-base
                    if region[pos:pos+s.data_size]!=s.data():
                        raise ValueError('integer probe section offset')
            binary.write_bytes(region)
        else:
            subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),*(['--strip-all',*strip] if strip else []),'-O','binary',str(elf),str(binary)],check=True)
        found=symbols(elf,config.TOOLCHAIN/'llvm-readelf.exe');memory=Image(binary.read_bytes(),base,base,base+binary.stat().st_size,opcode_entries);calls=[]
        for name,(alias,signed,remainder)in PROBES.items():
            assert found[alias]==found[ALIASES[alias]]
            flow=memory.trace(found[name]);expected=found[ALIASES[alias]]
            assert expected in flow['calls']and not set(flow['calls'])&set(OLD)
            calls.append({'probe':name,'builtin_alias':alias,'provider':ALIASES[alias],'target':hex(expected),'sites':flow['calls'][expected]})
        base_memory=Image((old/'C-probe.bin').read_bytes(),base,base,base+int(meta['bytes']),opcode_entries);actual=[]
        for caller,provider in [('native_gui_PostMessage','native_runtime_signed_remainder'),('native_gui_block_free','native_runtime_signed_divide')]:
            at=int(meta['symbols'][caller],16);callee=int(meta['symbols'][provider],16);flow=base_memory.trace(at)
            assert callee in flow['calls']and not set(flow['calls'])&set(OLD)
            actual.append({'caller':caller,'provider':provider,'target':hex(callee),'sites':flow['calls'][callee],'exact_base_module_sha256':meta['sha256']})
        modules.append({'label':item['label'],'base':base,'binary':str(binary),'ELF':str(elf),'sha256':sha(binary),'lookup':found,'compiler_calls':calls,'actual_base_C_callers':actual})
    assert len(modules)==2
    report={'result':'PASS_STATIC_LINKAGE','source_sha256':sha(source),'profile_sha256':sha(Path(profile)),'augmented_test_modules_not_firmware':True,'no_QEMU_executed':True,'no_PC_transfer_bridge':True,'modules':modules}
    (out/'builtin-probe-linkage.json').write_text(json.dumps(report,indent=2)+'\n')
    return report
