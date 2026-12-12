"""Reproduce the pinned backend's variable rotate mask defect in QEMU.

The emitted unsafe expression is a test probe, never firmware. This reports
the compiler/model pair's observed results rather than hardware qualification.
"""
from pathlib import Path
import argparse,json,subprocess
from test_c_recovery import ROOT,config,Guest
from c33_assembly import symbols,sha

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/rotate-probe');a=p.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    source=ROOT/'firmware-rebuild/tests/fixtures/c33_rotate_probe.c';obj=out/'probe.o';elf=out/'probe.elf';binary=out/'probe.bin'
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-c',str(source),'-o',str(obj)],check=True)
    script=out/'probe.ld';script.write_text('ENTRY(c33_clear_mask_probe)\nSECTIONS { . = 0x2700000; .text : { *(.text*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
    subprocess.run([str(config.TOOLCHAIN/'ld.lld.exe'),'-T',str(script),str(obj),'-o',str(elf)],check=True)
    subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    entries=symbols(elf,config.TOOLCHAIN/'llvm-readelf.exe');guest=Guest(config.SOURCE,out,'rotate');cases=[]
    try:
        guest.remote.write(0x2700000,binary.read_bytes())
        for count in range(32):
            got=guest.invoke(entries['c33_clear_mask_probe'],count);expected=(~(1<<count))&0xffffffff
            cases.append({'count':count,'expected':hex(expected),'actual':hex(got),'equal':expected==got})
    finally:guest.close()
    failed=[c['count']for c in cases if not c['equal']]
    report={'result':'KNOWN_FAILURE_REPRODUCED'if failed else'NO_FAILURE_OBSERVED','failed_counts':failed,'cases':cases,
        'clang_sha256':sha(config.TOOLCHAIN/'clang.exe'),'qemu_sha256':sha(config.QEMU),'source_sha256':sha(source),
        'scope':__doc__,'physical_device':False,'firmware_changed':False}
    (out/'rotate-probe-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in report.items()if k not in ('cases','scope')},indent=2))
if __name__=='__main__':main()
