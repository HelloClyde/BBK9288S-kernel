import source_tree
from pathlib import Path
import ast,hashlib,json,subprocess,sys,struct,os
S=Path(__file__).resolve().parents[2];F=S/'firmware-rebuild';R=S;A=F/'build/menu-support4-proof';A.mkdir(parents=True,exist_ok=True);B=F/'build/MenuSupport1285-v4'
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=A/'support4-actual-SDK-v2';O.mkdir(exist_ok=False)
prefix=next(ast.literal_eval(n.value)for n in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf8')).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='prefix'for t in n.targets));prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n'+prefix
header=O/'SDK.h';header.write_text(prefix,encoding='utf8')
cmd=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes]
rows=[]
for source in ['gui_system_tabbed_text.c','gui_screen_restore.c']:
 obj=O/(Path(source).stem+'.o');run=subprocess.run(cmd+['-include',str(header),'-c',str(source_tree.sources(F/'src').file(source)),'-o',str(obj)],capture_output=True);(O/(source+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr.decode('utf8',errors='replace')
 assert obj.read_bytes()==(B/'C'/obj.name).read_bytes(),source
 rows.append({'source':source,'genuine_SDK_forced_object_byte_equal':True,'sha256':hashlib.sha256(obj.read_bytes()).hexdigest()})
fields={'GetSysCCharWidth':0x20330c4,'GetSysTabbedTextExtent':0x20330e0,'SaveCoveredScreenBox':0x2026f44,'PutSavedBoxOnScreen':0x2026f8a}
checks=['_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_'+n+'),__typeof__(((T_GUI_RelocationTable*)0)->'+n+')),"actual SDK '+n+'");'for n in fields]
checks+=['_Static_assert(__builtin_types_compatible_p(__typeof__(((ScreenRestoreOutput*)0)->'+n+'),__typeof__(((T_GAL_Output*)0)->'+sdk+')),"actual dynamic '+sdk+'");'for n,sdk in [('set_clipping','SetClipping'),('put_box','PutBox')]]
checks+=['_Static_assert(__builtin_offsetof(ScreenRestoreOutput,'+n+')==__builtin_offsetof(T_GAL_Output,'+sdk+'),"actual selector '+sdk+'");'for n,sdk in [('set_clipping','SetClipping'),('put_box','PutBox')]]
c=O/'actual.c';c.write_text(prefix+'\n#include "native_gui_menu_support.h"\n#include "gui_screen_restore.c"\n'+'\n'.join(checks)+'\n__attribute__((used,section(".proof")))const unsigned slots[]={'+','.join('__builtin_offsetof(T_GUI_RelocationTable,'+n+')'for n in fields)+'};\n',encoding='utf8')
obj=O/'actual.o';run=subprocess.run(cmd+['-c',str(c),'-o',str(obj)],capture_output=True);(O/'actual.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr.decode('utf8',errors='replace')
raw=O/'slots.bin';subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'--dump-section','.proof='+str(raw),str(obj)],check=True);slots=struct.unpack('<4I',raw.read_bytes());rom=config.SOURCE.read_bytes()
assert all(struct.unpack_from('<I',rom,64+0x324+off)[0]==fields[n]for off,n in zip(slots,fields))
negative=[]
for n,decl,sdk in [('CChar_unsigned','unsigned(*Wrong)(void)','GetSysCCharWidth'),('Extent_words','void(*Wrong)(unsigned,unsigned)','GetSysTabbedTextExtent'),('Capture_word_result','unsigned(*Wrong)(int,int,int,int)','SaveCoveredScreenBox'),('Restore_word_buffer','void(*Wrong)(int,int,int,int,unsigned)','PutSavedBoxOnScreen')]:
 p=O/(n+'.c');p.write_text(prefix+'\n'+decl+';\n_Static_assert(__builtin_types_compatible_p(__typeof__(Wrong),__typeof__(((T_GUI_RelocationTable*)0)->'+sdk+')),"negative type");\n',encoding='utf8');run=subprocess.run(cmd+['-fsyntax-only',str(p)],capture_output=True);(O/(n+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode!=0 and b'static assertion failed'in run.stderr;negative.append(n)
tree=subprocess.run(cmd+['-Xclang','-ast-dump=json','-fsyntax-only',str(c)],capture_output=True);assert tree.returncode==0;(O/'actual-AST.json').write_bytes(tree.stdout)
report={'result':'PASS_GENUINE_SDK_4_ENTRIES_AND_2_DYNAMIC_METHODS','positive_assertions':len(checks),'negative_rejected':negative,'genuine_SDK_provider_TUs':rows,'GUI_slots':{n:hex(off)for n,off in zip(fields,slots)},'runtime_acceptance_separate':True}
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2))
