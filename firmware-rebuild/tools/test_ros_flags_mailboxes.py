"""Three-way ROS flag/mailbox oracle with real intrusive queue/timer helpers.

Only the scheduler's context transfer is a return fixture. Public returns,
service PSR, saved registers/SP and all arena/global bytes are compared.
The private main loads linked and relocated C modules into factory guests;
it does not patch NAND, boot a GUI or test physical IRQ/task resumption.
"""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config

BASE=0x2740000;SIZE=0x1800;G=0x2319900;GS=0x1100
CURRENT=0x2319df8;DEPTH=0x2319e00;TICK=0x2319e08;EPOCH=0x2319e04
TIMER=0x2319e10;READY=0x2319e18;FLAGS=0x2319f1c;MAIL=0x2319e64
TASKS=[0x231a2c8+72*i for i in range(9)];SELF=TASKS[1];WAITER=TASKS[4]
OUTPUT=BASE+0x100;MESSAGES=[BASE+0x200+i*0x20 for i in range(5)]
SHORTS=['set_flg','clr_flg','twai_flg','ref_flg','snd_msg','trcv_msg','ref_mbx','iset_flg','isnd_msg']
def w(n):return struct.pack('<I',n&0xffffffff)
def h(n):return struct.pack('<H',n&0xffff)

def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288146)
    scratch_records=[]
    source=config.SOURCE.read_bytes()
    for at,root in [(a,FLAGS if a<0x22523e8 else MAIL)for a in range(0x22523d8,0x22523f4,4)]:
        assert struct.unpack_from('<I',source,64+at-0x2000000)[0]==root
    def one(short,args,fix=(),label='',reply=-85,expected=None,psr=0x71f):
        name='native_ros_'+short
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(at,data):
            region,start=(arena,BASE)if BASE<=at<BASE+SIZE else(glob,G)
            assert start<=at<=start+len(region)-len(data),(hex(at),len(data))
            region[at-start:at-start+len(data)]=data
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for task in TASKS:
            ring(task,[]);ring(task+8,[]);put(task+16,w(BASE+0x1000+16*TASKS.index(task)))
            put(task+28,w(OUTPUT));put(task+32,w(OUTPUT));put(task+52,w(100));put(task+56,h(3))
            put(task+60,bytes([3,3,0,1]));put(task+64,h(0x2010));put(task+68,w(0xdeadbeef))
        for p in list(range(8))+[-128,-1,127]:ring(READY+8*p,[])
        ring(TIMER,[]);ring(READY+24,[SELF])
        for i in range(1,9):
            ring(MAIL+12*i,[]);put(MAIL+12*i+8,w(0))
            ring(FLAGS+20*i,[]);put(FLAGS+20*i+8,w(0));put(FLAGS+20*i+12,w(0));put(FLAGS+20*i+16,b'\0')
        for msg in MESSAGES:put(msg,w(0))
        put(CURRENT,w(SELF));put(DEPTH,b'\0\0');put(TICK,w(100));put(EPOCH,h(3))
        for at,data in fix:
            if isinstance(data,list):ring(at,data)
            else:put(at,data)
        results=[];scratch=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            def schedule(remote,regs):return reply&0xffffffff,{'kind':'scheduler-return-fixture'}
            value,events=g.run(lookup[index][name],[a&0xffffffff for a in args],
                handlers={lookup[index]['native_ros_schedule']:schedule},psr=psr)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            memory=bytearray(r.read(G,GS));saved=struct.unpack_from('<I',memory,SELF+68-G)[0];scratch.append(saved)
            results.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':memory.hex()})
        if any(r!=results[0]for r in results[1:]):
            (out/'flags-mailboxes-first-difference.json').write_text(json.dumps({'function':name,'label':label,
                'args':args,'fix':[(hex(a),b if isinstance(b,list)else b.hex())for a,b in fix],
                'TCB68_PSR_exact':list(map(hex,scratch)),'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see flags-mailboxes-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if sum(counts.values())%200==0:print('Flag/mailbox cases passed:',sum(counts.values()),flush=True)
    flag=FLAGS+20*4;mail=MAIL+12*4
    for ident in [-2147483648,-1,0,1,4,8,9,0x7fffffff]:
        error=-35 if ident<=0 else -52 if ident>8 else 0
        for bits in [0,1,0x55555555,0x80000000,0xffffffff]:
            for short in ['set_flg','iset_flg','clr_flg']:
                one(short,[ident,bits],[(flag+8,w(0xa5a5f0f0))],f'validation-{ident}-{bits:x}',expected=error)
        for short in ['ref_flg','ref_mbx']:
            one(short,[OUTPUT,ident],label=f'reference-empty-{ident}',expected=error)
        for short in ['snd_msg','isnd_msg']:
            for next_ in [0,MESSAGES[1],0xffffffff]:
                one(short,[ident,MESSAGES[0]],[(MESSAGES[0],w(next_))],f'send-validation-{ident}-{next_:x}',
                    expected=error or (-33 if next_ else 0))
    # Context, ID, pattern/mode and timeout error precedence, including arg 5.
    for lock,status in [(0,0),(1,0),(0,1),(0,2),(255,255)]:
        for ident in [-1,0,4,9]:
            for timeout in [-2147483648,-2,-1,0,1,2147483647]:
                error=-69 if lock or status&1 else -35 if ident<=0 else -52 if ident>8 else -33 if timeout<=-2 else None
                one('twai_flg',[OUTPUT,ident,1,2,timeout],[(DEPTH,bytes([lock,status]))],
                    f'flag-validation-{lock}-{status}-{ident}-{timeout}',expected=error or (-85 if timeout==0 else None))
                one('trcv_msg',[OUTPUT,ident,timeout],[(DEPTH,bytes([lock,status]))],
                    f'receive-validation-{lock}-{status}-{ident}-{timeout}',expected=error or (-85 if timeout==0 else None))
    for requested in [0,1,3,0x80000000,0xffffffff]:
        for mode in [0,1,2,3,4,0x80000000,0xffffffff]:
            for pattern in [0,1,2,3,0x80000000,0xffffffff]:
                error=-33 if not requested or mode>3 else 0 if (bool(requested&pattern)if mode&2 else requested&pattern==requested)else -85
                one('twai_flg',[OUTPUT,4,requested,mode,0],[(flag+8,w(pattern))],
                    f'poll-{requested:x}-{mode:x}-{pattern:x}',expected=error)
    # A flag has one waiter. Occupancy is checked before rewriting mode,
    # pattern or output, even when the existing pattern would satisfy a call.
    for mode in range(4):
        one('twai_flg',[OUTPUT,4,1,mode,0],[(flag,[WAITER]),(flag+8,w(0xffffffff))],
            f'single-waiter-{mode}',expected=-63)
    for short in ['set_flg','iset_flg']:
        for mode in [0,1,2,3,0xfe,0xff]:
            for pattern,bits,requested in [(0,0,1),(0,1,1),(1,2,3),(1,0,3),(0xffffffff,0,0),(0x80000000,0,0x80000000)]:
                for context in [0,1,255]:
                    fix=[(flag,[WAITER,TASKS[5]]),(flag+8,w(pattern)),(flag+12,w(requested)),(flag+16,bytes([mode])),
                        (WAITER+60,bytes([3,0,context,0xad])),(WAITER+64,h(0xffff)),(TIMER,[WAITER+8])]
                    one(short,[4,bits],fix,f'flag-wake-{mode}-{pattern:x}-{bits:x}-{requested:x}-{context}',expected=0)
    # Mailbox FIFO append and dequeue: dequeue deliberately leaves msg.next.
    for nodes in [[],MESSAGES[:1],MESSAGES[:2],MESSAGES[:4]]:
        fix=[(mail+8,w(nodes[0]if nodes else 0))]
        for i,msg in enumerate(nodes):fix.append((msg,w(nodes[i+1]if i+1<len(nodes)else 0)))
        for short in ['snd_msg','isnd_msg']:
            one(short,[4,MESSAGES[4]],fix,f'FIFO-append-{len(nodes)}',expected=0)
        one('trcv_msg',[OUTPUT,4,0],fix,f'FIFO-dequeue-{len(nodes)}',expected=0 if nodes else -85)
        one('ref_mbx',[OUTPUT,4],fix,f'FIFO-reference-{len(nodes)}',expected=0)
    for short in ['snd_msg','isnd_msg']:
        for priority in [-128,-1,0,3,7,127]:
            for context in [0,1,255]:
                for timed in [False,True]:
                    fix=[(mail,[WAITER,TASKS[5]]),(WAITER+60,bytes([priority&255,0,context,0xad])),
                        (WAITER+64,h(0xffff)),(TIMER,[WAITER+8]if timed else [])]
                    one(short,[4,MESSAGES[0]],fix,f'mail-wake-{priority}-{context}-{timed}',expected=0)
    # Finite/forever queues, scheduler return propagation, tick/epoch wrap.
    for timeout in [-1,1,2,7,0x7fffffff]:
        for tick,epoch in [(0,0),(100,3),(0xfffffffe,3),(0xffffffff,0xffff)]:
            for reply in [0,-85,-49]:
                fix=[(TICK,w(tick)),(EPOCH,h(epoch))]
                one('twai_flg',[OUTPUT,4,1,2,timeout],fix,f'flag-block-{timeout}-{tick}-{epoch}-{reply}',reply=reply,expected=reply)
                one('trcv_msg',[OUTPUT,4,timeout],fix,f'mail-block-{timeout}-{tick}-{epoch}-{reply}',reply=reply,expected=reply)
    # Reference IDs use the factory low-product arithmetic, also for native
    # ABI objects whose pointer is intentionally not aligned to a TCB slot.
    for node in [TASKS[1],WAITER,TASKS[8],BASE+0x500,0xfffffffc]:
        for short,head in [('ref_flg',flag),('ref_mbx',mail)]:
            # These services only inspect head.next; no node dereference.
            one(short,[OUTPUT,4],[(head,w(node))],f'reference-node-{node:x}',expected=0)
    for psr in [0,1,2,4,8,15,16,31,0x700,0x710,0x71f]:
        for short,args in [('set_flg',[4,1]),('clr_flg',[4,1]),('twai_flg',[OUTPUT,4,1,2,0]),
                ('ref_flg',[OUTPUT,4]),('snd_msg',[4,MESSAGES[0]]),('trcv_msg',[OUTPUT,4,0]),
                ('ref_mbx',[OUTPUT,4]),('iset_flg',[4,1]),('isnd_msg',[4,MESSAGES[0]])]:
            one(short,args,label=f'public-PSR-{psr:x}',psr=psr)
    return {'per_function':dict(counts),'cases':records,'scope':{'description':__doc__,
        'scheduler_return_fixture':True,'queue_and_timer_helpers_are_real':True,
        'all_arena_and_global_bytes_equal':True,'TCB68_PSR_exact':True,
        'public_PSR_and_callee_saved_registers_SP_exact':True,'fifth_stack_argument_tested':True,
        'physical_device':False,'NAND_opened':False,'actual_suspended_task_resumption_tested':False}}

def main():
    from link_c_module import build
    from test_system_c import OracleGuest
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/agent-flags/validation')
    p.add_argument('--profile',type=Path,default=ROOT/'firmware-rebuild/build/agent-flags/private-profile.json')
    p.add_argument('--only',action='append');a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    spec=json.loads(a.profile.read_text());linked=build(out/'linked',0x2396000,a.profile,image_link=True)
    moved=build(out/'moved',0x2700000,a.profile)
    lookup=[{f['name']:int(f['start'],16)for f in spec['functions']},
        {n:int(v,16)for n,v in linked['symbols'].items()},{n:int(v,16)for n,v in moved['symbols'].items()}]
    guests=[]
    try:
        for i,name in enumerate(['factory','linked-C','moved-C']):
            g=OracleGuest(config.SOURCE,out,name);guests.append(g)
            if i:g.remote.write(int([linked,moved][i-1]['address'],16),(out/['linked','moved'][i-1]/'C-probe.bin').read_bytes())
        report=exercise(guests,lookup,out,only=set(a.only or []))
        records=report.pop('cases');report.update(result='PASS',cases=len(records),reference_sha256=hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),linked=linked,moved=moved)
        with gzip.open(out/'cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
        (out/'flags-mailboxes-validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({k:v for k,v in report.items()if k not in ('linked','moved')},indent=2))
    finally:
        for g in guests:g.close()
if __name__=='__main__':main()
