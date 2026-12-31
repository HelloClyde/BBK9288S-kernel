"""Use actual SDK Audio.h declarations/types, including signed-short BOOL."""
import source_tree
from pathlib import Path
import hashlib,json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];F=R/'firmware-rebuild';sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=F/'build/stock-audio-control-SDK';O.mkdir()
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n#define DL_DOWN\n#define GUI_TEXT_USE_SDK_FONT_TYPES\n#define GUI_TEXT_USE_SDK_DRAW_TYPES\n#define GUI_GC_USE_SDK_COLOR_TYPES\n#define GUI_LIFECYCLE_USE_SDK_IAL_TYPES\n#define NATIVE_GUI_BITMAP_H\n#include "sysCOMM.h"\n#include "ros33/ros33.h"\n#include "ros33/itron.h"\n#include "sysGUI.h"\n#include "gui/guiIal.h"\n#include "RT_table/RT_GUI.h"\n#include "gui_lifecycle_vbf.h"\n#include "gui_lifecycle_input.h"\n#include "basic_controls_abi.h"\n'
prefix+='\n#undef DL_DOWN\n#include "Audio.h"\n#define DL_DOWN\n#define NATIVE_AUDIO_CONTROL_USE_SDK_TYPES\n'
prefix+='\n#include \"RT_table/RT_Audio.h\"\n#undef FN\n#undef TAG\n#undef INLINE\n'
header=O/'SDK.h';header.write_text(prefix,encoding='utf8')
args=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(F/'tests/fixtures/audio-sdk'),'-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes]
objects={}
for name in ('audio_control', 'stock_usb_application', 'audio_volume', 'audio_detect_type', 'audio_pcm_open', 'audio_mix_open', 'audio_adp_open', 'audio_wav_open', 'audio_close_stop', 'audio_stream', 'audio_driver_controls', 'audio_lyric', 'audio_offsets', 'audio_play', 'audio_mixer', 'audio_mid_open', 'audio_startup', 'audio_lyric_cursor', 'audio_blm_open', 'audio_mp3_open', 'audio_asf_open', 'audio_lyric_load', 'audio_open', 'audio_mixer_open'):
 obj=O/(name+'.o');p=subprocess.run(args+['-include',str(header),'-c',str(source_tree.sources(F/'src').file(name+'.c')),'-o',str(obj)],capture_output=True);(O/(name+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace')
 assert obj.read_bytes()==(F/'build/system-linked/C'/(name+'.o')).read_bytes();objects[name]=hashlib.sha256(obj.read_bytes()).hexdigest()
# Public APIs use real SDK declarations. The 30-member table is a pinned layout fixture.
checks=[
 '__builtin_types_compatible_p(__typeof__(&native_audio_Stop),__typeof__(&AudioStop))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_Close),__typeof__(&AudioClose))',
 '__builtin_types_compatible_p(native_audio_open_param,AUDIOOPENPARAM)',
 'sizeof(AUDIOOPENPARAM)==32',
 '__builtin_types_compatible_p(__typeof__(&native_audio_GetStatus),__typeof__(((T_Audio_RelocationTable*)0)->GetStatus))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_CloseAll),__typeof__(((T_Audio_RelocationTable*)0)->CloseAll))',
 'sizeof(AUDIOSTATUS)==24',
 '__builtin_offsetof(AUDIOSTATUS,IsStereo)==22',
 '__builtin_types_compatible_p(native_audio_finish_proc,__typeof__(((AUDIOOPENPARAM*)0)->FinishedProc))']
checks+=['__builtin_types_compatible_p(__typeof__(&native_audio_DriverSetVolume),__typeof__(((T_Audio_RelocationTable*)0)->SetVolume))','sizeof(T_Audio_RelocationTable)==120']
checks+=[f'__builtin_offsetof(T_Audio_RelocationTable,{name})=={index*4}'for index,name in enumerate(['Open', 'Close', 'CloseAll', 'Seek', 'Play', 'Record', 'Pause', 'Resume', 'Stop', 'Read', 'Write', 'GetStatus', 'GetMediaInfo', 'SetCallBack', 'GetLyric', 'Mute', 'SetVolume', 'GetVolume', 'SetEQ', 'GetEQ', 'MSourceOpen', 'MSourceClose', 'MOpen', 'MSetChannel', 'MStart', 'MStop', 'MClose', 'GetFavParam', 'SetChannel', 'GetChannel'])]
checks+=['__builtin_types_compatible_p(__typeof__(&native_audio_Close),__typeof__(((T_Audio_RelocationTable*)0)->Close))', '__builtin_types_compatible_p(__typeof__(&native_audio_Stop),__typeof__(((T_Audio_RelocationTable*)0)->Stop))', '__builtin_types_compatible_p(__typeof__(&native_audio_Seek),__typeof__(((T_Audio_RelocationTable*)0)->Seek))', '__builtin_types_compatible_p(__typeof__(&native_audio_Record),__typeof__(((T_Audio_RelocationTable*)0)->Record))', '__builtin_types_compatible_p(__typeof__(&native_audio_Pause),__typeof__(((T_Audio_RelocationTable*)0)->Pause))', '__builtin_types_compatible_p(__typeof__(&native_audio_Resume),__typeof__(((T_Audio_RelocationTable*)0)->Resume))', '__builtin_types_compatible_p(__typeof__(&native_audio_Read),__typeof__(((T_Audio_RelocationTable*)0)->Read))', '__builtin_types_compatible_p(__typeof__(&native_audio_Write),__typeof__(((T_Audio_RelocationTable*)0)->Write))', '__builtin_types_compatible_p(__typeof__(&native_audio_GetMediaInfo),__typeof__(((T_Audio_RelocationTable*)0)->GetMediaInfo))', '__builtin_types_compatible_p(__typeof__(&native_audio_SetCallBack),__typeof__(((T_Audio_RelocationTable*)0)->SetCallBack))', '__builtin_types_compatible_p(__typeof__(&native_audio_GetLyric),__typeof__(((T_Audio_RelocationTable*)0)->GetLyric))', '__builtin_types_compatible_p(__typeof__(&native_audio_DriverMute),__typeof__(((T_Audio_RelocationTable*)0)->Mute))', '__builtin_types_compatible_p(__typeof__(&native_audio_DriverGetVolume),__typeof__(((T_Audio_RelocationTable*)0)->GetVolume))', '__builtin_types_compatible_p(__typeof__(&native_audio_DriverSetEQ),__typeof__(((T_Audio_RelocationTable*)0)->SetEQ))', '__builtin_types_compatible_p(__typeof__(&native_audio_DriverGetEQ),__typeof__(((T_Audio_RelocationTable*)0)->GetEQ))', '__builtin_types_compatible_p(__typeof__(&native_audio_MSourceOpen),__typeof__(((T_Audio_RelocationTable*)0)->MSourceOpen))', '__builtin_types_compatible_p(__typeof__(&native_audio_MSourceClose),__typeof__(((T_Audio_RelocationTable*)0)->MSourceClose))', '__builtin_types_compatible_p(__typeof__(&native_audio_MStart),__typeof__(((T_Audio_RelocationTable*)0)->MStart))', '__builtin_types_compatible_p(__typeof__(&native_audio_MStop),__typeof__(((T_Audio_RelocationTable*)0)->MStop))', '__builtin_types_compatible_p(__typeof__(&native_audio_MClose),__typeof__(((T_Audio_RelocationTable*)0)->MClose))', '__builtin_types_compatible_p(__typeof__(&native_audio_GetFavParam),__typeof__(((T_Audio_RelocationTable*)0)->GetFavParam))', '__builtin_types_compatible_p(__typeof__(&native_audio_DriverSetChannel),__typeof__(((T_Audio_RelocationTable*)0)->SetChannel))', '__builtin_types_compatible_p(__typeof__(&native_audio_DriverGetChannel),__typeof__(((T_Audio_RelocationTable*)0)->GetChannel))', '__builtin_types_compatible_p(__typeof__(&native_audio_Play),__typeof__(((T_Audio_RelocationTable*)0)->Play))', '__builtin_types_compatible_p(__typeof__(&native_audio_MSetChannel),__typeof__(((T_Audio_RelocationTable*)0)->MSetChannel))', '__builtin_types_compatible_p(__typeof__(&native_audio_codec_OpenPCM),int (*)(AUDIOOPENPARAM *))', '__builtin_types_compatible_p(__typeof__(&native_audio_codec_OpenMIX),int (*)(AUDIOOPENPARAM *))', '__builtin_types_compatible_p(__typeof__(&native_audio_codec_OpenADP),int (*)(AUDIOOPENPARAM *))', '__builtin_types_compatible_p(__typeof__(&native_audio_codec_OpenWAV),int (*)(AUDIOOPENPARAM *))']

checks += [
 '__builtin_types_compatible_p(__typeof__(&native_audio_Open),__typeof__(&AudioOpen))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_MOpen),__typeof__(&MixerOpen))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_Open),__typeof__(((T_Audio_RelocationTable*)0)->Open))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_MOpen),__typeof__(((T_Audio_RelocationTable*)0)->MOpen))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_MixerData),__typeof__(((AUDIOOPENPARAM*)0)->DataReqProc))',
 '__builtin_types_compatible_p(__typeof__(&native_audio_MixerFinished),__typeof__(((AUDIOOPENPARAM*)0)->FinishedProc))',
 '__builtin_types_compatible_p(native_audio_mixer_open_param,MIXEROPENPARAM)',
 'sizeof(MIXEROPENPARAM)==16',
 '__builtin_offsetof(MIXEROPENPARAM,dwBufferSize)==8']
checks += [f'__builtin_types_compatible_p(__typeof__(&native_audio_codec_Open{codec}),int (*)(AUDIOOPENPARAM *))'
           for codec in ('BLM','MP3','ASF','MID')]
prefix+='\nextern T_Audio_RelocationTable *tpDL_AudioTable;\n'
p=O/'positive.c';p.write_text(prefix+'\n#include "native_audio_control.h"\n#include "native_audio_volume.h"\n#include "native_audio_close_stop.h"\n#include "native_audio_open_suppliers.h"\n#include "native_audio_pcm_open.h"\n#include "native_audio_mix_open.h"\n#include "native_audio_adp_open.h"\n#include "native_audio_wav_open.h"\n#include "native_audio_stream.h"\n#include "native_audio_lyric.h"\n#include "native_audio_play.h"\n#include "native_audio_open.h"\n#include "native_audio_mixer_open.h"\n'+''.join('_Static_assert('+c+',"actual SDK Audio ABI");\n'for c in checks),encoding='utf8')
r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/'positive.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
neg=[]
for label,decl,api in [('wide_BOOL','int(*wrong)(int,AUDIOSTATUS*)','AudioGetStatus'),('unsigned_handle','short(*wrong)(unsigned,AUDIOSTATUS*)','AudioGetStatus'),('const_status','short(*wrong)(int,const AUDIOSTATUS*)','AudioGetStatus'),('wide_close_BOOL','int(*wrong)(void)','AudioCloseAll')]:
 p=O/(label+'.c');p.write_text(prefix+decl+';\n_Static_assert(__builtin_types_compatible_p(__typeof__(wrong),__typeof__(((T_Audio_RelocationTable*)0)->'+{'AudioGetStatus':'GetStatus','AudioCloseAll':'CloseAll'}[api]+')),"negative Audio ABI");\n',encoding='utf8')
 r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(r.stdout+r.stderr);assert r.returncode!=0 and b'static assertion failed'in r.stderr;neg.append(label)
for label,wrong in [
 ('unsigned_open','__builtin_types_compatible_p(__typeof__(&native_audio_Open),unsigned(*)(AUDIOOPENPARAM *))'),
 ('wide_mixer_open','__builtin_types_compatible_p(__typeof__(&native_audio_MOpen),int(*)(MIXEROPENPARAM *))'),
 ('const_mixer_source','__builtin_types_compatible_p(__typeof__(&native_audio_MixerData),long(*)(const void*,long))'),
 ('short_finish','__builtin_types_compatible_p(__typeof__(&native_audio_MixerFinished),short(*)(int,int))'),
 ('wide_stop','__builtin_types_compatible_p(__typeof__(&native_audio_Stop),int(*)(int))'),
 ('wide_close','__builtin_types_compatible_p(__typeof__(&native_audio_Close),int(*)(int))'),
 ('const_open_param','__builtin_types_compatible_p(__typeof__(&native_audio_codec_OpenPCM),int(*)(const AUDIOOPENPARAM *))'),
 ('unsigned_index','__builtin_types_compatible_p(__typeof__(&native_audio_codec_OpenWAV),unsigned(*)(AUDIOOPENPARAM *))')]:
 p=O/(label+'.c');p.write_text((O/'positive.c').read_text()+'_Static_assert('+wrong+',"negative Audio ABI");\n',encoding='utf8')
 r=subprocess.run(args+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(r.stdout+r.stderr);assert r.returncode!=0 and b'negative Audio ABI'in r.stderr and b'static assertion failed'in r.stderr;neg.append(label)
report=dict(result='PASS_AUDIO_SDK_PUBLIC_LAYOUT_AND_BYTE_IDENTICAL_PRODUCT_OBJECTS',positive_assertions=len(checks),wrong_ABI_rejected=neg,product_objects_identical=objects,private_codec_supplier_ABI_verified=False,whole_system_C_complete=False)
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
