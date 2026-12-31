import source_tree
from pathlib import Path
import ast,json,hashlib,subprocess,sys,zipfile,os
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=A/sys.argv[1];O.mkdir(exist_ok=False);build=sys.argv[2]
sources=['gui_ime_characters.c', 'gui_ime_host.c', 'gui_ime_keyboard.c', 'gui_ime_main.c', 'gui_ime_open.c', 'gui_ime_paint.c', 'gui_ime_render.c', 'gui_ime_selector.c', 'gui_ime_state.c', 'gui_menu_coordinates.c', 'gui_message_poll.c', 'gui_raw_event.c', 'gui_rect_reverse.c', 'gui_system_screen_stack.c', 'gui_text_byte_boundary.c', 'pen_capture.c', 'pen_evaluator.c', 'pen_features.c', 'pen_math.c', 'pen_model.c', 'pen_normalizer.c']
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n#define GUI_MENU_LIFECYCLE_USE_SDK_TYPES\n'+next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets));header=O/'actual-SDK.h';header.write_text(prefix)
rows=[]
for name in sources:
    base=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',*source_tree.sources(F/'src').includes]
    objects=[]
    for kind,extra in [('private',[]),('genuine-SDK',['-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],'-include',str(header)])]:
        obj=O/(Path(name).stem+'-'+kind+'.o');cmd=base+extra+['-c',str(source_tree.sources(F/'src').file(name)),'-o',str(obj)];run=subprocess.run(cmd,capture_output=True);(O/(obj.stem+'.log')).write_bytes(run.stdout+run.stderr)
        assert run.returncode==0,(name,kind,run.stderr.decode(errors='replace'));objects.append(obj.read_bytes())
    product=(F/'build'/build/'C'/(Path(name).stem+'.o')).read_bytes();assert objects[0]==objects[1]==product,(name,'object differs')
    rows.append({'source':name,'source_sha256':hashlib.sha256((source_tree.sources(F/'src').file(name)).read_bytes()).hexdigest(),'private_and_forced_actual_SDK_and_product_objects_exactly_equal':True,'object_sha256':hashlib.sha256(product).hexdigest()})
receipt={'result':'PASS_ALL_NEW_AND_BORROWED_TUS_PRIVATE_GENUINE_SDK_PRODUCT_OBJECT_EQUAL','translation_units':len(rows),'rows':rows,'compiler_sha256':hashlib.sha256((config.TOOLCHAIN/'clang.exe').read_bytes()).hexdigest(),'whole_IME_accepted':False};(O/'validation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['result'],len(rows))
