import source_tree
from pathlib import Path
import json,ast,subprocess,struct,hashlib,os
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True)
import sys
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=A/'public-ABI-v1';O.mkdir(exist_ok=False)
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n'+next(ast.literal_eval(n.value)for n in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='prefix'for t in n.targets))
fields=['InitIme','OpenImeWindow','SetCurIme','GetCurIme','SetImeFilter','GetImeFilter','GetImeWindowRect','GetHosting','RectReverse','_IsHalfHz']
expected=[0x203e14e,0x203e4b2,0x203e1f8,0x203e5f4,0x203e1f0,0x203e5fc,0x203e604,0x202ff3e,0x2026fd6,0x203a008]
source=prefix+'\n#include "native_gui_ime.h"\n#include "native_gui_text_byte_boundary.h"\nvoid native_gui_RectReverse(int,int,int,int,int);\n'
source+='\n'.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+('native_gui_text_ByteBoundary'if f=='_IsHalfHz'else'native_gui_'+f)+'),__typeof__(((T_GUI_RelocationTable*)0)->'+f+')),"genuine '+f+'");'for f in fields)
source+='\n'+'\n'.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_ime_'+f+'),T_GUI_WndProc),"genuine callback '+f+'");'for f in['MainProc','SelectorProc','MouseHook'])
source+='\n#include "native_gui_lifecycle.h"\n_Static_assert(sizeof(native_gui_main_create)==sizeof(T_GUI_MainWinCreate),"52B genuine create");\n_Static_assert(__builtin_offsetof(native_gui_main_create,callback)==__builtin_offsetof(T_GUI_MainWinCreate,MainWindowProc),"genuine callback offset24");\n'
source+='__attribute__((used,section(".ime_sdk_slots"))) const unsigned ime_slots[]={'+','.join('__builtin_offsetof(T_GUI_RelocationTable,'+f+')'for f in fields)+'};\n'
cmd=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(A),*source_tree.sources(F/'src').includes,'-I',os.environ['BBK9288S_SDK_INCLUDE']]
p=O/'positive.c';p.write_text(source);obj=O/'positive.o';run=subprocess.run(cmd+['-c',str(p),'-o',str(obj)],capture_output=True);(O/'positive.log').write_bytes(run.stdout+run.stderr)
if run.returncode:print(run.stderr.decode(errors='replace'));raise SystemExit(run.returncode)
raw=O/'slots.bin';subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary','--only-section=.ime_sdk_slots',str(obj),str(raw)],check=True)
slots=struct.unpack('<'+str(len(fields))+'I',raw.read_bytes());body=config.SOURCE.read_bytes()[64:];table=struct.unpack_from('<I',body,0x204)[0];rows=[]
for f,offset,target in zip(fields,slots,expected):
 actual=struct.unpack_from('<I',body,table-0x2000000+offset)[0];assert actual==target,(f,hex(actual),hex(target));rows.append({'field':f,'actual_SDK_offset':hex(offset),'actual_native_target':hex(actual)})
negative=[('OpenImeWindow_unsigned_owner','unsigned(*)(unsigned)','__typeof__(((T_GUI_RelocationTable*)0)->OpenImeWindow)'),('GetHosting_unsigned_return','unsigned(*)(int)','__typeof__(((T_GUI_RelocationTable*)0)->GetHosting)'),('RectReverse_unsigned_width','void(*)(int,int,int,unsigned,int)','__typeof__(((T_GUI_RelocationTable*)0)->RectReverse)'),('ByteBoundary_unsigned_offset','int(*)(unsigned char*,unsigned)','__typeof__(((T_GUI_RelocationTable*)0)->_IsHalfHz)'),('ByteBoundary_const_input','int(*)(const unsigned char*,int)','__typeof__(((T_GUI_RelocationTable*)0)->_IsHalfHz)'),('MouseHook_unsigned_return','unsigned(*)(int,int,unsigned,unsigned)','T_GUI_WndProc')]
for name,bad,good in negative:
 p=O/(name+'.c');p.write_text(prefix+'\n_Static_assert(__builtin_types_compatible_p('+bad+','+good+'),"wrong ABI must reject");\n');run=subprocess.run(cmd+['-fsyntax-only',str(p)],capture_output=True);(O/(name+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode and b'static assertion failed'in run.stderr
receipt={'result':'PASS_ACTUAL_SDK_PUBLIC_CALLBACK_AND_CREATE_ABI','actual_API_table':hex(table),'rows':rows,'positive_assertions':len(fields)+3+2,'negative_rejected':len(negative),'not_runtime_acceptance':True};(O/'validation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
