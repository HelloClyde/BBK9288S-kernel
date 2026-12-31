"""Actual SDK frame/outline/callback contracts, wrong-type probes and real objects."""
import source_tree
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'));import config
S=Path(os.environ['BBK9288S_SDK_INCLUDE']).resolve();O=Path(tempfile.mkdtemp(prefix='frames-SDK-',dir=F.parent.parent));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prefix='#include <stddef.h>\n#define DL_DOWN\n#include "sysCOMM.h"\n#include "ros33/ros33.h"\n#include "ros33/itron.h"\n#include "sysGUI.h"\n#include "RT_table/RT_GUI.h"\n#include "native_gui_frames.h"\n'
names=['Draw3DUpFrame','Draw3DDownFrame','Draw3DUpThinFrame','Draw3DDownThinFrame','Draw3DBorder','Draw3DControlFrame','DrawFlatControlFrameEx','MoveTo','LineTo','Rectangle'];checks=''
for name in names:checks+='_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_'+name+'),__typeof__(((T_GUI_RelocationTable*)0)->'+name+')),"SDK '+name+'");\n'
checks+='_Static_assert(__builtin_offsetof(T_GAL_Output,BitsPerPixel)==32,"BitsPerPixel exact field32");\n_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_gal_BitsPerPixel),__typeof__(((T_GAL_Output*)0)->BitsPerPixel)),"exact SDK BitsPerPixel pointer signature");\n'
cc=str(config.TOOLCHAIN/'clang.exe');base=[cc,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-H','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(S),*source_tree.sources(F/'src').includes]
env=dict(os.environ)
for key in ['CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR']:env.pop(key,None)
negative=[('unsigned-HDC','void(*Wrong)(unsigned,int,int,int,int,int)','T_GUI_RelocationTable','Draw3DUpFrame'),('signed-Control-BOOL','void(*Wrong)(int,int,int,int,int,int,int)','T_GUI_RelocationTable','Draw3DControlFrame'),('unsigned-Flat-direction','void(*Wrong)(int,int,int,int,int,int,int,unsigned)','T_GUI_RelocationTable','DrawFlatControlFrameEx'),('wrong-Line-return','int(*Wrong)(int,int,int)','T_GUI_RelocationTable','LineTo'),('integer-GC-address','int(*Wrong)(unsigned)','T_GAL_Output','BitsPerPixel'),('unsigned-BPP-return','unsigned(*Wrong)(T_GAL_pGC)','T_GAL_Output','BitsPerPixel')]
probes=[]
for name,decl,record,field in [('positive',None,None,None),*negative]:
    p=O/(name+'.c');text=prefix+checks
    if decl:text+='typedef '+decl+';\n_Static_assert(__builtin_types_compatible_p(Wrong,__typeof__((('+record+'*)0)->'+field+')),"wrong same-width type must fail");\n'
    p.write_text(text,encoding='utf8');cmd=base+['-fsyntax-only',str(p)];run=subprocess.run(cmd,capture_output=True,env=env);(O/(name+'.log')).write_bytes(run.stdout+run.stderr)
    assert bool(run.returncode)==bool(decl),(name,run.stderr)
    if decl:assert b'static assertion failed'in run.stderr
    probes.append({'name':name,'exit':run.returncode,'expected_rejection':bool(decl),'source_SHA256':sha(p),'command':cmd})
# Use the normal header path. Neither the slider record nor its include
# guard is supplied here. The firmware must consume the actual SDK type.
slider=r'''
#define GUI_TEXT_USE_SDK_DRAW_TYPES
#define GUI_TEXT_USE_SDK_FONT_TYPES
#define GUI_BITMAP_USE_SDK_TYPE
#define GUI_TOOLBAR_USE_SDK_EXTENT
#define GUI_MENU_SUPPORT_USE_SDK_TYPES
#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES
#define GUI_BITMAP_EXPAND_USE_SDK_TYPES
#define NATIVE_GUI_SCROLL_INFO_SDK_DEFINED
#include <stddef.h>
#include "settings_slider_sdk.h"
_Static_assert(__builtin_types_compatible_p(SettingsSlider, struct tagSliderCtrl),
               "use the slider record from sysGUI.h");
_Static_assert(sizeof(SettingsRectangle)==16 && sizeof(SettingsSlider)==228 &&
               __builtin_offsetof(SettingsSlider,SetRange)==148 &&
               __builtin_offsetof(SettingsSlider,SetPos)==172, "slider layout");
'''
settings_checks=r'''
#include "system_settings_abi.h"
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_settings_MainProc),T_GUI_WndProc) &&
               __builtin_types_compatible_p(__typeof__(&native_settings_OptionsProc),T_GUI_WndProc),
               "settings main and option procedures");
_Static_assert(sizeof(SettingsCreate)==sizeof(T_GUI_MainWinCreate) &&
               offsetof(SettingsCreate,callback)==offsetof(T_GUI_MainWinCreate,MainWindowProc) &&
               offsetof(SettingsCreate,additional_data)==offsetof(T_GUI_MainWinCreate,dwAddData),
               "settings constructor");
_Static_assert(sizeof(lb_item_info)==sizeof(T_GUI_ListBoxItemInfo) &&
               offsetof(lb_item_info,insert_position)==offsetof(T_GUI_ListBoxItemInfo,InsPos) &&
               offsetof(lb_item_info,string)==offsetof(T_GUI_ListBoxItemInfo,string) &&
               offsetof(lb_item_info,check_mark)==offsetof(T_GUI_ListBoxItemInfo,CMFlag) &&
               offsetof(lb_item_info,icon)==offsetof(T_GUI_ListBoxItemInfo,hIcon), "list payload");
_Static_assert(PREF_MSG_KEYUP==MSG_KEYUP && BBK_MSG_KEYDOWN==MSG_KEYDOWN &&
               BBK_MSG_LB_ADDSTRING==MSG_LB_ADDSTRING &&
               BBK_MSG_LB_SETCARETINDEX==MSG_LB_SETCARETINDEX &&
               BBK_MSG_LB_GETCARETINDEX==MSG_LB_GETCARETINDEX &&
               BBK_SIG_LB_CLICKED==SIG_LB_CLICKED &&
               BBK_STY_LB_MULTICOLUMN==STY_LB_MULTICOLUMN, "settings list messages");
'''
frames_header=O/'actual-SDK.h'
frames_header.write_text(prefix+checks+slider,encoding='utf8')
settings_header=O/'settings-SDK.h'
settings_header.write_text(prefix+checks+slider+settings_checks,encoding='utf8')
objects=[]
names=('gui_gdi_outlines','gui_frames','gui_dc_lifecycle','gui_window_input_scroll',
       'gui_window_paint_text','settings_slider_control','button_frames','static_control',
       'system_settings_main','settings_options')
for name in names:
    forced=settings_header if name in ('system_settings_main','settings_options') else frames_header
    p=source_tree.sources(F/'src').file(name+'.c');obj=O/(name+'.o');cmd=base+['-include',str(forced),'-c',str(p),'-o',str(obj)];run=subprocess.run(cmd,capture_output=True,env=env);(O/(name+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,(name,run.stderr)
    ordinary=F/'build/system-linked/C'/(name+'.o');assert obj.read_bytes()==ordinary.read_bytes(),name+' SDK types changed actual linked object'
    objects.append({'source':str(p),'source_SHA256':sha(p),'object_SHA256':sha(obj),'actual_SDK_object_byte_equal':True,'command':cmd})
cmd=base+['-H','-fsyntax-only',str(O/'positive.c')];run=subprocess.run(cmd,capture_output=True,env=env);assert run.returncode==0;trace=run.stderr.decode('utf8');(O/'actual-include-trace.log').write_bytes(run.stdout+run.stderr);headers=[];sdk=set();compiler=set()
for line in (trace+'\n'+'\n'.join((O/(name+'.log')).read_text(encoding='utf8')for name in names)).splitlines():
    match=re.match(r'^\.+ (.+)$',line)
    if not match:continue
    p=Path(match.group(1)).resolve()
    if p.is_relative_to(S):kind='pinned genuine SDK';sdk.add(p.relative_to(S).as_posix())
    elif p.is_relative_to((F/'src').resolve()):kind='candidate declaration'
    elif p.is_relative_to(config.TOOLCHAIN.parent.resolve()):kind='pinned compiler resource';compiler.add(str(p))
    else:raise AssertionError('unapproved header '+str(p))
    headers.append({'path':str(p),'kind':kind,'SHA256':sha(p)})
assert len(sdk)==22
assert {Path(p).name for p in compiler}=={'stddef.h','__stddef_header_macro.h','__stddef_ptrdiff_t.h','__stddef_size_t.h','__stddef_wchar_t.h','__stddef_null.h','__stddef_max_align_t.h','__stddef_offsetof.h'}
proof={'result':'PASS_REAL_SDK_10_PUBLIC_ONE_CALLBACK_SIX_NEGATIVES_TEN_TU_OBJECTS','out':str(O),'public_API_checks':10,'exact_callback_type_checks':1,'negative_type_rejections':6,'actual_C_TUs_recompiled_and_whole_object_equal':len(objects),'settings_callback_type_checks':2,'SDK_headers':22,'compiler_resource_headers':8,'actual_include_trace':headers,'probes':probes,'objects':objects,'compiler_SHA256':sha(cc),'runtime_acceptance':False}
(O/'validation.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8');print(json.dumps(proof,indent=2))
