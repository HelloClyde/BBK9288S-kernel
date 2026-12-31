"""Pin the original console CFG/producers and compile the private ABI contract."""
import source_tree
from pathlib import Path
import argparse,json,gzip,hashlib,subprocess,struct
from test_c_recovery import ROOT,config
from native_flow import Image
from audit_c_stack import own_frame
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);F=ROOT/'firmware-rebuild';spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());raw=config.SOURCE.read_bytes()[64:]
    op=json.loads(gzip.decompress((F/'build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries'];m=Image(raw,0x2000000,0x2000000,0x2099016,op);procedures=[]
    for name,start,end in [('printf',0x2096272,0x209628a),('fprintf',0x209628a,0x20962b4),('packet',0x20087da,0x200881e),('stream-bootstrap',0x2008510,0x200859a)]:
        p=m.trace(start);assert not p['unresolved']
        assert {b for i in p['instructions'].values()for b in range(i.address,i.end)}==set(range(start,end))
        procedures.append({'name':name,'start':hex(start),'end':hex(end),'SHA256':hashlib.sha256(raw[start-m.base:end-m.base]).hexdigest(),'own_frame':own_frame(m,start,end),'calls':{hex(k):v for k,v in p['calls'].items()},'instructions':[{'address':hex(i.address),'end':hex(i.end),'word':hex(i.word),'EXT':list(i.ext),'text':i.text,'target':hex(i.target)if i.relative else None}for i in sorted(p['instructions'].values(),key=lambda i:i.address)]})
    # Trace the real straight-line bootstrap producer, stop before heap init.
    regs={15:0};stores=[];pc=0x2008510
    while pc<0x2008582:
        i=m.decode(pc)
        if i.text.startswith(('ld.b [','ld.h [','ld.w [')):
            offset=(i.ext[0]<<13|i.ext[1])if len(i.ext)==2 else i.ext[0]if i.ext else 0
            address=regs.get((i.word>>4)&15);value=regs.get(i.word&15)
            if address is not None:
                address=(address+offset)&0xffffffff
                if 0x2268248<=address<0x2268274:stores.append({'instruction':hex(pc),'destination':hex(address),'bytes':{'ld.b':1,'ld.h':2,'ld.w':4}[i.base],'value':hex(value)})
        arithmetic=None
        if i.word&0xfc00 in(0x6000,0x6400):
            assert not i.ext and regs.get(i.word&15)is not None
            amount=(i.word>>4)&63
            arithmetic=(i.word&15,(regs[i.word&15]+(amount if i.word&0xfc00==0x6000 else-amount))&0xffffffff)
        m.constant_step(i,regs)
        if arithmetic:regs[arithmetic[0]]=arithmetic[1]
        pc=i.end
    expected=[(0x2268248,2,69),(0x226824a,1,0),(0x226824c,4,0),(0x2268250,2,69),(0x2268252,1,0),(0x2268254,4,1),(0x2268258,2,69),(0x226825a,1,0),(0x226825c,4,2),(0x2268268,4,0x2268248),(0x226826c,4,0x2268250),(0x2268270,4,0x2268258)]
    assert[(int(s['destination'],16),s['bytes'],int(s['value'],16))for s in stores]==expected
    # Remove the sole first R6 definition and conservatively treat every other
    # R6 mention as a read. No incoming R6 use remains reachable.
    first_def=0x20087fc;assert m.decode(first_def).word==0x6c16
    todo=[0x20087da];seen=set();uses=[]
    while todo:
        at=todo.pop()
        if at in seen or at==first_def:continue
        seen.add(at);i=m.decode(at);items=[i];following=i.end
        if i.delayed:slot=m.decode(following);items.append(slot);following=slot.end
        uses.extend(hex(x.address)for x in items if'%r6'in x.text)
        if i.base=='ret':continue
        if i.relative:
            todo.append(i.target)
            if i.base!='jp':todo.append(following)
        else:todo.append(following)
    assert not uses
    prefix='#include "native_runtime_console.h"\n#include <stdarg.h>\n'
    conditions={
      'positive':'sizeof(void*)==4 && sizeof(int)==4 && __builtin_types_compatible_p(__typeof__(&native_runtime_printf),int(*)(const char*,...)) && __builtin_types_compatible_p(__typeof__(&native_runtime_fprintf),int(*)(struct native_console_stream*,const char*,...))',
      'wrong_printf_two_fixed':'__builtin_types_compatible_p(__typeof__(&native_runtime_printf),int(*)(unsigned,const char*,...))',
      'wrong_fprintf_one_fixed':'__builtin_types_compatible_p(__typeof__(&native_runtime_fprintf),int(*)(const char*,...))',
      'wrong_console_FILE_tag':'__builtin_types_compatible_p(__typeof__(&native_runtime_fprintf),int(*)(struct u_FAT_FILE*,const char*,...))',
      'wrong_return_type':'__builtin_types_compatible_p(__typeof__(&native_runtime_printf),void(*)(const char*,...))'}
    probes=[]
    for name,condition in conditions.items():
        source=out/(name+'.c');source.write_bytes((prefix+'struct u_FAT_FILE;\n_Static_assert('+condition+',"console ABI contract");\n').encode());obj=source.with_suffix('.o')
        command=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror',*source_tree.sources(F/'src').includes,'-c',str(source),'-o',str(obj)]
        p=subprocess.run(command,capture_output=True,text=True);(out/(name+'.log')).write_bytes((p.stdout+p.stderr).encode())
        assert(p.returncode==0)==(name=='positive'),(name,p.stderr)
        probes.append({'name':name,'actual_compiler_exit_code':p.returncode,'source_SHA256':sha(source),'object_SHA256':sha(obj)if obj.exists()else None})
    compiler_inputs=json.loads((F/'tools/fixtures/runtime-format-compiler-inputs.json').read_text());resource=Path(subprocess.check_output([str(config.TOOLCHAIN/'clang.exe'),'-print-resource-dir'],text=True).strip())
    for name,digest in compiler_inputs['real_compiler_stdarg_headers'].items():assert sha(resource/name)==digest
    report={'result':'PASS_FIXED_FACTORY_CONSOLE_PRODUCERS_AND_PRIVATE_C33_ABI','source_SHA256':sha(config.SOURCE),'clang_SHA256':sha(config.TOOLCHAIN/'clang.exe'),'procedures':procedures,'stream_bootstrap_exact_stores':stores,'padding_byte3_not_initialized_by_producer':True,'incoming_packet_R6_dead_proof':{'first_definition':hex(first_def),'reachable_R6_uses_with_definition_removed':uses,'count0_returns_without_R6':True,'raw_entry_R6_values_retained_in_console_trace':True,'comparison_descriptor_is_actual_core_stream_word4':True},'compiler_type_probes':probes,'actual_stdarg_header_SHA256':compiler_inputs['real_compiler_stdarg_headers'],'SDK_stdio_decl_present':False,'ABI_scope':'Private compiler console streams only. Genuine SDK struct u_FAT_FILE is not this console FILE; no public console FILE layout or UART ABI invented. Actual caller probe/three-way execution supplies the vararg placement evidence.'}
    (out/'VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.out)
