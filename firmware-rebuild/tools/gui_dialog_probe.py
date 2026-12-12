"""Compile a test-only C callback for the real modal runtime, outside KNL."""
import json,subprocess
from pathlib import Path
from link_c_module import ROOT,config
from c33_assembly import symbols,sha
from c33_link_relocations import repair

def build(out,entries):
    out=Path(out)/'dialog-probe';out.mkdir(parents=True,exist_ok=True)
    source=ROOT/'firmware-rebuild/tests/fixtures/dialog_runtime_probe.c';obj=out/'callback.o'
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding',
        '-fno-builtin','-fno-stack-protector','-c',str(source),'-o',str(obj)],check=True)
    script=out/'callback.ld';address=0x27c0000
    text=['ENTRY(dialog_runtime_probe)','SECTIONS {',f'. = {address:#x};',
        '.text : { *(.text*) *(.rodata*) . = ALIGN(4); }',
        '.other : { *(.data*) *(.bss*) }','ASSERT(SIZEOF(.other) == 0, "test callback must have no BSS")',
        'ASSERT(. < 0x27c1000, "test callback overflow")',
        '/DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) }','}']
    for name in ['DefaultDialogProc','PostMessage','EndDialog','GetFocusChild','GetDlgCtrlID','GetDlgDefPushButton']:
        text.append(f'native_gui_{name} = {entries["native_gui_"+name]:#x};')
    script.write_text('\n'.join(text)+'\n',encoding='utf-8',newline='\n')
    elf=out/'callback.elf';binary=out/'callback.bin'
    subprocess.run([str(config.TOOLCHAIN/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True)
    repair(elf)
    subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    entry=symbols(elf,config.TOOLCHAIN/'llvm-readelf.exe')['dialog_runtime_probe']
    proof={'address':hex(address),'entry':hex(entry),'bytes':binary.stat().st_size,
        'source_sha256':sha(source),'binary_sha256':sha(binary),'part_of_firmware':False}
    (out/'callback.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8',newline='\n')
    return address,binary.read_bytes(),entry,proof
