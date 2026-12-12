"""Use actual SDK Audio.h declarations/types, including signed-short BOOL."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];F=R/'firmware-rebuild';sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=F/'build/stock-audio-control-SDK';O.mkdir()
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n#define DL_DOWN\n#define GUI_TEXT_USE_SDK_FONT_TYPES\n#define GUI_TEXT_USE_SDK_DRAW_TYPES\n#define GUI_GC_USE_SDK_COLOR_TYPES\n#define GUI_LIFECYCLE_USE_SDK_IAL_TYPES\n#define NATIVE_GUI_BITMAP_H\n#include "sysCOMM.h"\n#include "ros33/ros33.h"\n#include "ros33/itron.h"\n#include "sysGUI.h"\n#include "gui/guiIal.h"\n#include "RT_table/RT_GUI.h"\n#include "gui_lifecycle_vbf.h"\n#include "gui_lifecycle_input.h"\n#include "basic_controls_abi.h"\n'
prefix+='\n#undef DL_DOWN\n#include "Audio.h"\n#define DL_DOWN\n#define NATIVE_AUDIO_CONTROL_USE_SDK_TYPES\n'
prefix+='\n#include \"RT_table/RT_Audio.h\"\n#undef FN\n'
header=O/'SDK.h';header.write_text(prefix,encoding='utf8')
args=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(F/'tests/fixtures/audio-sdk'),'-I',os.environ['BBK9288S_SDK_INCLUDE'],'-I',str(F/'src')]
objects={}
for name in ('audio_control','stock_usb_application','audio_volume'):
 obj=O/(name+'.o');p=subprocess.run(args+['-include',str(header),'-c',str(F/'src'/(name+'.c')),'-o',str(obj)],capture_output=True);(O/(name+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace')
 assert obj.read_bytes()==(F/'build/system-linked/C'/(name+'.o')).read_bytes();objects[name]=hashlib.sha256(obj.read_bytes()).hexdigest()
checks=[
 '__builtin_types_compatible_p(__typeof__(&native_audio_GetStatus),__typeof__(((T_Audio_RelocationTable*)0)->GetStatus))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_CloseAll),__typeof__(((T_Audio_RelocationTable*)0)->CloseAll))',
 'sizeof(AUDIOSTATUS)==24',
 '__builtin_offsetof(AUDIOSTATUS,IsStereo)==22',
 '__builtin_types_compatible_p(native_audio_finish_proc,__typeof__(((AUDIOOPENPARAM*)0)->FinishedProc))']
checks+=['__builtin_types_compatible_p(__typeof__(&native_audio_DriverSetVolume),__typeof__(((T_Audio_RelocationTable*)0)->SetVolume))','sizeof(T_Audio_RelocationTable)==120']
checks+=[f'__builtin_offsetof(T_Audio_RelocationTable,{name})=={index*4}'for index,name in enumerate(['Open', 'Close', 'CloseAll', 'Seek', 'Play', 'Record', 'Pause', 'Resume', 'Stop', 'Read', 'Write', 'GetStatus', 'GetMediaInfo', 'SetCallBack', 'GetLyric', 'Mute', 'SetVolume', 'GetVolume', 'SetEQ', 'GetEQ', 'MSourceOpen', 'MSourceClose', 'MOpen', 'MSetChannel', 'MStart', 'MStop', 'MClose', 'GetFavParam', 'SetChannel', 'GetChannel'])]
p=O/'positive.c';p.write_text(prefix+'\n#include "native_audio_control.h"\n#include "native_audio_volume.h"\n'+''.join('_Static_assert('+c+',"actual SDK Audio ABI");\n'for c in checks),encoding='utf8')
r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/'positive.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
neg=[]
for label,decl,api in [('wide_BOOL','int(*wrong)(int,AUDIOSTATUS*)','AudioGetStatus'),('unsigned_handle','short(*wrong)(unsigned,AUDIOSTATUS*)','AudioGetStatus'),('const_status','short(*wrong)(int,const AUDIOSTATUS*)','AudioGetStatus'),('wide_close_BOOL','int(*wrong)(void)','AudioCloseAll')]:
 p=O/(label+'.c');p.write_text(prefix+decl+';\n_Static_assert(__builtin_types_compatible_p(__typeof__(wrong),__typeof__(((T_Audio_RelocationTable*)0)->'+{'AudioGetStatus':'GetStatus','AudioCloseAll':'CloseAll'}[api]+')),"negative Audio ABI");\n',encoding='utf8')
 r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(r.stdout+r.stderr);assert r.returncode!=0 and b'static assertion failed'in r.stderr;neg.append(label)
report=dict(result='PASS_ACTUAL_SDK_AUDIO_PUBLIC2_STATUS24_FINISHED_CALLBACK_AND_PRODUCT3_TUS',positive_assertions=len(checks),wrong_ABI_rejected=neg,product_objects_identical=objects,private_codec_supplier_ABI_verified=False,whole_system_C_complete=False)
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
