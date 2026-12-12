"""Pinned real SDK indirect caller; no repository sibling or private paths."""
from pathlib import Path
import argparse,hashlib,json,os,re,subprocess

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dependency_paths(text):
    """Clang Make dependencies, retaining ordinary Windows backslashes."""
    rest=text.partition(':')[2].replace('\\\n',' ');tokens=[];token=[];at=0
    while at<len(rest):
        c=rest[at]
        if c=='\\'and at+1<len(rest)and rest[at+1]in ' \t#:\\':token.append(rest[at+1]);at+=2;continue
        if c.isspace():
            if token:tokens.append(''.join(token));token=[]
        else:token.append(c)
        at+=1
    if token:tokens.append(''.join(token))
    return {Path(p).resolve()for p in tokens}

def _environment():
    env=dict(os.environ)
    for key in ['CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR']:env.pop(key,None)
    return env

def build_probe(out):
    here=Path(__file__).resolve().parent;manifest=json.loads((here/'fixtures/time-settings-sdk-inputs.json').read_text(encoding='utf8'))
    source=here/'fixtures/time_settings_sdk_probe.c';assert sha(source)==manifest['caller_source_sha256'],'SDK caller source hash differs'
    include=os.environ.get('BBK9288S_SDK_INCLUDE')
    if not include:raise ValueError('Set BBK9288S_SDK_INCLUDE to the pinned real Down_Include root; every included SDK header is checked.')
    if include.startswith('\\\\'):raise ValueError('SDK input must be a local pinned directory')
    sdk=Path(include).resolve(strict=True);assert sdk.is_dir()
    explicit=os.environ.get('BBK9288S_C33_TOOLCHAIN')
    if explicit:toolchain=Path(explicit).resolve(strict=True)
    else:
        from test_c_recovery import config
        toolchain=config.TOOLCHAIN.resolve(strict=True)
    for name,digest in manifest['toolchain_executables_sha256'].items():assert sha(toolchain/name)==digest,('unpinned compiler/tool',name)
    env=_environment();resource=Path(subprocess.check_output([str(toolchain/'clang.exe'),'-print-resource-dir'],text=True,env=env).strip()).resolve(strict=True)
    for rel,digest in manifest['SDK_headers_sha256'].items():assert sha(sdk/rel)==digest,('SDK header differs',rel)
    for rel,digest in manifest['compiler_resource_headers_sha256'].items():assert sha(resource/rel)==digest,('compiler header differs',rel)
    out=Path(out)/'SDK-caller';out.mkdir(parents=True,exist_ok=True);obj=out/'probe.o';elf=out/'probe.elf';binary=out/'probe.bin';script=out/'probe.ld';deps=out/'dependencies.d'
    command=[str(toolchain/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror',
        '-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),'-MD','-MF',str(deps),'-MT','probe','-c',str(source),'-o',str(obj)]
    run=subprocess.run(command,capture_output=True,text=True,env=env);(out/'diagnostics.txt').write_text(run.stderr);assert run.returncode==0,run.stderr
    actual=dependency_paths(deps.read_text(encoding='utf8'));expected={source.resolve(),*[sdk/rel for rel in manifest['SDK_headers_sha256']],*[resource/rel for rel in manifest['compiler_resource_headers_sha256']]}
    expected={p.resolve()for p in expected};assert actual==expected,('actual include closure differs',sorted(map(str,actual-expected)),sorted(map(str,expected-actual)))
    assert sha(obj)==manifest['expected_object_sha256'],'SDK caller object changed'
    script.write_text('ENTRY(time_probe_App)\nSECTIONS { . = 0x27d0000; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
    subprocess.run([str(toolchain/'ld.lld.exe'),'-T',str(script),str(obj),'-o',str(elf)],check=True,env=env)
    subprocess.run([str(toolchain/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True,env=env)
    raw=binary.read_bytes();assert len(raw)==150 and sha(binary)==manifest['expected_machine_sha256'],'SDK caller machine code changed'
    symbols={}
    for line in subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--symbols',str(elf)],text=True,env=env).splitlines():
        fields=line.split()
        if len(fields)>=8 and fields[0].rstrip(':').isdigit()and fields[7].startswith('time_probe_'):symbols[fields[7]]=hex(int(fields[1],16))
    meta={'address':hex(0x27d0000),'bytes':len(raw),'binary_sha256':sha(binary),'object_sha256':sha(obj),'symbols':symbols,
        'source_sha256':sha(source),'actual_pinned_SDK_headers':True,'SDK_root':str(sdk),'actual_include_closure_checked':True,
        'SDK_header_count':len(manifest['SDK_headers_sha256']),'compiler_header_count':len(manifest['compiler_resource_headers_sha256']),
        'inputs_manifest_sha256':sha(here/'fixtures/time-settings-sdk-inputs.json')}
    (out/'validation.json').write_text(json.dumps(meta,indent=2)+'\n');return meta,raw

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();print(json.dumps(build_probe(args.out)[0],indent=2))
