import source_tree
from pathlib import Path
import subprocess,re,os
from messagebox_integration_harness import config,F,R
from c33_assembly import symbols
from c33_link_relocations import repair
CODE=0x27c0000;STATE=0x270b000
def probe(out,n):
 out.mkdir(exist_ok=False);A=Path(__file__).resolve().parent;source=out/'application.c';source.write_bytes((A/'menu_popup_application.c').read_bytes());obj=out/'application.o';tc=config.TOOLCHAIN;header=out/'SDK.h';header.write_text('#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n#define DL_DOWN\n#define GUI_TEXT_USE_SDK_FONT_TYPES\n#define GUI_TEXT_USE_SDK_DRAW_TYPES\n#define GUI_GC_USE_SDK_COLOR_TYPES\n#define GUI_LIFECYCLE_USE_SDK_IAL_TYPES\n/* The genuine SDK below supplies the complete tagged28B bitmap. The\n * private bitmap include otherwise repeats that definition; no bitmap\n * function is called by these7 source files. */\n#define NATIVE_GUI_BITMAP_H\n#include "sysCOMM.h"\n#include "ros33/ros33.h"\n#include "ros33/itron.h"\n#include "sysGUI.h"\n#include "gui/guiIal.h"\n#include "RT_table/RT_GUI.h"\n#include "gui_lifecycle_vbf.h"\n#include "gui_lifecycle_input.h"\n#include "basic_controls_abi.h"\n',encoding='utf8')
 cmd=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes,'-include',str(header),'-c',str(source),'-o',str(obj)]
 r=subprocess.run(cmd,capture_output=True);(out/'compile.log').write_bytes(r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(r.stderr.decode('utf8',errors='replace'))
 references=sorted(set(re.findall(r'\bnative_(?:gui|runtime)_\w+\b',source.read_text(encoding='utf8'))));references=[name for name in references if name in n]
 script=out/'application.ld';script.write_text('ENTRY(menu_test_setup) SECTIONS { . = '+hex(CODE)+'; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no test application writable globals") /DISCARD/ : {*(.comment*) *(.note*) *(.llvm_addrsig)}}\n'+'\n'.join(k+' = '+hex(n[k])+';'for k in references)+'\nmemset = '+hex(n['native_runtime_memset'])+';\n',encoding='utf8')
 elf=out/'application.elf';binary=out/'application.bin'
 r=subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],capture_output=True);(out/'link.log').write_bytes(r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(r.stderr.decode('utf8',errors='replace'))
 repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
 return binary.read_bytes(),symbols(elf,tc/'llvm-readelf.exe')
