"""Actual S1C33 SDK public/operation contracts and source-byte identity."""
import source_tree
from pathlib import Path
import hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'));import config
S=Path(os.environ['BBK9288S_SDK_INCLUDE']);O=F/'build/gui-lifecycle-SDK';O.mkdir(parents=True,exist_ok=True)
prefix='''#define DL_DOWN
#define GUI_TEXT_USE_SDK_FONT_TYPES
#ifndef GUI_TOOLBAR_USE_SDK_EXTENT
#define GUI_TOOLBAR_USE_SDK_EXTENT 1
#endif
#define GUI_TEXT_USE_SDK_DRAW_TYPES
#define GUI_GC_USE_SDK_COLOR_TYPES
#define GUI_LIFECYCLE_USE_SDK_IAL_TYPES
/* The genuine SDK below supplies the complete tagged28B bitmap. The
 * private bitmap include otherwise repeats that definition; no bitmap
 * function is called by these7 source files. */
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
data=json.loads((F/'profiles/typed-gui-lifecycle-callbacks-9288s.json').read_text());checks=[]
for row in data['slots']:
 field=row['typed_field'];checks.append('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+row['provider']+'),__typeof__((('+field['record']+'*)0)->'+field['field']+')),"SDK '+field['field']+'");')
for name in ('InitGUI','TerminateGUI'):checks.append('_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_'+name+'),__typeof__(((T_GUI_RelocationTable*)0)->'+name+')),"SDK '+name+'");')
checks+=['_Static_assert(sizeof(T_BOOL)==4 && sizeof(T_WORD)==4,"SDK primitive ABI");','_Static_assert(sizeof(T_IAL_Input)==56 && __builtin_offsetof(T_IAL_Input,WaitEvent)==52,"real SDK input record");']
checks+=['_Static_assert(__builtin_types_compatible_p(native_proc4,T_GUI_WndProc),"actual SDK int4 callback, no same-width substitute");',
 '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_lifecycle_InitializeInputDriver),__typeof__(&fnIAL_InitInput)),"actual SDK IAL init");',
 '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_lifecycle_InputPointerInitNoop),__typeof__(&fnIHL_InitMouse)),"actual SDK mouse init");',
 '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_lifecycle_InputKeyboardInitialize),__typeof__(&fnIHL_InitKeyboard)),"actual SDK keyboard init");']
cc=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(S),*source_tree.sources(F/'src').includes]
env=dict(os.environ)
for k in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR'):env.pop(k,None)
negative=[('signed-bool','int (*Wrong)(void)','__typeof__(((T_GUI_RelocationTable*)0)->InitGUI)'),('unsigned-keyboard','const unsigned char *(*Wrong)(void)','__typeof__(((T_IAL_Input*)0)->GetKeyboardState)'),('unsigned-width','unsigned (*Wrong)(T_GUI_LogFont*,T_GUI_DevFont*,const unsigned char*,int)','__typeof__(((T_GUI_FontOps*)0)->get_char_width)'),('mutable-bitmap','void *(*Wrong)(T_GUI_LogFont*,T_GUI_DevFont*,const unsigned char*,int)','__typeof__(((T_GUI_FontOps*)0)->get_char_bitmap)'),('unsigned4-proc','int (*Wrong)(unsigned,unsigned,unsigned,unsigned)','T_GUI_WndProc'),('unsigned-proc-return','unsigned (*Wrong)(int,int,unsigned,unsigned)','T_GUI_WndProc')]
results=[]
for name,decl,want in [('positive',None,None),*negative]:
 code=prefix+'\n'.join(checks)+'\n'
 if decl:code+='typedef '+decl+';\n_Static_assert(__builtin_types_compatible_p(Wrong,'+want+'),"wrong type must reject");\n'
 p=O/(name+'.c');p.write_text(code);cmd=cc+['-fsyntax-only',str(p)];r=subprocess.run(cmd,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(r.stdout+r.stderr)
 assert (r.returncode!=0)==bool(decl),(name,r.stderr)
 if decl:assert 'static assertion failed'in r.stderr,r.stderr
 results.append({'name':name,'expected_rejection':bool(decl),'exit':r.returncode,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
forced=O/'actual-SDK.h';forced.write_text(prefix+'\n'.join(checks)+'\n');objects=[]
for name in ('gui_lifecycle','gui_lifecycle_registries','gui_lifecycle_colors','gui_lifecycle_desktop','gui_lifecycle_input','gui_lifecycle_vbf','gui_lifecycle_classes'):
 obj=O/(name+'.o');cmd=cc+['-include',str(forced),'-c',str(source_tree.sources(F/'src').file(name+'.c')),'-o',str(obj)];r=subprocess.run(cmd,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,(name,r.stderr)
 ordinary=F/'build/system-linked/C'/(name+'.o');assert ordinary.read_bytes()==obj.read_bytes(),name+' SDK compile differs'
 objects.append({'name':name,'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'actual_SDK_object_byte_equal':True})
report={'result':'PASS','actual_SDK_include':str(S),'positive_operation_and_entry_contracts':18,'negative_checks':len(negative),'semantic_tests':results,'ordinary_objects':objects,'source_algorithms_altered':False,'private_class_descriptor_not_claimed_nominal_SDK_record':True}
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
