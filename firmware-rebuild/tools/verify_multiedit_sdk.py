import source_tree
from pathlib import Path
import hashlib,json,subprocess,sys,os
R=Path(__file__).resolve().parents[2];F=R/'firmware-rebuild'
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
out=F/'build/multiedit-SDK';out.mkdir(parents=True,exist_ok=True)
prefix='''#define DL_DOWN
#define GUI_TEXT_USE_SDK_FONT_TYPES
#define GUI_TEXT_USE_SDK_DRAW_TYPES
#define GUI_GC_USE_SDK_COLOR_TYPES
#define GUI_MENU_SUPPORT_USE_SDK_TYPES
#define NATIVE_GUI_BITMAP_H
#define NATIVE_GUI_SCROLL_INFO_SDK_DEFINED
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include "native_gui_multiedit_private.h"
int native_gui_multiedit_Proc(int,int,unsigned,unsigned);
'''
checks='''_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_DrawHVDotLine),__typeof__(((T_GUI_RelocationTable*)0)->DrawHVDotLine)),"SDK dotted line type");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_ReverseScr),__typeof__(((T_GUI_RelocationTable*)0)->ReverseScr)),"SDK inversion type");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_multiedit_Proc),T_GUI_WndProc),"SDK window callback type");
_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,DrawHVDotLine)==0x408,"actual original dotted-line slot");
_Static_assert(__builtin_offsetof(T_GUI_RelocationTable,ReverseScr)==0x594,"actual original inversion slot");
_Static_assert(sizeof(T_WORD)==4 && sizeof(void*)==4 && sizeof(short)==2,"pinned C33 scalar widths");
_Static_assert(sizeof(Rect)==16 && sizeof(Rect)==sizeof(T_GUI_Rect),"private rectangle value transport");
_Static_assert(__builtin_offsetof(Rect,left)==__builtin_offsetof(T_GUI_Rect,left) && __builtin_offsetof(Rect,top)==__builtin_offsetof(T_GUI_Rect,top) && __builtin_offsetof(Rect,right)==__builtin_offsetof(T_GUI_Rect,right) && __builtin_offsetof(Rect,bottom)==__builtin_offsetof(T_GUI_Rect,bottom),"rectangle wire layout");
'''
conditions=[('positive',''),
 ('wrong-HDC','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_ReverseScr),void(*)(unsigned,int,int,int,int)),"unsigned HDC rejected");'),
 ('wrong-BOOL','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_DrawHVDotLine),void(*)(int,int,int,int,int)),"signed BOOL rejected");'),
 ('wrong-arity','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_DrawHVDotLine),void(*)(int,int,int,int)),"missing stack argument rejected");'),
 ('wrong-message','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_multiedit_Proc),int(*)(int,unsigned,unsigned,unsigned)),"unsigned callback message rejected");')]
cc=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(Path(os.environ['BBK9288S_SDK_INCLUDE'])),*source_tree.sources(F/'src').includes]
rows=[]
for name,extra in conditions:
    p=out/(name+'.c');p.write_text(prefix+checks+extra,encoding='utf8')
    run=subprocess.run(cc+['-fsyntax-only',str(p)],capture_output=True)
    (out/(name+'.log')).write_bytes(run.stdout+run.stderr)
    assert(run.returncode==0)==(name=='positive'),(name,run.stderr)
    if name!='positive':assert b'static assertion failed'in run.stderr
    rows.append({'probe':name,'exit':run.returncode,'expected_rejection':name!='positive'})
forced=out/'actual-SDK.h';forced.write_text(prefix+checks,encoding='utf8');objects=[]
for name in ('gui_multiedit_metrics.c','gui_multiedit_lines.c','gui_edit_support.c','gui_multiedit_viewport.c','gui_multiedit_text.c','gui_multiedit_paint.c','gui_multiedit_navigation.c','gui_packed_operations.c','gui_multiedit_gdi.c','gui_multiedit_proc.c'):
    obj=out/Path(name).with_suffix('.o');run=subprocess.run(cc+['-include',str(forced),'-c',str(source_tree.sources(F/'src').file(name)),'-o',str(obj)],capture_output=True)
    (out/(name+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,(name,run.stderr)
    assert obj.read_bytes()==(F/'build/system-linked/C'/obj.name).read_bytes(),name
    objects.append({'TU':name,'forced_actual_SDK_object_sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'production_object_byte_equal':True})
report={'result':'PASS_THREE_EXACT_SDK_CONTRACTS_LAYOUT_AND_TEN_PRODUCTION_OBJECTS','probes':rows,'objects':objects,'main_Proc_selected':True,'main_Proc_runtime_validation_separate':True,'whole_system_C_complete':False}
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
