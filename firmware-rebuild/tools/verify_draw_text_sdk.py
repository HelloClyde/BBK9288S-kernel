"""Actual SDK field types and both new C translation units, without width casts."""
import source_tree
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile
F=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'));import config
S=Path(os.environ['BBK9288S_SDK_INCLUDE']).resolve()
O=Path(tempfile.mkdtemp(prefix='draw-SDK-',dir=F.parent.parent))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prefix='''#define DL_DOWN
#define GUI_TEXT_USE_SDK_DRAW_TYPES
#define GUI_GC_USE_SDK_COLOR_TYPES 1
#define GUI_TOOLBAR_USE_SDK_EXTENT 1
#define GUI_BITMAP_USE_SDK_TYPE 1
#define GUI_TEXT_USE_SDK_FONT_TYPES
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include "native_gui_bitmap.h"
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_FillBoxWithBitmap),__typeof__(((T_GUI_RelocationTable*)0)->FillBoxWithBitmap)),"SDK bitmap fill target");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_FillBoxWithBitmapPart),__typeof__(((T_GUI_RelocationTable*)0)->FillBoxWithBitmapPart)),"SDK partial bitmap fill target");
#include "native_gui_text_font.h"
#include "native_gui_text_draw.h"
'''
catalog=json.loads((F/'profiles/typed-font-callbacks-9288s.json').read_text(encoding='utf8'))
checks=[]
for row in catalog['slots']:
    field=row['typed_field']
    checks.append('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+row['provider']+'),__typeof__((('+field['record']+'*)0)->'+field['field']+')),"SDK '+row['provider']+' '+field['field']+'");\n')
checks.append('_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_DrawTextEx),__typeof__(((T_GUI_RelocationTable*)0)->DrawTextEx)),"SDK actual DrawTextEx");\n')
checks.append('_Static_assert(sizeof(T_GUI_Rect)==16 && __builtin_offsetof(T_GUI_WordInfo,nr_delimiters)==8,"SDK rectangle/word records");\n')
cc=str(config.TOOLCHAIN/'clang.exe')
base=[cc,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror',
      '-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(S),*source_tree.sources(F/'src').includes]
env=dict(os.environ)
for key in ['CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR']:env.pop(key,None)
negative=[('unsigned-HDC','int (*Wrong)(unsigned,const signed char*,int,T_GUI_Rect*,int,unsigned)','T_GUI_RelocationTable','DrawTextEx'),
 ('unsigned-text','int (*Wrong)(int,const unsigned char*,int,T_GUI_Rect*,int,unsigned)','T_GUI_RelocationTable','DrawTextEx'),
 ('const-rect','int (*Wrong)(int,const signed char*,int,const T_GUI_Rect*,int,unsigned)','T_GUI_RelocationTable','DrawTextEx'),
 ('unsigned-return','unsigned (*Wrong)(int,const signed char*,int,T_GUI_Rect*,int,unsigned)','T_GUI_RelocationTable','DrawTextEx'),
 ('mutable-next-word','unsigned char* (*Wrong)(const unsigned char*,int,T_GUI_WordInfo*)','T_GUI_CharsetOps','get_next_word'),
 ('signed-substring-byte','int (*Wrong)(const signed char*,int)','T_GUI_CharsetOps','len_first_substr')]
results=[]
for name,decl,record,field in [('positive',None,None,None),*negative]:
    source=O/(name+'.c');code=prefix+''.join(checks)
    if decl:code+='typedef '+decl+';\n_Static_assert(__builtin_types_compatible_p(Wrong,__typeof__((('+record+'*)0)->'+field+')),"wrong type must be rejected");\n'
    source.write_text(code,encoding='utf8');command=base+['-fsyntax-only',str(source)]
    run=subprocess.run(command,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(run.stdout+run.stderr,encoding='utf8')
    assert (run.returncode!=0)==bool(decl),(name,run.stderr)
    if decl:assert 'static assertion failed'in run.stderr,(name,run.stderr)
    results.append({'name':name,'expected_rejection':bool(decl),'exit':run.returncode,'source_SHA256':sha(source),'command':command})
forced=O/'actual-SDK.h';forced.write_text(prefix+''.join(checks),encoding='utf8');objects=[]
for name in ['gui_text_draw','gui_text_word_charset']:
    source=source_tree.sources(F/'src').file(name+'.c');obj=O/(name+'.o')
    command=base+['-include',str(forced),'-c',str(source),'-o',str(obj)]
    run=subprocess.run(command,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(run.stdout+run.stderr,encoding='utf8');assert run.returncode==0,(name,run.stderr)
    ordinary=F/'build/system-linked/C'/(name+'.o');assert obj.read_bytes()==ordinary.read_bytes(),name+' differs with genuine SDK types'
    objects.append({'source':str(source),'source_SHA256':sha(source),'actual_SDK_object_byte_equal':True,'object_SHA256':sha(obj),'command':command})
# Real SDK rectangle and primary Draw declaration are also forced into the
# three pre-existing caller TUs. They must produce the exact linked objects.
draw_only=O/'SDK-draw-only.h'
draw_only.write_text(prefix.replace('#define GUI_TEXT_USE_SDK_FONT_TYPES\n','').replace('#include "native_gui_text_font.h"\n','')+'_'+'Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_DrawTextEx),__typeof__(((T_GUI_RelocationTable*)0)->DrawTextEx)),"real SDK draw target");\n',encoding='utf8')
for name in ['button_content','button_geometry','static_control']:
    source=source_tree.sources(F/'src').file(name+'.c');obj=O/(name+'.o')
    command=base+['-include',str(draw_only),'-c',str(source),'-o',str(obj)]
    run=subprocess.run(command,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(run.stdout+run.stderr,encoding='utf8');assert run.returncode==0,(name,run.stderr)
    ordinary=F/'build/system-linked/C'/(name+'.o');assert obj.read_bytes()==ordinary.read_bytes(),name+' differs with genuine SDK Draw type'
    objects.append({'source':str(source),'source_SHA256':sha(source),'actual_SDK_object_byte_equal':True,'ordinary_C_record_conversion':True,'object_SHA256':sha(obj),'command':command})
# Record the headers actually traversed by clang, including its pinned resource
# headers. An unrelated copied ABI header cannot silently enter this proof.
command=base+['-H','-fsyntax-only',str(O/'positive.c')]
run=subprocess.run(command,capture_output=True,text=True,env=env);assert run.returncode==0,run.stderr
(O/'actual-include-trace.log').write_text(run.stdout+run.stderr,encoding='utf8')
headers=[];sdk_headers=set();compiler_headers=set()
for line in run.stderr.splitlines():
    match=re.match(r'^\.+ (.+)$',line)
    if not match:continue
    header=Path(match.group(1)).resolve()
    if header.is_relative_to(S):kind='pinned SDK';sdk_headers.add(header.relative_to(S).as_posix())
    elif header.is_relative_to((F/'src').resolve()):kind='candidate public declaration'
    elif header.is_relative_to(config.TOOLCHAIN.parent.resolve()):kind='pinned compiler resource';compiler_headers.add(str(header))
    else:raise AssertionError('unapproved header in actual SDK proof '+str(header))
    headers.append({'path':str(header),'kind':kind,'SHA256':sha(header)})
assert len(sdk_headers)==22,(len(sdk_headers),sdk_headers)
proof={'result':'PASS_REAL_SDK_29_FIELDS_DRAW_API_NEGATIVES_AND_ACTUAL_FIVE_C_OBJECTS','out':str(O),'catalog_SHA256':sha(F/'profiles/typed-font-callbacks-9288s.json'),
       'field_assertions':29,'Draw_API_assertions':1,'bitmap_API_assertions':2,'negative_probes':6,'actual_C_TUs_recompiled':5,'actual_include_trace':headers,'actual_SDK_headers_traversed':len(sdk_headers),'actual_compiler_headers_traversed':len(compiler_headers),'probes':results,'objects':objects,'compiler_SHA256':sha(cc),
       'SDK_defining_headers':{r:sha(S/r)for r in ['common/sysTypes.h','gui/guiCommon.h','gui/guiGdi.h','RT_table/RT_GUI.h']},'runtime_acceptance':False}
(O/'validation.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
print(json.dumps(proof,indent=2))
