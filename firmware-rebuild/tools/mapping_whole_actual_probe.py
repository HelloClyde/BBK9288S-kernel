"""Compile a small genuine SDK application; no guest/module construction."""
from pathlib import Path
import hashlib,json,os,struct,subprocess
CODE=0x27c2000
FIELDS=('SetViewportExt','SetViewportOrg','SetWindowExt','SetWindowOrg')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def compile_probe(out,F,tc,sdk):
    out=Path(out);out.mkdir(exist_ok=False)
    source=F/'tools/fixtures/mapping_whole_sdk_application.c'
    sdk_hashes={p.relative_to(sdk).as_posix():sha(p)for p in sorted(sdk.rglob('*'))if p.is_file()}
    env=dict(os.environ)
    for k in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR'):env.pop(k,None)
    cc=tc/'clang.exe';assert sha(cc)=='14b9f8f64aa8f4d5791411fb6806e6496c648bdabbbaf34b8e1d5a6cd5344a6e'
    base=[str(cc),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-Wno-nonportable-include-path','-Wno-invalid-source-encoding','-I',str(sdk)]
    commands=[]
    def run(label,argv,reject=False,AST=False):
        r=subprocess.run(argv,capture_output=True,env=env)
        (out/(label+'.log')).write_bytes((b''if AST else r.stdout)+r.stderr)
        commands.append(dict(label=label,argv=argv,exit=r.returncode,stdout_bytes=len(r.stdout),large_AST_cache=False))
        if reject:assert r.returncode!=0 and b'static assertion failed'in r.stderr,(label,r.stderr.decode(errors='replace'))
        else:assert r.returncode==0,(label,r.stderr.decode(errors='replace'))
        return r.stdout
    obj=out/'application.o';run('compile',base+['-c',str(source),'-o',str(obj)])
    # Wrong signedness and point mutability must not pass nominal SDK gates.
    for label,wrong in [('unsigned-hdc','void(*)(unsigned,T_GUI_Point*)'),('const-point','void(*)(T_GUI_HDC,const T_GUI_Point*)')]:
        p=out/(label+'.c');p.write_text('#include "'+source.as_posix()+'"\n_Static_assert(__builtin_types_compatible_p(mapped_sdk_setter,'+wrong+'),"intentional wrong SDK type");\n',encoding='utf-8')
        run(label,base+['-fsyntax-only',str(p)],True)
    raw=run('filtered-consumer-AST',base+['-Xclang','-ast-dump=json','-Xclang','-ast-dump-filter=mapped_whole_consume','-fsyntax-only',str(source)],AST=True)
    decoder=json.JSONDecoder();text=raw.decode();at=0;nodes=[]
    while at<len(text):
        while at<len(text)and text[at].isspace():at+=1
        if at==len(text):break
        n,at=decoder.raw_decode(text,at);nodes.append(n)
    fn=next(n for n in nodes if n.get('kind')=='FunctionDecl' and any(c.get('kind')=='CompoundStmt'for c in n.get('inner',[])))
    def walk(n):
        yield n
        for c in n.get('inner',[]):yield from walk(c)
    calls=[];helpers=[]
    for n in walk(fn):
        assert n.get('kind')not in ('GCCAsmStmt','MSAsmStmt','NakedAttr')
        if n.get('kind')!='CallExpr':continue
        members=[c for c in walk(n['inner'][0])if c.get('kind')=='MemberExpr']
        if not members:
            refs=[c.get('referencedDecl',{})for c in walk(n['inner'][0])if c.get('kind')=='DeclRefExpr']
            assert len(refs)==1 and refs[0].get('name')=='mapped_gui'
            helpers.append('mapped_gui');continue
        assert len(members)==1 and members[0]['name']in FIELDS
        assert not any(c.get('kind')=='CStyleCastExpr'for c in walk(n['inner'][0]))
        calls.append(dict(field=members[0]['name'],actual_SDK_type=members[0]['type']['qualType'],call_target_cast=False))
    assert [r['field']for r in calls]==list(FIELDS)
    assert helpers==['mapped_gui']
    params=[n['type']['qualType']for n in fn['inner']if n.get('kind')=='ParmVarDecl']
    assert len(params)==4 and not any('(*'in p or '( *'in p for p in params)
    script=out/'application.ld';script.write_text('ENTRY(mapped_whole_consume) SECTIONS { . = '+hex(CODE)+'; .text : { *(.text*) *(.rodata*) } .other : { *(.data*) *(.bss*) } ASSERT(SIZEOF(.other)==0,"no writable test data") /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n',encoding='utf-8')
    elf=out/'application.elf';binary=out/'application.bin'
    run('link',[str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)])
    run('binary',[str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)])
    # Read exact ELF symbols and reject provider references, not just strings.
    b=elf.read_bytes();shoff=struct.unpack_from('<I',b,32)[0];ents,count,_=struct.unpack_from('<HHH',b,46)
    sections=[struct.unpack_from('<10I',b,shoff+i*ents)for i in range(count)]
    syms={};undefined=[]
    for s in sections:
        if s[1]!=2:continue
        st=sections[s[6]];names=b[st[4]:st[4]+st[5]]
        for pos in range(s[4],s[4]+s[5],s[9]):
            n,value,size,info,other,section=struct.unpack_from('<IIIBBH',b,pos)
            end=names.find(b'\0',n);name=names[n:end].decode()
            if name:
                if not section:undefined.append(name)
                else:syms[name]=value
    assert not undefined,undefined
    assert not any(name.startswith('native_gui_')for name in syms),'payload linked direct provider address'
    data=binary.read_bytes();assert 0<len(data)<=0x1000
    report=dict(result='PASS_GENUINE_SDK_APPLICATION_COMPILE_LINK_STATIC_ONLY',source_sha256=sha(source),object_sha256=sha(obj),ELF_sha256=sha(elf),binary_sha256=sha(binary),binary_bytes=len(data),
        CODE=hex(CODE),symbols=syms,consumer_parameter_types=params,provider_function_pointer_argument=False,
        real_GUI_root_pointer_address='0x2000204',typed_actual_table_calls=calls,undefined_symbols=undefined,
        callable_function_pointer_cast=False,observational_target_word_report_not_used_as_call_target=True,
        nominal_wrong_types_rejected=2,compiler_sha256=sha(cc),actual_pinned_SDK_header_hashes=sdk_hashes,commands=commands,VM=False)
    assert sdk_hashes=={p.relative_to(sdk).as_posix():sha(p)for p in sorted(sdk.rglob('*'))if p.is_file()}
    (out/'probe.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return data,syms,report
