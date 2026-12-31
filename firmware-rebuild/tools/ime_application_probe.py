import source_tree
from pathlib import Path
import subprocess,re,ast,json,os
from messagebox_integration_harness import config,F,R
from c33_assembly import symbols
from c33_link_relocations import repair
CODE=0x27c0000;STATE=0x270b000
def probe(out,n,source_name='ime_application.c'):
    A=Path(__file__).resolve().parent;out.mkdir(exist_ok=False);source=out/source_name;source.write_bytes((A/source.name).read_bytes())
    prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n'+next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets));h=out/'SDK.h';h.write_text(prefix)
    tc=config.TOOLCHAIN;obj=out/'ime_application.o';cmd=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(A),*source_tree.sources(F/'src').includes,'-I',os.environ['BBK9288S_SDK_INCLUDE'],'-include',str(h),'-c',str(source),'-o',str(obj)]
    p=subprocess.run(cmd,capture_output=True);(out/'compile.log').write_bytes(p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
    all_source=source.read_text()+(A/'ime_application.c').read_text()
    references=sorted(set(re.findall(r'\bnative_\w+\b',all_source)));references=[v for v in references if v in n]
    script=out/'application.ld';script.write_text('ENTRY(ime_test_setup) SECTIONS { . = '+hex(CODE)+'; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"application globals are caller-owned") /DISCARD/ : {*(.comment*) *(.note*) *(.llvm_addrsig)}}\n'+'\n'.join(k+' = '+hex(n[k])+';'for k in references)+'\nmemset = '+hex(n['native_runtime_memset'])+';\n')
    elf=out/'application.elf';binary=out/'application.bin';p=subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],capture_output=True);(out/'link.log').write_bytes(p.stdout+p.stderr)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace'))
    repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    return binary.read_bytes(),symbols(elf,tc/'llvm-readelf.exe')
