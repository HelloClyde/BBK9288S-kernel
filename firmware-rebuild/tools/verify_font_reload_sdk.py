import source_tree
from pathlib import Path
import ast,hashlib,inspect,json,os,subprocess
from menu_popup_probe import probe as menu_probe
from messagebox_integration_harness import config,F
out=F/'build/font-reload-SDK-r2';out.mkdir()
tree=ast.parse(inspect.getsource(menu_probe))
prefix=next(ast.literal_eval(n.args[0])for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='write_text'and n.args and isinstance(n.args[0],ast.Constant)and str(n.args[0].value).startswith('#define GUI_MENU_SUPPORT_USE_SDK_TYPES'))
header=out/'SDK.h';header.write_text(prefix+'\n#undef FN\n',encoding='utf8')
obj=out/'launcher_font_reload.o';cmd=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes,'-include',str(header),'-c',str(source_tree.sources(F/'src').file('launcher_font_reload.c')),'-o',str(obj)]
result=subprocess.run(cmd,capture_output=True);(out/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,result.stderr.decode(errors='replace')
assert obj.read_bytes()==(F/'build/system-linked/C/launcher_font_reload.o').read_bytes()
report=dict(result='PASS_GENUINE_SDK_FONT_CALLER_PRODUCT_OBJECT_IDENTICAL',compile_argv=cmd,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),private_Unload_supplier_reused_not_reimplemented=True,full_Font_or_PEN_model_acceptance=False)
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
