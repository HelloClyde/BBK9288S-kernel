"""Small genuine SDK application compiler, role-specific external symbols.
No product is linked, written or executed by this module.
"""
import source_tree
from pathlib import Path
import ast,hashlib,json,os,subprocess
import messagebox_integration_harness as D
from c33_assembly import symbols
from c33_link_relocations import repair
CODE=0x27c0000
STATE=0x270b000
REFS=('native_dictionary_SelectSource','native_dictionary_SourceSelectorProc','native_gui_help_Proc')

def probe(out,n):
    out.mkdir(exist_ok=False);F=D.F;tc=D.config.TOOLCHAIN
    source=F/'tools/dictionary_selector_application.c'
    prefix=next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf8')).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
    header=out/'SDK.h';header.write_text('#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+prefix+'\n#undef FN\n',encoding='utf8')
    obj=out/'application.o';argv=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes,'-include',str(header),'-c',str(source),'-o',str(obj)]
    result=subprocess.run(argv,capture_output=True);(out/'compile.log').write_bytes(result.stdout+result.stderr)
    (out/'compile-inputs.json').write_text(json.dumps(dict(argv=argv,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()),indent=2)+'\n')
    if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace'))
    assert all(name in n for name in REFS)
    script=out/'application.ld';script.write_text('ENTRY(selector_application_run) SECTIONS { . = '+hex(CODE)+'; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no writable test data") /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n'+'\n'.join(name+' = '+hex(n[name])+';'for name in REFS)+'\n')
    elf=out/'application.elf';binary=out/'application.bin';argv=[str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)]
    result=subprocess.run(argv,capture_output=True);(out/'link.log').write_bytes(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace'))
    repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True,capture_output=True)
    raw=binary.read_bytes();assert len(raw)<=0x3000
    return raw,symbols(elf,tc/'llvm-readelf.exe')
