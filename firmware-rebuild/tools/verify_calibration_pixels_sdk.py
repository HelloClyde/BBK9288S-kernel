"""Exact private pixel contracts with genuine SDK and the complete product TU."""
import source_tree
from pathlib import Path
import hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1];S=F.parent;O=F/'build/calibration-pixels-SDK';O.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(S/'firmware-rebuild/tools'));import config
sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
headers={p.relative_to(sdk).as_posix():sha(p)for p in sdk.rglob('*')if p.is_file()}
prefix='''#define DL_DOWN
#define GUI_GC_USE_SDK_COLOR_TYPES
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "native_input_pixels.h"
'''
contracts=[('native_input_ClearCalibrationScreen','void(*)(void)'),('native_input_DrawMonoGlyph','int(*)(volatile unsigned char*,int,int,const unsigned char*,int,int,int,unsigned)'),('native_input_FillCalibrationRect','void(*)(int,int,int,int,unsigned)'),('native_input_FillBufferRect','void(*)(volatile unsigned char*,int,int,int,int,unsigned)'),('native_input_DrawAsciiGlyph','void(*)(int,int,unsigned)')]
checks='\n'.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+name+'),'+signature+'),"actual private pixel ABI");'for name,signature in contracts)
force=O/'SDK.h';force.write_text(prefix+checks)
base=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes]
obj=O/'input_calibration_pixels.o';run=subprocess.run(base+['-include',str(force),'-c',str(source_tree.sources(F/'src').file('input_calibration_pixels.c')),'-o',str(obj)],capture_output=True)
(O/'product.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr.decode(errors='replace')
assert obj.read_bytes()==(F/'build/system-linked/C/input_calibration_pixels.o').read_bytes()
negative=[]
for label,name,signature in [('clear-value','native_input_ClearCalibrationScreen','unsigned(*)(void)'),('mono-void','native_input_DrawMonoGlyph','void(*)(volatile unsigned char*,int,int,const unsigned char*,int,int,int,unsigned)'),('fill-missing-color','native_input_FillBufferRect','void(*)(volatile unsigned char*,int,int,int,int)'),('ascii-byte-args','native_input_DrawAsciiGlyph','void(*)(unsigned char,unsigned char,unsigned char)')]:
 p=O/(label+'.c');p.write_text(prefix+'\n_Static_assert(__builtin_types_compatible_p(__typeof__(&'+name+'),'+signature+'),"negative private pixel ABI");\n')
 run=subprocess.run(base+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(run.stdout+run.stderr)
 assert run.returncode!=0 and b'static assertion failed'in run.stderr;negative.append(label)
registry=json.loads((F/'build/system-linked/API-registry-manifest.json').read_text());public=[r for r in registry['slots']if r.get('C_provider')in dict(contracts)]
assert not public,'new pixel provider actually has a public API slot; audit its genuine SDK contract first'
assert headers=={p.relative_to(sdk).as_posix():sha(p)for p in sdk.rglob('*')if p.is_file()}
report=dict(result='PASS_GENUINE_SDK_FULL_PIXEL_TU_AND_FIVE_PRIVATE_CONTRACTS',positive_assertions=5,negative_rejected=negative,full_product_object_byte_identical=True,object_sha256=sha(obj),existing_registry_public_slot_mappings=public,SDK_headers_unchanged=headers,new_function_pointer_casts=False)
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='SDK_headers_unchanged'},indent=2))
