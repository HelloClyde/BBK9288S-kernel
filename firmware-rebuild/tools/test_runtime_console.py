"""Factory printf/fprintf normal varargs and packet output, caller-owned VMs."""
import source_tree
from pathlib import Path
import struct,json,collections,hashlib,subprocess
from contextlib import contextmanager
from test_c_recovery import ROOT,STACK,STOP,config
from test_system_c import RET
from console_state import CONSOLE_RANGES,prepare,snapshot,require_console
from console_trace import ConsoleTrace
from c33_assembly import symbols
from c33_link_relocations import repair
FAMILY_FUNCTIONS=('native_runtime_printf','native_runtime_fprintf')
VOID_CONTRACTS=();EXTRA_EXERCISES=();SOURCE_GROUP=('runtime_console.c',)
REQUIRED_C_PROVIDERS=('native_format_core','native_format_emit_packet')
DATA=0x27a0000;FMT=DATA+0x1000;TEXT=DATA+0x1400;OTHER=DATA+0x800;PROBE=0x27c8000
RANGES=CONSOLE_RANGES+((DATA,0x2000),(STACK-0x4000,0x5000),(RET,2),(PROBE,0x1000))
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
def double(v):return struct.unpack('<II',struct.pack('<d',v))
def plan():
    result=[(b'plain\n',[],b'plain\n',b'BBK V600'),(b'',[],b'',b'BBK V600'),(b'%d %u %#x %o',[-7,0xffffffff,0x2a,9],b'-7 4294967295 0x2a 11',b'BBK V600'),(b'%s:%c:%%',[TEXT,65],b'BBK V600:A:%',b'BBK V600'),(b'%*.*d',[8,4,17],b'    0017',b'BBK V600')]
    for n in (0,1,63,64,65,127,128,129,200):
        text=bytes(65+i%26 for i in range(n));result.append((b'%s',[TEXT],text,text))
    for value in (0,1,-1,-2147483648,2147483647):result.append((b'%d',[value],str(value).encode(),b''))
    for width in (1,7,20,21,64,65):result.append((b'%*u',[width,42],b'42'.rjust(width),b''))
    for value in (0.0,0.5,-1.25,12345.5):result.append((b'%.2f %e %g',list(double(value))*3,None,b''))
    result.append((b'GBK:%s',[TEXT],b'GBK:\xd6\xd0\xce\xc4',b'\xd6\xd0\xce\xc4'))
    return result
#30 formats x3 console routes +2 legitimate nonconsole stream identities +3 real C callers.
EXPECTED_COUNTS={'exercise':{'cases':95,'function_calls':95}}
def build_caller(out,table):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);source=ROOT/'firmware-rebuild/tests/fixtures/console_caller_probe.c';obj=out/'caller.o';elf=out/'caller.elf';binary=out/'caller.bin';script=out/'caller.ld'
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror',*source_tree.sources(ROOT/'firmware-rebuild/src').includes,'-c',str(source),'-o',str(obj)],check=True)
    script.write_bytes(('ENTRY(console_probe_printf)\nSECTIONS { . = '+hex(PROBE)+'; .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n'+''.join(f'{n} = {table[n]};\n'for n in FAMILY_FUNCTIONS)).encode())
    subprocess.run([str(config.TOOLCHAIN/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
    subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    return binary.read_bytes(),symbols(elf,config.TOOLCHAIN/'llvm-readelf.exe')
def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3;out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];records=[];counts=collections.Counter();raw=[];callers=[]
    try:
        for i,g in enumerate(guests):
            context=g.text_rendering_inputs;require_console(context['profile'],lookup[i],context['module'])
            saved.append((g,list(g.remote.regs()),[(a,g.remote.read(a,n))for a,n in RANGES]))
            data,names=build_caller(out/('caller'+str(i)),lookup[i]);g.remote.write(PROBE,data);callers.append(names)
        def case(name,label,fmt,args,text,expected=None,stream=0,caller=None):
            values=[];traces=[]
            for i,g in enumerate(guests):
                g.remote.write(DATA,b'\xa5'*0x2000);prepare(g.remote);g.remote.write(FMT,fmt+b'\0');g.remote.write(TEXT,text+b'\0');g.remote.write(OTHER,W(69,7))
                legacy={lookup[0][n]for n in (*FAMILY_FUNCTIONS,'native_format_core','native_format_emit_packet')if i}
                base=g.remote;trace=ConsoleTrace(base,lookup[i],legacy);g.remote=trace
                try:
                    if caller:ret,events=g.run(callers[i][caller],[stream]if name.endswith('fprintf')else[])
                    else:ret,events=g.run(lookup[i][name],[v&0xffffffff for v in [stream if name.endswith('fprintf')else 0x76543210,0x12345678,0x98765432,0x24681357,FMT,*args]])
                    assert not events
                finally:g.remote=base;trace.close()
                payload=b''.join(bytes.fromhex(s['payload'])for s in trace.spans)
                if expected is not None:assert payload==expected,(label,i,payload,expected)
                if ret!=0xffffffff:assert ret==len(payload)
                span_values=[{k:s[k]for k in ['descriptor','count','payload','packet_before','packet_after']}for s in trace.spans]
                values.append({'return':ret,'actual_console_state':snapshot(base),'format_and_argument_RAM':base.read(DATA,0x2000).hex(),'ordered_actual_output_spans':span_values})
                traces.append({'implementation':i,'entries':trace.events,'raw_spans':trace.spans,'caller_after_raw21':list(g.last_regs)})
            if values[1:]!=[values[0],values[0]]:
                (out/'first-difference.json').write_bytes((json.dumps({'label':label,'values':values,'traces':traces},indent=2)+'\n').encode())
                raise AssertionError(label+'; first-difference.json')
            records.append({'function':name,'label':label,'values':values[0]});raw.append({'label':label,'implementations':traces});counts[name]+=1
            if len(records)%20==0:print('Console normal three-way PASS',len(records),flush=True)
        assert len(plan())==30
        for index,(fmt,args,expected,text)in enumerate(plan()):
            for name,stream,label in [('native_runtime_printf',0,'printf'),('native_runtime_fprintf',0x2268250,'stdout'),('native_runtime_fprintf',0x2268258,'stderr')]:case(name,label+'-'+str(index),fmt,args,text,expected,stream)
        for stream,label in [(0x2268248,'stdin-read-stream'),(OTHER,'allocated-nonconsole-stream')]:case('native_runtime_fprintf',label,b'%s',[TEXT],b'unused',b'',stream)
        case('native_runtime_printf','compiled-one-fixed-variadic-caller',b'',[],b'',b'probe -7 42 3.50 BBK!\n',caller='console_probe_printf')
        for stream,label in [(0x2268250,'stdout'),(0x2268258,'stderr')]:case('native_runtime_fprintf','compiled-two-fixed-'+label,b'',[],b'',b'0x3a:A V600\n',stream,caller='console_probe_fprintf')
        assert len(records)==sum(counts.values())==95
        (out/'actual-entry-and-packet-return-traces.json').write_bytes((json.dumps(raw,indent=2)+'\n').encode())
        return {'result':'PASS','cases':records,'case_count':95,'function_calls':95,'per_function':dict(counts),'scope':'True printf/fprintf/core/packet; actual entry/return probes never substitute result/PC/SP. Packet writes are factory-defined console buffering; UART/asynchronous delivery not claimed. Same95 legal RAM formats/streams/C33 callers, declared return and complete console state compared.'}
    finally:
        for g,regs,memory in reversed(saved):
            for a,data in reversed(memory):g.remote.write(a,data)
            g.remote.setregs(regs);assert list(g.remote.regs())==regs
            for a,data in memory:assert g.remote.read(a,len(data))==data
        (out/'caller-restoration.json').write_bytes((json.dumps({'caller_guest_count':len(saved),'all21_registers_and_exact_declared_RAM_regions_restored':True,'regions':RANGES},indent=2)+'\n').encode())
