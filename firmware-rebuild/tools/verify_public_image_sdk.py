"""Compile against fixed real SDK types, including the full production TU."""
import source_tree
from pathlib import Path
import ast,hashlib,json,os,struct,subprocess,sys
F=Path(__file__).resolve().parents[1];S=F.parent;R=S;O=F/'build/public-image-SDK';O.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']);tc=config.TOOLCHAIN
prefix=next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
prefix='#define GUI_TOOLBAR_USE_SDK_EXTENT 1\n#define GUI_MENU_SUPPORT_USE_SDK_TYPES 1\n'+prefix
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
headers={p.relative_to(sdk).as_posix():sha(p)for p in sdk.rglob('*')if p.is_file()}
base=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes]
def compile(label,source,extra):
    result=subprocess.run(base+extra+[str(source)],capture_output=True);(O/(label+'.log')).write_bytes(result.stdout+result.stderr);return result
checks='''
#include "native_gui_image_area.h"
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_PutImageArea),__typeof__(((T_GUI_RelocationTable*)0)->PutImageArea)),"actual SDK PutImageArea");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_PutSubImageArea),__typeof__(((T_GUI_RelocationTable*)0)->PutSubImageArea)),"actual SDK PutSubImageArea");
_Static_assert(__builtin_types_compatible_p(int(*)(struct T_GAL_GraphicContext*,int,int,int,int,unsigned char*,int,int),__typeof__(((T_GAL_Output*)0)->PutSubImageArea)),"actual SDK GAL method signature");
_Static_assert(__builtin_offsetof(T_GAL_Output,PutSubImageArea)==216,"actual SDK GAL method offset");
'''
force=O/'actual-SDK.h';force.write_text(prefix+'\n'+checks)
obj=O/'gui_image_area.o';run=compile('production-forced-SDK',source_tree.sources(F/'src').file('gui_image_area.c'),['-include',str(force),'-c','-o',str(obj)]);assert run.returncode==0,run.stderr.decode(errors='replace')
original=F/'build/system-linked/C/gui_image_area.o';assert obj.read_bytes()==original.read_bytes(),'full production TU differs when forced actual SDK types'
probe=O/'slots.c';probe.write_text(prefix+checks+'\n__attribute__((used,section(".proof")))const unsigned proof_offsets[]={__builtin_offsetof(T_GUI_RelocationTable,PutImageArea),__builtin_offsetof(T_GUI_RelocationTable,PutSubImageArea)};\n')
probe_obj=O/'slots.o';run=compile('slots',probe,['-c','-o',str(probe_obj)]);assert run.returncode==0,run.stderr.decode(errors='replace')
raw=O/'slots.bin';subprocess.run([str(tc/'llvm-objcopy.exe'),'--dump-section','.proof='+str(raw),str(probe_obj)],check=True);offsets=struct.unpack('<2I',raw.read_bytes());factory=config.SOURCE.read_bytes();expected=(0x2022c3c,0x2022e50)
for offset,value in zip(offsets,expected):assert struct.unpack_from('<I',factory,64+0x324+offset)[0]==value
wrong=[('GUI-return','int(*)(int,int,int,int,int,unsigned char*,int,int)','T_GUI_RelocationTable','PutSubImageArea'),('GUI-buffer-const','void(*)(int,int,int,int,int,const unsigned char*,int,int)','T_GUI_RelocationTable','PutSubImageArea'),('GAL-return','void(*)(struct T_GAL_GraphicContext*,int,int,int,int,unsigned char*,int,int)','T_GAL_Output','PutSubImageArea'),('GAL-delta','int(*)(struct T_GAL_GraphicContext*,int,int,int,int,unsigned char*,unsigned,int)','T_GAL_Output','PutSubImageArea')]
for label,signature,owner,field in wrong:
    source=O/(label+'.c');source.write_text(prefix+'\n_Static_assert(__builtin_types_compatible_p('+signature+',__typeof__((('+owner+'*)0)->'+field+')),"negative actual SDK type");\n');run=compile(label,source,['-fsyntax-only']);assert run.returncode!=0 and b'static assertion failed'in run.stderr,label
assert headers=={p.relative_to(sdk).as_posix():sha(p)for p in sdk.rglob('*')if p.is_file()}
report=dict(result='PASS_REAL_SDK_TWO_PUBLIC_APIS_GAL216_AND_FULL_PROVIDER_OBJECT',positive_type_and_layout_assertions=4,negative_probes=len(wrong),GUI_API_offsets=[hex(x)for x in offsets],original_API_words=[hex(x)for x in expected],full_production_TU_byte_equal=True,production_object_sha256=sha(obj),SDK_headers_unchanged=headers,physical_device=False,whole_system_C_complete=False)
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
