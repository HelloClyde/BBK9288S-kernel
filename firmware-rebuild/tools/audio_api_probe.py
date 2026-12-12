"""Compile a genuine SDK Audio consumer; no implementation symbol binding."""
from pathlib import Path
import hashlib,json,os,subprocess
from messagebox_integration_harness import config,F
from c33_assembly import symbols
from c33_link_relocations import repair
CODE=0x27c0000
def probe(out):
    out=Path(out);out.mkdir()
    source=out/'application.c';source.write_bytes((Path(__file__).with_name('audio_api_application.c')).read_bytes())
    obj=out/'application.o';elf=out/'application.elf';binary=out/'application.bin';script=out/'application.ld'
    tc=config.TOOLCHAIN
    cmd=[str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(F/'tests/fixtures/audio-sdk'),'-I',os.environ['BBK9288S_SDK_INCLUDE'],'-c',str(source),'-o',str(obj)]
    result=subprocess.run(cmd,capture_output=True);(out/'compile.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode==0,result.stderr.decode(errors='replace')
    script.write_text(f'ENTRY(audio_application_table) SECTIONS {{ . = {CODE:#x}; .text : {{ *(.text*) *(.rodata*) }} .other : {{ *(.data*) *(.bss*) }} ASSERT(SIZEOF(.other)==0,"consumer has no writable globals") /DISCARD/ : {{*(.comment*) *(.note*) *(.llvm_addrsig)}} }}\n',encoding='utf8')
    link=[str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)]
    result=subprocess.run(link,capture_output=True);(out/'link.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode==0,result.stderr.decode(errors='replace')
    relocations=repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    named=symbols(elf,tc/'llvm-readelf.exe')
    report=dict(result='PASS_GENUINE_SDK_AUDIO_CONSUMER_COMPILED',compile_argv=cmd,link_argv=link,symbols={k:hex(v) for k,v in named.items()},binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),implementation_symbols_bound=False,relocations=relocations)
    (out/'compile.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    return binary.read_bytes(),named
