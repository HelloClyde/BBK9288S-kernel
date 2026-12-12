"""Fresh compile of the pinned real SDK callback callers; no guest creation."""
from pathlib import Path
import hashlib,json,os,subprocess
from test_c_recovery import ROOT,config
from time_settings_sdk_probe import dependency_paths,_environment

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def build(out,sdk=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    fixture=ROOT/'firmware-rebuild/tests/fixtures';source=fixture/'sdk_driver_probe.c'
    pins=json.loads((fixture/'gui-gal-remaining-sdk.json').read_text())
    sdk=Path(sdk or os.environ.get('BBK9288S_SDK_INCLUDE',ROOT.parent/'BBK9288S-sdk/vendor/Down_Include'))
    assert sha(source)==pins['source_sha256'],'SDK caller source changed'
    for name,expected in pins['headers'].items():assert sha(sdk/name)==expected,'fixed SDK header changed: '+name
    tool=config.TOOLCHAIN;env=_environment()
    command=[str(tool/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),'-MD','-MF',str(out/'dependencies.d'),'-MT','probe','-c',str(source),'-o',str(out/'probe.o')]
    compiled=subprocess.run(command,capture_output=True,text=True,env=env);(out/'diagnostics.txt').write_text(compiled.stdout+compiled.stderr);compiled.check_returncode()
    actual={}
    for path in dependency_paths((out/'dependencies.d').read_text()):
        if path.resolve()==source.resolve():continue
        actual[path.relative_to(sdk).as_posix()]=sha(path)
    assert actual==pins['headers'],'actual SDK include closure differs from fixed inputs'
    script=out/'probe.ld';script.write_text('ENTRY(sdk_gc_PutHLine)\nPROVIDE(tpGAL_Output = 0x22925bc);\nSECTIONS { . = 0x26d0000; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
    subprocess.run([str(tool/'ld.lld.exe'),'-T',str(script),str(out/'probe.o'),'-o',str(out/'probe.elf')],check=True,env=env)
    subprocess.run([str(tool/'llvm-objcopy.exe'),'-O','binary',str(out/'probe.elf'),str(out/'probe.bin')],check=True,env=env)
    assert sha(out/'probe.o')==pins['object_sha256']and sha(out/'probe.bin')==pins['binary_sha256'],'fresh SDK object or linked caller bytes changed'
    symbols={}
    for line in subprocess.check_output([str(tool/'llvm-readelf.exe'),'--symbols',str(out/'probe.elf')],text=True,env=env).splitlines():
        fields=line.split()
        if len(fields)>=8 and fields[0].rstrip(':').isdigit()and fields[3]=='FUNC'and fields[7].startswith('sdk_'):symbols[fields[7]]=hex(int(fields[1],16))
    report={'result':'PASS_FRESH_REAL_SDK_CALLERS','source':str(source),'SDK':str(sdk),'source_sha256':sha(source),'object_sha256':sha(out/'probe.o'),'binary_sha256':sha(out/'probe.bin'),'headers':actual,'symbols':symbols,'address':pins['address'],'bytes':pins['bytes'],'command':command}
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    return {'binary':(out/'probe.bin').read_bytes(),'symbols':symbols}
