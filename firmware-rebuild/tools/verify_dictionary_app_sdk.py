"""Genuine SDK PFUN and main-window callback types; no same-width substitutes."""
import source_tree
from pathlib import Path
import argparse,ast,hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1];R=F.parent
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
parser=argparse.ArgumentParser();parser.add_argument('--out',default='dictionary-apps-SDK-r2');args=parser.parse_args()
O=F/'build'/args.out;O.mkdir(exist_ok=False)
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text(encoding='utf-8')).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
prefix+='\n#undef FN\n#include "native_dictionary_apps.h"\n'
apps=['native_search_engine','native_longman_contemporary','native_longman_bilingual','native_longman_100k','native_new_english_chinese','native_modern_chinese','native_idiom_dictionary','native_phrase_dictionary','native_new_words','native_modern_chinese_english','native_classical_chinese']
checks=''.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+n+'),PFUN),"genuine SDK PFUN '+n+'");\n'for n in apps)
checks+='_Static_assert(__builtin_types_compatible_p(__typeof__(&native_dictionary_WindowProc),__typeof__(((T_GUI_MainWinCreate*)0)->MainWindowProc)),"genuine SDK window callback");\n'
checks+='_Static_assert(sizeof(native_gui_main_create)==sizeof(T_GUI_MainWinCreate) && __builtin_offsetof(native_gui_main_create,callback)==__builtin_offsetof(T_GUI_MainWinCreate,MainWindowProc),"genuine create52/callback24 layout");\n'
checks+='_Static_assert(sizeof(native_app_record)==sizeof(AppEntry) && __builtin_offsetof(native_app_record,entry)==__builtin_offsetof(AppEntry,pfun),"genuine AppEntry344/PFUN4 layout");\n'
header=O/'genuine-SDK.h';header.write_text(prefix+checks,encoding='utf-8')
base=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path',*source_tree.sources(F/'src').includes]
objects=[]
for name in('dictionary_application','dictionary_search_application'):
    outputs=[]
    for label,extra in [('private',[]),('genuine-SDK',['-I',os.environ['BBK9288S_SDK_INCLUDE'],'-include',str(header)])]:
        obj=O/(name+'-'+label+'.o');p=subprocess.run(base+extra+['-c',str(source_tree.sources(F/'src').file(name+'.c')),'-o',str(obj)],capture_output=True)
        (O/(obj.stem+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace');outputs.append(obj.read_bytes())
    product=(F/'build/system-linked/C'/(name+'.o')).read_bytes();assert outputs[0]==outputs[1]==product
    objects.append(dict(source=name+'.c',private_genuine_SDK_product_identical=True,sha256=hashlib.sha256(product).hexdigest()))
negative=[]
for label,decl,want in [('unsigned-parent','int(*Wrong)(unsigned)','PFUN'),('unsigned-return','unsigned(*Wrong)(int)','PFUN'),('unsigned-window-proc','int(*Wrong)(unsigned,int,unsigned,unsigned)','T_GUI_WndProc'),('void-window-proc','void(*Wrong)(int,int,unsigned,unsigned)','T_GUI_WndProc')]:
    source=O/(label+'.c');source.write_text(prefix+'typedef '+decl+';\n_Static_assert(__builtin_types_compatible_p(Wrong,'+want+'),"wrong ABI must reject");\n',encoding='utf-8')
    p=subprocess.run(base+['-I',os.environ['BBK9288S_SDK_INCLUDE'],'-fsyntax-only',str(source)],capture_output=True);(O/(label+'.log')).write_bytes(p.stdout+p.stderr)
    assert p.returncode!=0 and b'static assertion failed'in p.stderr;negative.append(label)
report=dict(result='PASS_GENUINE_SDK_11_PFUNS_CALLBACK_AND_RECORD_LAYOUTS',public_entry_contracts=12,negative_rejected=negative,complete_product_translation_units=objects,whole_dictionary_application_C_complete=False)
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
