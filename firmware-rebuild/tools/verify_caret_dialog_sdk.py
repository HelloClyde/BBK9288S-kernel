"""Three genuine public SDK fields and full private/SDK/product objects."""
import source_tree
from pathlib import Path
import ast,hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1];R=F.parent;O=F/'build/caret-dialog3-SDK';O.mkdir(exist_ok=False)
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets))
prefix+='#include "native_gui_caret_dialog.h"\n'
checks=''.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_'+n+'),__typeof__(((T_GUI_RelocationTable*)0)->'+n+')),"actual SDK '+n+'");\n'for n in ('BlinkCaret','ChangeCaretSize','SendDlgItemMessage'))
h=O/'SDK.h';h.write_text(prefix+checks)
base=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-invalid-source-encoding','-Wno-nonportable-include-path',*source_tree.sources(F/'src').includes]
rows=[]
for source in ('gui_caret_resize.c','gui_dialog_message.c'):
    objects=[]
    for label,extra in [('private',[]),('genuine-SDK',['-I',os.environ['BBK9288S_SDK_INCLUDE'],'-include',str(h)])]:
        obj=O/(Path(source).stem+'-'+label+'.o');p=subprocess.run(base+extra+['-c',str(source_tree.sources(F/'src').file(source)),'-o',str(obj)],capture_output=True)
        (O/(obj.stem+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace');objects.append(obj.read_bytes())
    product=(F/'build/system-linked/C'/(Path(source).stem+'.o')).read_bytes();assert objects[0]==objects[1]==product
    rows.append({'source':source,'private_genuine_SDK_product_identical':True,'object_sha256':hashlib.sha256(product).hexdigest()})
negative=[]
for label,field,signature in [('signed-bool','BlinkCaret','int(*)(int)'),('unsigned-size','ChangeCaretSize','unsigned(*)(int,unsigned,unsigned)'),('void-return','SendDlgItemMessage','void(*)(int,int,int,unsigned,unsigned)')]:
    code=O/(label+'.c');code.write_text(prefix+'typedef '+signature.replace('(*)','(*Wrong)')+';\n_Static_assert(__builtin_types_compatible_p(Wrong,__typeof__(((T_GUI_RelocationTable*)0)->'+field+')),"wrong ABI must fail");\n')
    p=subprocess.run(base+['-I',os.environ['BBK9288S_SDK_INCLUDE'],'-fsyntax-only',str(code)],capture_output=True);(O/(label+'.log')).write_bytes(p.stdout+p.stderr)
    assert p.returncode!=0 and b'static assertion failed'in p.stderr;negative.append(label)
report={'result':'PASS_THREE_PUBLIC_SDK_TYPES_AND_TWO_FULL_PRODUCT_OBJECTS','positive_fields':3,'negative_rejected':negative,'objects':rows,'actual_runtime_passed':False}
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
