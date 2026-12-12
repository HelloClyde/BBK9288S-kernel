"""Compile the explicit test-only media contract; never NAND implementation."""
from pathlib import Path
import hashlib,json,subprocess
from test_c_recovery import ROOT,config
from c33_assembly import symbols

def build_probe(out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);tc=config.TOOLCHAIN
 source=Path(__file__).resolve().parent/'fixtures/fs-volume-backend-probe.c'
 obj=out/'probe.o';ld=out/'probe.ld';elf=out/'probe.elf';binary=out/'probe.bin'
 subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror','-c',str(source),'-o',str(obj)],check=True)
 ld.write_text('ENTRY(volume_probe_init)\nSECTIONS { . = 0x27c0000; .fixture : { *(.fixture_*) *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
 subprocess.run([str(tc/'ld.lld.exe'),'-T',str(ld),str(obj),'-o',str(elf)],check=True)
 subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
 found=symbols(elf,tc/'llvm-readelf.exe');blob=binary.read_bytes()
 names={n:found[n]for n in ['volume_probe_init','volume_probe_format','volume_probe_progress']}
 report={'result':'PASS','address':'0x27c0000','bytes':len(blob),'SHA256':hashlib.sha256(blob).hexdigest(),
  'symbols':{n:hex(v)for n,v in names.items()},'source_SHA256':hashlib.sha256(source.read_bytes()).hexdigest(),
  'scope':'test-only media-management ABI model, not hardware NAND format implementation'}
 (out/'probe.json').write_text(json.dumps(report,indent=2)+'\n');return blob,names,report
