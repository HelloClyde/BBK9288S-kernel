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
    for alias,provider in ALIASES.items():
        if alias in spec['bindings']and spec['bindings'][alias]!=provider:raise ValueError('incorrect builtin alias '+alias)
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
        for alias,provider in ALIASES.items():
            if not re.search(r'(?m)^'+re.escape(alias)+r'\s*=',script_text):script_text+='\n'+alias+' = '+provider+';\n'
        script=target/'probe.ld';script.write_text(script_text);elf=target/'probe.elf';binary=target/'probe.bin'
        subprocess.run([str(config.TOOLCHAIN/'ld.lld.exe'),'--emit-relocs','-T',str(script),*map(str,sorted(old.glob('*.o'))),str(obj),'-Map='+str(target/'probe.map'),'-o',str(elf)],check=True)
        repair(elf);subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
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
