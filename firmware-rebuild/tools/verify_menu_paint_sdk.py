import source_tree
from pathlib import Path
import ast,hashlib,json,os,subprocess,sys,struct
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'));import config
sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']);O=F/'build/menu4-SDK';O.mkdir(parents=True,exist_ok=False)
prefix=next(ast.literal_eval(n.value)for n in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf8')).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='prefix'for t in n.targets));header=O/'SDK.h';header.write_text(prefix+'\n#undef FN\n',encoding='utf8')
cmd=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes]
records=[]
for source in ['gui_system_charset.c','gui_menu_paint.c']:
 obj=O/(Path(source).stem+'.o');run=subprocess.run(cmd+['-include',str(header),'-c',str(source_tree.sources(F/'src').file(source)),'-o',str(obj)],capture_output=True);(O/(source+'.log')).write_bytes(run.stdout+run.stderr)
 if run.returncode:print(run.stderr.decode('utf8',errors='replace'));raise SystemExit(run.returncode)
 assert obj.read_bytes()==(F/'build/MessageBox1280/C'/obj.name).read_bytes();records.append({'source':source,'actual_SDK_forced_object_byte_equal':True,'object_sha256':hashlib.sha256(obj.read_bytes()).hexdigest()})
checks=['_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_GetSysCharset),__typeof__(((T_GUI_RelocationTable*)0)->GetSysCharset)),"actual SDK GetSysCharset");','_Static_assert(__builtin_offsetof(T_GUI_DevFont,charset_ops)==92 && __builtin_offsetof(T_GUI_CharsetOps,name)==12,"actual font/charset data producer fields");']
source=O/'actual.c';source.write_text(prefix+'\n#include "native_gui_system_charset.h"\n#include "native_gui_menu_paint.h"\n'+'\n'.join(checks)+'\n__attribute__((used,section(".proof")))const unsigned proof_offsets[]={__builtin_offsetof(T_GUI_RelocationTable,GetSysCharset)};\n',encoding='utf8')
obj=O/'actual.o';run=subprocess.run(cmd+['-c',str(source),'-o',str(obj)],capture_output=True);(O/'actual.log').write_bytes(run.stdout+run.stderr)
if run.returncode:print(run.stderr.decode('utf8',errors='replace'));raise SystemExit(run.returncode)
raw=O/'offsets.bin';subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'--dump-section','.proof='+str(raw),str(obj)],check=True);offset=struct.unpack('<I',raw.read_bytes())[0];assert struct.unpack_from('<I',config.SOURCE.read_bytes(),64+0x324+offset)[0]==0x2032ecc
tree=subprocess.run(cmd+['-Xclang','-ast-dump=json','-fsyntax-only',str(source)],capture_output=True);assert tree.returncode==0;(O/'actual-SDK-AST.json').write_bytes(tree.stdout)
neg=O/'wrong.c';neg.write_text(prefix+'\nunsigned (*Wrong)(void);\n_Static_assert(__builtin_types_compatible_p(__typeof__(Wrong),__typeof__(((T_GUI_RelocationTable*)0)->GetSysCharset)),"negative pointer return");\n',encoding='utf8');run=subprocess.run(cmd+['-fsyntax-only',str(neg)],capture_output=True);(O/'wrong.log').write_bytes(run.stdout+run.stderr);assert run.returncode!=0 and b'static assertion failed'in run.stderr
r={'result':'PASS_REAL_SDK_CHARSET_SLOT_FIELDS_AND_2_SOURCE_TU_OBJECTS','GetSysCharset_GUI_table_offset':hex(offset),'original_table_word':'0x2032ecc','positive_assertions':2,'negative':1,'source_TUs':records,'private_MenuItem44_not_claimed_nominal_SDK_alias':True};(O/'validation.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');print(json.dumps(r,indent=2))
