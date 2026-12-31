"""Private contracts with genuine SDK headers and full provider TU objects."""
import source_tree
from pathlib import Path
import hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1];R=F.parent
O=F/'build/calibration-math-SDK';O.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
headers={p.relative_to(sdk).as_posix():sha(p)for p in sdk.rglob('*')if p.is_file()}
prefix='''#define DL_DOWN
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "native_input_calibration.h"
'''
checks='''
_Static_assert(sizeof(native_input_sample)==4 && __builtin_offsetof(native_input_sample,y)==2,"exact original point layout");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_input_ComputeCalibration),unsigned(*)(const volatile native_input_sample*)),"private sampler-independent compute ABI");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_runtime_DoubleAbsolute),unsigned long long(*)(unsigned long long)),"raw double return and argument pair");
'''
force=O/'SDK.h';force.write_text(prefix+checks)
base=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes]
objects=[]
for name in('input_calibration_math.c','runtime_double_absolute.c'):
    obj=O/(Path(name).stem+'.o');run=subprocess.run(base+['-include',str(force),'-c',str(source_tree.sources(F/'src').file(name)),'-o',str(obj)],capture_output=True)
    (O/(name+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr.decode(errors='replace')
    assert obj.read_bytes()==(F/'build/system-linked/C'/obj.name).read_bytes()
    objects.append(dict(source=name,sha256=sha(obj),forced_SDK_product_byte_identical=True))
negative=[]
for label,function,signature in(
 ('compute-word-argument','native_input_ComputeCalibration','unsigned(*)(unsigned)'),
 ('compute-pointer-return','native_input_ComputeCalibration','void*(*)(const volatile native_input_sample*)'),
 ('absolute-one-word','native_runtime_DoubleAbsolute','unsigned(*)(unsigned)'),
 ('absolute-C-double','native_runtime_DoubleAbsolute','double(*)(double)')):
    p=O/(label+'.c');p.write_text(prefix+'\n_Static_assert(__builtin_types_compatible_p(__typeof__(&'+function+'),'+signature+'),"negative private ABI");\n')
    run=subprocess.run(base+['-fsyntax-only',str(p)],capture_output=True);(O/(label+'.log')).write_bytes(run.stdout+run.stderr)
    assert run.returncode!=0 and b'static assertion failed'in run.stderr;negative.append(label)
assert headers=={p.relative_to(sdk).as_posix():sha(p)for p in sdk.rglob('*')if p.is_file()}
report=dict(result='PASS_PRIVATE_ABI_GENUINE_SDK_FULL_OBJECTS',positive_assertions=3,negative_rejected=negative,objects=objects,public_SDK_slot_claimed=False,SDK_headers_unchanged=headers)
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='SDK_headers_unchanged'},indent=2))
