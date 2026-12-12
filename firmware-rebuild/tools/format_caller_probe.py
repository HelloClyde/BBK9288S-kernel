"""Actual pinned Clang headers and real variadic C callers, independent of SDK siblings."""
from pathlib import Path
import hashlib,json,os,subprocess
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dependency_paths(text):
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
def build_probe(out):
 here=Path(__file__).resolve().parent;source=here/'fixtures/format_caller_probe.c';manifest=json.loads((here/'fixtures/runtime-format-compiler-inputs.json').read_text())
 assert sha(source)==manifest['source_sha256'],'real C caller source differs'
 explicit=os.environ.get('BBK9288S_C33_TOOLCHAIN')
 if explicit:toolchain=Path(explicit).resolve(strict=True)
 else:
  from test_c_recovery import config
  toolchain=config.TOOLCHAIN.resolve(strict=True)
 for n,digest in manifest['toolchain_executables_sha256'].items():assert sha(toolchain/n)==digest,('unpinned tool',n)
 env=dict(os.environ)
 for n in ['CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR']:env.pop(n,None)
 resource=Path(subprocess.check_output([str(toolchain/'clang.exe'),'-print-resource-dir'],text=True,env=env).strip()).resolve(strict=True)
 for n,digest in manifest['real_compiler_stdarg_headers'].items():assert sha(resource/n)==digest,('compiler header differs',n)
 out=Path(out);out.mkdir(parents=True,exist_ok=True);obj=out/'caller.o';elf=out/'caller.elf';binary=out/'caller.bin';deps=out/'caller.d'
 command=[str(toolchain/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror']
 run=subprocess.run(command+['-MD','-MF',str(deps),'-MT','probe','-c',str(source),'-o',str(obj)],capture_output=True,text=True,env=env);(out/'diagnostics.txt').write_text(run.stderr);assert run.returncode==0,run.stderr
 actual=dependency_paths(deps.read_text());expected={source.resolve(),*[(resource/n).resolve()for n in manifest['real_compiler_stdarg_headers']]}
 assert actual==expected,('actual compiler include closure differs',sorted(map(str,actual-expected)),sorted(map(str,expected-actual)))
 assert sha(obj)==manifest['object_sha256'],'portable caller object changed'
 script=out/'caller.ld';script.write_text('ENTRY(format_probe_integer)\nSECTIONS { . = 0x27d0000; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
 subprocess.run([str(toolchain/'ld.lld.exe'),'-T',str(script),str(obj),'-o',str(elf)],check=True,env=env)
 subprocess.run([str(toolchain/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True,env=env)
 assert sha(binary)==manifest['machine_sha256']and binary.stat().st_size==manifest['bytes'],'portable caller machine changed'
 names={}
 for line in subprocess.check_output([str(toolchain/'llvm-readelf.exe'),'--symbols',str(elf)],text=True,env=env).splitlines():
  fields=line.split()
  if len(fields)>=8 and fields[0].rstrip(':').isdigit()and fields[7].startswith('format_probe_'):names[fields[7]]=hex(int(fields[1],16))
 assert names==manifest['symbols']
 report={**manifest,'result':'COMPILE_AND_MACHINE_BYTE_IDENTICAL','actual_include_closure_checked':True,'header_count':len(expected)-1}
 (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report,binary.read_bytes()
