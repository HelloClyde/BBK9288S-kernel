"""Genuine pinned Audio.h contract and forced production-object comparison."""
import source_tree
from pathlib import Path
import hashlib,json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];F=R/'firmware-rebuild'
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
O=F/'build/audio-volume-SDK';O.mkdir(exist_ok=False)
prefix='#include "sysCOMM.h"\n#include "Audio.h"\n'
header=O/'SDK.h';header.write_text(prefix)
args=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',os.environ['BBK9288S_SDK_INCLUDE'],*source_tree.sources(F/'src').includes]
obj=O/'audio_volume.o';r=subprocess.run(args+['-include',str(header),'-c',str(source_tree.sources(F/'src').file('audio_volume.c')),'-o',str(obj)],capture_output=True);(O/'production.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
assert obj.read_bytes()==(F/'build/system-linked/C/audio_volume.o').read_bytes()
source=O/'contract.c';source.write_text(prefix+'#include "native_audio_volume.h"\n_Static_assert(__builtin_types_compatible_p(__typeof__(&native_audio_DriverSetVolume),__typeof__(&AudioDriverSetVolume)),"actual Audio.h SetVolume contract");\n')
r=subprocess.run(args+['-fsyntax-only',str(source)],capture_output=True);(O/'contract.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,r.stderr.decode(errors='replace')
negatives=[]
for label,decl in [('return_word','unsigned (*wrong)(int)'),('argument_unsigned','void (*wrong)(unsigned)'),('argument_byte','void (*wrong)(unsigned char)')]:
    source=O/(label+'.c');source.write_text(prefix+decl+';\n_Static_assert(__builtin_types_compatible_p(__typeof__(wrong),__typeof__(&AudioDriverSetVolume)),"negative SDK volume ABI");\n')
    r=subprocess.run(args+['-fsyntax-only',str(source)],capture_output=True);(O/(label+'.log')).write_bytes(r.stdout+r.stderr);assert r.returncode!=0 and b'static assertion failed'in r.stderr;negatives.append(label)
report=dict(result='PASS_ACTUAL_AUDIO_HEADER_VOID_INT_AND_FULL_PRODUCT_OBJECT',positive_assertions=1,negative_rejected=negatives,SDK_forced_product_object_byte_equal=True,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest())
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
