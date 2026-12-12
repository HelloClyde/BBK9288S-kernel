"""Test-only CPU register task and actual interrupt return label."""
from pathlib import Path
import subprocess
from c33_link_relocations import repair
from c33_assembly import symbols
CODE=0x27d0000
def load(reg,value):
    low=value&63;low=low if low<32 else low-64
    return f'ext {(value>>19)&8191}\next {(value>>6)&8191}\nld.w %r{reg}, {low}\n'
def build(out,tc,psr):
    out=Path(out);out.mkdir(exist_ok=False)
    asm=load(0,0x11223344)+'ld.w %alr, %r0\n'+load(0,0x55667788)+'ld.w %ahr, %r0\n'
    expected=[(0x13579bdf^(i*0x01010101))&0xffffffff for i in range(16)];expected[4]=psr;expected[15]=0
    for i in range(16):asm+=load(i,expected[i])
    asm+='ld.w %psr, %r4\n.globl irq70_test_resume\nirq70_test_resume:\nnop\njp irq70_test_resume\n'
    source=out/'probe.c';source.write_text('__attribute__((used,naked,section(".irq70_probe"))) void irq70_test_start(void){__asm__ volatile('+repr(asm).replace("'",'"')+');}\n')
    obj=out/'probe.o';cmd=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-c',str(source),'-o',str(obj)];run=subprocess.run(cmd,capture_output=True);(out/'compile.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr
    script=out/'probe.ld';script.write_text('ENTRY(irq70_test_start) SECTIONS { . = '+hex(CODE)+'; .text : { *(.irq70_probe) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no hidden fixture state") /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
    elf=out/'probe.elf';binary=out/'probe.bin';subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    return binary.read_bytes(),symbols(elf,tc/'llvm-readelf.exe'),expected+[0x11223344,0x55667788]
