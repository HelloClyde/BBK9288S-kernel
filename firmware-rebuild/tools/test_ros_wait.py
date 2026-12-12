"""Time, delay, sleep and wakeup oracle, factory/linked-C/moved-C.

Only the scheduler return is a fixture in blocking microcases. Queue/timer
algorithms and public CPU service frames execute, including all TCB bytes.
Actual timer suspension/resumption is covered separately by the GUI guest.
"""
import collections,hashlib,json,random,struct,subprocess
from pathlib import Path
from c33_link_relocations import repair
from c33_assembly import sha
from test_c_recovery import config
BASE=0x2740000;SIZE=0x3000;G=0x2319900;GS=0x1000
CURRENT=0x2319df8;DEPTH=0x2319e00;STATUS=DEPTH+1;EPOCH=DEPTH+4;TICK=DEPTH+8
TIMER=0x2319e10;READY=0x2319e18;ROOT=0x231a2c8
TASKS=[ROOT+72*i for i in range(9)];SELF=TASKS[1];TARGET=TASKS[4]
OUTPUT=BASE+0x2000;INPUT=OUTPUT+0x20
def w(n):return struct.pack('<I',n&0xffffffff)
def h(n):return struct.pack('<H',n&0xffff)

WAKE_MARK=0x2743900;WAKE_PROBE=0x27b1000
def build_wakeup_probe(directory,symbols,service='native_ros_wup_tsk'):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    source=Path(__file__).resolve().parents[1]/'tests/fixtures/wakeup_callback_probe.c';tc=config.TOOLCHAIN
    obj=directory/'probe.o';script=directory/'probe.ld';elf=directory/'probe.elf';binary=directory/'probe.bin'
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-c',str(source),'-o',str(obj)],check=True)
    script.write_text(f'ENTRY(wakeup_callback_probe)\nSECTIONS {{ . = {WAKE_PROBE}; .probe : {{ *(.probe) *(.probe_body) }} '
        '/DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n'
        f'probe_ret_tmr = {symbols["native_ros_ret_tmr"]};\nprobe_release_task = {symbols[service]};\nprobe_wake_state = {WAKE_MARK};\n')
    subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    return binary,{'source_sha256':sha(source),'binary_sha256':sha(binary),'address':hex(WAKE_PROBE),'task_service_binding':service,'part_of_firmware':False}

def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288130)
    original=config.SOURCE.read_bytes()
    for at in [0x2252444,0x2252448]:assert struct.unpack_from('<I',original,64+at-0x2000000)[0]==ROOT
    def one(short,args,fix=(),label='',psr=0x71f,reply=0,expected=None):
        name='native_ros_'+short
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(GS)
        def put(a,b):
            data,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(data)-len(b),(hex(a),len(b))
            data[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for i,t in enumerate(TASKS):
            ring(t,[]);ring(t+8,[]);put(t+16,w(BASE+0x1800+16*i));put(t+24,w(0x2005000))
            put(t+52,w(100));put(t+56,h(3));put(t+60,bytes([3,0,0,1]));put(t+64,h(0x4020));put(t+68,w(0xdeadbeef))
        for i in range(8):ring(READY+8*i,[])
        ring(READY+3*8,[SELF]);ring(TIMER,[])
        put(CURRENT,w(SELF));put(EPOCH,h(3));put(TICK,w(100));put(INPUT,h(3)+b'\xa5\x5a'+w(100))
        for at,data in fix:
            if isinstance(data,list):ring(at,data)
            else:put(at,data)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            def schedule(remote,regs):return reply&0xffffffff,{'kind':'scheduler-return-fixture'}
            value,events=g.run(lookup[index][name],[v&0xffffffff for v in args],
                handlers={lookup[index]['native_ros_schedule']:schedule},psr=psr)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            results.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex()})
        if any(r!=results[0]for r in results[1:]):
            differences=[]
            for index in [1,2]:
                for region,start in [('arena',BASE),('globals',G)]:
                    a,b=map(bytes.fromhex,[results[0][region],results[index][region]])
                    differences.extend({'implementation':index,'address':hex(start+i),'old':v,'new':b[i]}
                        for i,v in enumerate(a)if v!=b[i])
            (out/'ros-wait-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'fix':[(hex(a),v if isinstance(v,list)else v.hex())for a,v in fix],
                'byte_differences':differences,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see ros-wait-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    for epoch in [0,1,0x7fff,0x8000,0xffff]:
        for tick in [0,1,0x7fffffff,0xffffffff]:
            for psr in [0,0x71f]:
                one('set_tim',[INPUT],[(INPUT,h(epoch)+b'\xa5\x5a'+w(tick))],
                    f'set-{epoch}-{tick}-{psr}',psr,expected=-33 if epoch&0x8000 else 0)
                one('get_tim',[OUTPUT],[(EPOCH,h(epoch)),(TICK,w(tick))],f'get-{epoch}-{tick}-{psr}',psr,expected=0)
    for address in [EPOCH-4,EPOCH,EPOCH+4,SELF+56]:
        one('get_tim',[address],label=f'get-alias-{address:x}',expected=0)
        one('set_tim',[address],[(address,h(7)+b'\xa5\x5a'+w(0xfffffffe))],label=f'set-alias-{address:x}',expected=0)
    for short in ['dly_tsk','tslp_tsk']:
        for timeout in [0,-1,-2,0x80000000,1,0x7fffffff]:
            for depth,status in [(0,0),(1,0),(0,1),(0,2),(255,0),(0,0xff)]:
                for queued in [0,1]:
                    error=-69 if depth or status&1 else -33 if ((timeout&0xffffffff)>=0x80000000 and timeout!=-1 or short=='dly_tsk'and timeout in [0,-1]) else 0
                    if not error and short=='tslp_tsk'and not queued and timeout==0:error=-85
                    one(short,[timeout],[(DEPTH,bytes([depth,status])),(SELF+58,h(queued))],
                        f'wait-validation-{short}-{timeout}-{depth}-{status}-{queued}',expected=error)
        for timeout in ([-1,1,2,7,0x7fffffff]if short=='tslp_tsk'else[1,2,7,0x7fffffff]):
            for epoch,tick in [(0,0),(3,100),(3,0xfffffffe),(0xffff,0xffffffff)]:
                for reply in [0,-85,-49]:
                    one(short,[timeout],[(EPOCH,h(epoch)),(TICK,w(tick)),(SELF+64,h(0))],
                        f'blocked-{short}-{timeout}-{epoch}-{tick}-{reply}',reply=reply,expected=reply)
        for queued in [1,2,0x7fff,0xffff]:
            one(short,[0],[(SELF+58,h(queued))],f'queued-wakeup-before-poll-{short}-{queued}',expected=0 if short=='tslp_tsk'else-33)
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for exists,state,queued in [(0,1,0),(1,1,0),(1,16,0),(1,4,1),(1,4,0),(1,0xff,0)]:
            at=TASKS[ident]if 0<=ident<=8 else TARGET
            error=-35 if ident<=0 or ident>=0x80000000 else -52 if ident>8 or not exists else -63 if at==SELF or state&16 else -73 if queued else 0
            one('wup_tsk',[ident],[(at+24,w(exists*0x2005000)),(at+63,bytes([state])),(at+58,h(queued))],
                f'wakeup-validation-{ident}-{exists}-{state}-{queued}',expected=error)
    for flags in [0,1,2,3,0x8001,0xffff]:
        for context in [0,1,2,255]:
            for timed in [False,True]:
                one('wup_tsk',[4],[(TARGET+63,b'\xa5'),(TARGET+62,bytes([context])),(TARGET+64,h(flags)),
                    (TIMER,[TARGET+8]if timed else[]),(READY+3*8,[SELF,TASKS[2]])],
                    f'wake-sleeper-{flags}-{context}-{timed}',reply=-42,expected=0)
    for priority in [0,3,7]:
        one('wup_tsk',[4],[(TARGET+60,bytes([priority])),(TARGET+63,b'\x04'),(TARGET+64,h(1))],
            f'wake-priority-{priority}',expected=0)
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for depth,status in [(0,0),(1,0),(0,1),(255,0xff)]:
            at=SELF if not ident else TASKS[ident]if 0<ident<=8 else TARGET
            for exists,state,queued in [(0,1,1),(1,16,2),(1,1,0),(1,4,0xffff)]:
                error=-35 if ident<0 or ident>=0x80000000 or(not ident and depth)else -52 if ident>8 or not exists else -63 if state&16 else 0
                one('can_wup',[OUTPUT,ident],[(DEPTH,bytes([depth,status])),(at+24,w(exists*0x2005000)),
                    (at+63,bytes([state])),(at+58,h(queued))],f'cancel-{ident}-{depth}-{status}-{exists}-{state}-{queued}',expected=error)
    for at in [TARGET+56,TARGET+60,TARGET+68,CURRENT,OUTPUT]:
        for queued in [0,1,0xffff]:
            one('can_wup',[at,4],[(TARGET+58,h(queued))],f'cancel-output-alias-{at:x}-{queued}',expected=0)
    return {'per_function':counts,'cases':records,'scope':{'description':__doc__,
        'scheduler_return_fixture':True,'queue_or_timer_fixtures':False,'TCB68_PSR_exact':True,
        'outer_PSR_callee_saved_and_SP_exact':True,'time_and_wakeup_output_alias_order_checked':True,
        'actual_suspended_task_resumption_tested':False,'physical_device':False}}
