import source_tree
from pathlib import Path
import ast,json,hashlib,subprocess,struct,sys,os
S=Path(__file__).resolve().parents[2];F=S/'firmware-rebuild';R=S;A=F/'build/menu-data-proof';A.mkdir(parents=True,exist_ok=True);B=F/'build'/os.environ.get('BBK_MENU_DATA_BUILD','MenuData1311-v2')
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=A/'menu-data-actual-SDK';O.mkdir(exist_ok=False)
prefix=next(ast.literal_eval(n.value)for n in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf8')).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='prefix'for t in n.targets));prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+prefix
header=O/'SDK.h';header.write_text(prefix,encoding='utf8')
cmd=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes]
rows=[]
for source in ['gui_menu_create.c','gui_menu_query.c','gui_menu_system.c']:
 obj=O/(Path(source).stem+'.o');run=subprocess.run(cmd+['-include',str(header),'-c',str(source_tree.sources(F/'src').file(source)),'-o',str(obj)],capture_output=True);(O/(source+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr.decode('utf8',errors='replace')
 assert obj.read_bytes()==(B/'C'/obj.name).read_bytes(),source;rows.append({'source':source,'SDK_forced_full_object_byte_equal':True,'sha256':hashlib.sha256(obj.read_bytes()).hexdigest()})
fields={f['name'].removeprefix('native_gui_'):int(f['start'],0)for f in [f for f in json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))['functions']if f['source']in('gui_menu_create.c','gui_menu_query.c','gui_menu_system.c')]if not f['name'].startswith('native_gui_menu_')};assert len(fields)==21
checks=['_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_'+n+'),__typeof__(((T_GUI_RelocationTable*)0)->'+n+')),"actual SDK '+n+'");'for n in fields]
checks+=['_Static_assert(sizeof(T_GUI_MenuItemInfo)==40 && __builtin_offsetof(T_GUI_MenuItemInfo,TypeData)==32 && __builtin_offsetof(T_GUI_MenuItemInfo,hSubMenu)==16 && __builtin_offsetof(T_GUI_MenuItemInfo,ItemData)==28,"actual menu input record");']
c=O/'actual.c';c.write_text(prefix+'\n#include "native_gui_menu_lifecycle.h"\n'+'\n'.join(checks)+'\n__attribute__((used,section(".proof")))const unsigned slots[]={'+','.join('__builtin_offsetof(T_GUI_RelocationTable,'+n+')'for n in fields)+'};\n',encoding='utf8');obj=O/'actual.o';run=subprocess.run(cmd+['-c',str(c),'-o',str(obj)],capture_output=True);(O/'actual.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr.decode('utf8',errors='replace')
raw=O/'slots.bin';subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'--dump-section','.proof='+str(raw),str(obj)],check=True);slots=struct.unpack('<'+'I'*len(fields),raw.read_bytes());rom=config.SOURCE.read_bytes();assert all(struct.unpack_from('<I',rom,64+0x324+off)[0]==fields[n]for off,n in zip(slots,fields))
neg=[]
for label,decl,field in [('IsMenu_bool','_Bool(*Wrong)(int)','IsMenu'),('Insert_signed_bool','int(*Wrong)(int,int,int,T_GUI_MenuItemInfo*)','InsertMenuItem'),('Destroy_unsigned_handle','int(*Wrong)(unsigned)','DestroyMenu'),('GetInfo_word_output','int(*Wrong)(int,int,unsigned,unsigned)','GetMenuItemInfo')]:
 p=O/(label+'.c');p.write_text(prefix+'\n'+decl+';\n_Static_assert(__builtin_types_compatible_p(__typeof__(Wrong),__typeof__(((T_GUI_RelocationTable*)0)->'+field+')),"negative menu ABI");\n',encoding='utf8');run=subprocess.run(cmd+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode!=0 and b'static assertion failed'in run.stderr;neg.append(label)
tree=subprocess.run(cmd+['-Xclang','-ast-dump=json','-fsyntax-only',str(c)],capture_output=True);assert tree.returncode==0;(O/'actual-SDK-AST.json').write_bytes(tree.stdout)
r={'result':'PASS_21_MENU_PUBLIC_SDK_CONTRACTS_AND_RECORD','positive_assertions':len(checks),'negative_rejected':neg,'genuine_SDK_product_TUs':rows,'original_API_slots':{n:hex(off)for n,off in zip(fields,slots)},'IsMenu_raw_subkind_result_preserved_not_bool_normalized':True,'five_private_contracts_proved_separately_by_CFG_and_real_consumers':True}
(O/'validation.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');print(json.dumps(r,indent=2))
