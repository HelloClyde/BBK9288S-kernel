"""Actual SDK SetBrightness slot/type and complete production-object identity."""
import source_tree
from pathlib import Path
import hashlib,json,os,struct,subprocess,sys
R=Path(__file__).resolve().parents[2];F=R/'firmware-rebuild'
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=F/'build/lcd-brightness-SDK';O.mkdir(exist_ok=False)
prefix='''#define GUI_MENU_SUPPORT_USE_SDK_TYPES
#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES
#define DL_DOWN
#define GUI_TEXT_USE_SDK_FONT_TYPES
#define GUI_TEXT_USE_SDK_DRAW_TYPES
#define GUI_GC_USE_SDK_COLOR_TYPES
#define GUI_LIFECYCLE_USE_SDK_IAL_TYPES
#define NATIVE_GUI_BITMAP_H
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "gui/guiIal.h"
#include "RT_table/RT_GUI.h"
#include "gui_lifecycle_vbf.h"
#include "gui_lifecycle_input.h"
#include "basic_controls_abi.h"
'''
header=O/'SDK.h';header.write_text(prefix)
args=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes]
obj=O/'lcd_brightness.o';r=subprocess.run(args+['-include',str(header),'-c',str(source_tree.sources(F/'src').file('lcd_brightness.c')),'-o',str(obj)],capture_output=True);(O/'production.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
assert obj.read_bytes()==(F/'build/system-linked/C/lcd_brightness.o').read_bytes()
p=O/'positive.c';p.write_text(prefix+'#include "native_lcd_brightness.h"\n_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_SetBrightness),__typeof__(((T_GUI_RelocationTable*)0)->SetBrightness)),"actual SDK SetBrightness");\n_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,SetBrightness)==0x5b4,"actual SDK slot");\n')
r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/'positive.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
neg=[]
for label,decl in [('wide_parameter','void(*wrong)(unsigned)'),('signed_parameter','void(*wrong)(signed char)'),('nonvoid_return','unsigned(*wrong)(unsigned char)')]:
    p=O/(label+'.c');p.write_text(prefix+decl+';\n_Static_assert(__builtin_types_compatible_p(__typeof__(wrong),__typeof__(((T_GUI_RelocationTable*)0)->SetBrightness)),"negative SetBrightness ABI");\n')
    r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(r.stdout+r.stderr);assert r.returncode!=0 and b'static assertion failed'in r.stderr;neg.append(label)
assert struct.unpack_from('<I',config.SOURCE.read_bytes(),64+0x324+0x5b4)[0]==0x2039c80
report=dict(result='PASS_LCD_BRIGHTNESS_REAL_SDK_SLOT5B4_VOID_UNSIGNED_CHAR',positive_assertions=2,negative_rejected=neg,product_object_byte_identical=True,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest())
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
