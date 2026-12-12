"""Actual compiler-runtime startup, heap and stdout consumers, three guests."""
from pathlib import Path
import struct,json,collections
from test_c_recovery import STACK
from test_system_c import RET
from console_state import CONSOLE_RANGES,require_console
from console_trace import ConsoleTrace
FAMILY_FUNCTIONS=('native_runtime_initialize',)
VOID_CONTRACTS=();EXTRA_EXERCISES=();SOURCE_GROUP=('runtime_console_startup.c',)
REQUIRED_C_PROVIDERS=('native_heap_init','native_heap_allocate','native_heap_release',
 'native_runtime_printf','native_runtime_fprintf','native_format_core','native_format_emit_packet')
DATA=0x27a0000;FMT=DATA+0x1000;TEXT=DATA+0x1400
GLOBALS=(0x2268240,0x48);HEAP_GLOBALS=(0x231a790,20)
RANGES=(GLOBALS,HEAP_GLOBALS,(0x26ff000,0x1000),(0x2292284,65),(DATA,0x2000),(STACK-0x1000,0x2000),(RET,2))
EXPECTED_COUNTS={'exercise':{'cases':6,'function_calls':6}}
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))


def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    saved=[];records=[];raw=[]
    try:
        for index,g in enumerate(guests):
            context=g.text_rendering_inputs
            require_console(context['profile'],lookup[index],context['module'])
            fn=next(f for f in context['profile']['functions']if f['name']==FAMILY_FUNCTIONS[0])
            assert fn['source']=='runtime_console_startup.c'and int(fn['start'],16)==0x2008510 and int(fn['end'],16)==0x200859a
            if index:assert lookup[index][FAMILY_FUNCTIONS[0]]==int(context['module']['symbols'][FAMILY_FUNCTIONS[0]],16)
            saved.append((g,list(g.remote.regs()),[(a,g.remote.read(a,n))for a,n in RANGES],dict(vars(g))))
        for label,fill,mode,payload in (
            ('cold-runtime-start',0,'initialize',b''),
            ('retained-RAM-runtime-start',0xa5,'initialize',b''),
            ('heap-allocation-release-chain',0,'heap',b''),
            ('initialized-stdout-message',0,'stdout',b'runtime -1\n'),
            ('initialized-stdout-64',0,'stdout',b'X'*64),
            ('initialized-stdout-65',0,'stdout',b'Y'*65)):
            values=[];observations=[]
            for index,g in enumerate(guests):
                r=g.remote;r.write(GLOBALS[0],bytes([fill])*GLOBALS[1])
                r.write(HEAP_GLOBALS[0],bytes([fill])*HEAP_GLOBALS[1]);r.write(0x26ff000,bytes(0x1000))
                r.write(0x2292284,bytes([0xa5])*65);r.write(DATA,bytes(0x2000));r.write(FMT,b'%s\0');r.write(TEXT,payload+b'\0')
                legacy={lookup[0][n]for n in (*FAMILY_FUNCTIONS,*REQUIRED_C_PROVIDERS)if index}
                trace=ConsoleTrace(r,lookup[index],legacy);g.remote=trace
                calls=[]
                try:
                    value,events=g.run(lookup[index][FAMILY_FUNCTIONS[0]],[])
                    assert not events and value==0xffffffff
                    caller_after=list(g.last_regs)
                    records_raw=r.read(0x2268248,24)
                    expected=b''.join(struct.pack('<HBBI',69,0,fill,i)for i in range(3))
                    assert records_raw==expected,(label,index,records_raw.hex())
                    assert r.read(0x2268268,12)==W(0x2268248,0x2268250,0x2268258)
                    assert r.read(0x2268274,12)==W(1,0,0xffffffff)
                    heap_values=struct.unpack('<5I',r.read(*HEAP_GLOBALS))
                    assert heap_values==(0x2400000,0x2700000,0x2400000,0x26ffff8,0)
                    if mode=='heap':
                        allocations=[]
                        for n in (1,4,31,256,4096):
                            at,events=g.run(lookup[index]['native_heap_allocate'],[n]);assert not events and 0x2400000<=at<0x26ff000
                            allocations.append(at);calls.append({'operation':'allocate','size':n,'address':hex(at),'globals':r.read(*HEAP_GLOBALS).hex()})
                        for at in reversed(allocations):
                            _,events=g.run(lookup[index]['native_heap_release'],[at]);assert not events
                            calls.append({'operation':'release','address':hex(at),'globals':r.read(*HEAP_GLOBALS).hex()})
                    if mode=='stdout':
                        value,events=g.run(lookup[index]['native_runtime_printf'],[0x76543210,0,0,0,FMT,TEXT])
                        assert not events and value==len(payload)
                        assert b''.join(bytes.fromhex(s['payload'])for s in trace.spans)==payload
                    semantic_spans=[{k:s[k]for k in ('descriptor','count','payload','packet_before','packet_after')}for s in trace.spans]
                    values.append({'bootstrap_return':0xffffffff,'globals':r.read(*GLOBALS).hex(),'heap_globals':r.read(*HEAP_GLOBALS).hex(),
                        'heap_descriptors':r.read(0x26ff000,0x1000).hex(),'packet':r.read(0x2292284,65).hex(),'consumer_calls':calls,'spans':semantic_spans})
                    observations.append({'implementation':index,'bootstrap_return_raw21':caller_after,'console_events':trace.events,'raw_spans':trace.spans})
                finally:g.remote=r;trace.close()
            if values[1:]!=[values[0],values[0]]:
                (out/'first-difference.json').write_bytes((json.dumps({'label':label,'values':values,'raw':observations},indent=2)+'\n').encode())
                raise AssertionError(label)
            records.append({'function':FAMILY_FUNCTIONS[0],'label':label,'value':values[0]});raw.append({'label':label,'implementations':observations})
        (out/'actual-raw-observations.json').write_bytes((json.dumps(raw,indent=2)+'\n').encode())
        return {'result':'PASS','cases':records,'case_count':6,'function_calls':6,'per_function':{FAMILY_FUNCTIONS[0]:6},
            'scope':'Actual runtime initializer and direct C heap/printf/core/emitter. No standard-stream fixture initialization; producer runs in every case. Untouched record padding and full leased globals/descriptors/packet compared. No UART claim.'}
    finally:
        for g,regs,memory,namespace in reversed(saved):
            for a,data in reversed(memory):g.remote.write(a,data)
            g.remote.setregs(regs)
            for key in set(vars(g))-namespace.keys():delattr(g,key)
            for key,value in namespace.items():setattr(g,key,value)
            assert all(vars(g)[k]is v for k,v in namespace.items())
            assert list(g.remote.regs())==regs
            for a,data in memory:assert g.remote.read(a,len(data))==data
        (out/'caller-restoration.json').write_bytes((json.dumps({'all21_regs_exact_RAM_and_namespace_restored':True,'caller_guests':len(saved),'ranges':RANGES},indent=2)+'\n').encode())
