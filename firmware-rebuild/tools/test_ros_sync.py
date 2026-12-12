"""Three-way ROS queues/semaphores; only context switching is a fixture.

Queue links, timer ordering, flags, results and PSR/ABI preservation execute
in each implementation. All arena/global bytes including TCB+68 saved PSR
are compared exactly. This does not test suspended task resumption or interrupts.
"""
import collections,hashlib,json,random,struct
BASE=0x2740000;SIZE=0x1000;G=0x2319a00;GS=0xb00
CURRENT=0x2319df8;READY=0x2319e18;TIMER=0x2319e10;SEMS=0x2319ec4
TASKS=[BASE+0x100*i for i in range(1,6)];SCHEDULE=0x2094ea6
def w(n):return struct.pack('<I',n&0xffffffff)
def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288116)
    def one(short,args,fix=(),label='',psr=0,reply=0):
        name='native_ros_'+short
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(SIZE))
        glob=bytearray(GS)
        def put(a,b):
            region,start=(raw,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(region)-len(b),(hex(a),len(b))
            region[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,node in enumerate(chain):put(node,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for a in TASKS:
            ring(a,[]);ring(a+8,[]);put(a+16,w(BASE+0xc00+TASKS.index(a)*16));put(a+52,w(100))
            put(a+56,struct.pack('<h',3));put(a+60,bytes([7,0,0,1]));put(a+64,b'\x10\x40')
            put(a+68,w(0xdeadbeef))
        for i in range(16):ring(READY+8*i,[])
        for i in [-128,127]:ring(READY+8*i,[])
        ring(TIMER,[])
        for i in range(1,9):ring(SEMS+12*i,[]);put(SEMS+12*i+8,bytes([3,0,0xa5,0x5a]))
        put(CURRENT,w(TASKS[0]));put(0x2319e04,b'\x03\x00');put(0x2319e08,w(100))
        for a,b in fix:
            if isinstance(b,list):ring(a,b)
            else:put(a,b)
        results=[];exact=[]
        for index,g in enumerate(guests):
            g.remote.write(BASE,raw);g.remote.write(G,glob)
            def schedule(remote,regs):
                return reply&0xffffffff,{'kind':'context-switch-fixture'}
            preserve=None if short=='vchg_semcnt'else psr
            schedule_pc=lookup[index].get('native_ros_schedule',SCHEDULE)
            value,events=g.run(lookup[index][name],args,handlers={schedule_pc:schedule},psr=preserve)
            arena=bytearray(g.remote.read(BASE,SIZE));globals_=g.remote.read(G,GS)
            at=TASKS[0]+68-BASE;actual=struct.unpack_from('<I',arena,at)[0];exact.append(actual)
            results.append({'return':value,'events':events,'arena':arena.hex(),'globals':globals_.hex()})
        if any(r!=results[0]for r in results[1:]):
            (out/'ros-sync-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'fix':[(hex(a),b if isinstance(b,list)else b.hex())for a,b in fix],
                'scratch_PSR_exact':exact,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see ros-sync-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    head=BASE+0x800;other=BASE+0x820;a,b,c=TASKS[1:4]
    for psr in [0,1,2,4,8,15,16,31,0x700,0x710,0x71f]:
        for dest,source,nodes,move in [(head,other,[],a),(head,other,[a],a),(head,other,[a,b,c],b),
                (head,head,[a,b,c],a),(head,head,[a,b,c],c)]:
            fix=[(head,[]),(other,[]),(source,nodes)]
            one('queue_move',[dest,move],fix,label=f'queue-move-{source:x}-{nodes}-{move:x}-{psr:x}',psr=psr)
        for nodes,remove in [([],a),([a],a),([a,b,c],b),([a,b,c],a),([a,b,c],c)]:
            one('queue_remove',[remove],[(head,nodes)],label=f'queue-remove-{nodes}-{remove:x}-{psr:x}',psr=psr)
    # Signed 16-bit epoch ordering, unsigned tick ordering, equal keys stable.
    keys=[(-32768,0),(-1,0xffffffff),(0,0),(0,10),(1,0),(32767,0xffffffff)]
    for epoch,tick in keys:
        for existing in [[],keys,[(0,10)]*3]:
            nodes=TASKS[1:1+min(3,len(existing))];fix=[(TIMER,[n+8 for n in nodes])]
            for node,(ep,t)in zip(nodes,existing):fix.extend([(node+56,struct.pack('<h',ep)),(node+52,w(t))])
            fix.extend([(TASKS[0]+56,struct.pack('<h',epoch)),(TASKS[0]+52,w(tick))])
            one('timer_insert',[TASKS[0]+8],fix,label=f'timer-{epoch}-{tick}-{existing}',psr=0x71f)
    for ident in [0,-1,1,4,8,9,0x7fffffff,0x80000000,0xffffffff]:
        for n in [0,1,3,255,256,0xffffffff]:
            one('vchg_semcnt',[ident&0xffffffff,n],label=f'sem-count-{ident}-{n}')
        for short in ['sig_sem','isig_sem']:
            for maximum,count in [(0,0),(1,0),(1,1),(3,2),(3,255),(255,254)]:
                fix=[(SEMS+12*4+8,bytes([maximum,count]))]
                one(short,[ident&0xffffffff],fix,label=f'signal-{ident}-{maximum}-{count}',psr=0x71f)
    for ident in [0,-1,1,4,8,9]:
        for timeout in [-2147483648,-2,-1,0,1,7,2147483647]:
            for lock,status in [(0,0),(1,0),(0,1),(0,2)]:
                fix=[(0x2319e00,bytes([lock,status])),(SEMS+12*4+9,b'\x02')]
                one('twai_sem',[ident&0xffffffff,timeout&0xffffffff],fix,
                    label=f'wait-validation-{ident}-{timeout}-{lock}-{status}',psr=0x710,reply=-85)
    # Wake one of multiple blocked tasks, with and without timer membership.
    for short in ['sig_sem','isig_sem']:
        for priority in [0,7,-1,-128,127]:
            for context in [0,1,2,255]:
                for timed in [False,True]:
                    node=TASKS[1];sem=SEMS+12*4
                    fix=[(sem,[node,TASKS[2]]),(node+60,bytes([priority&255,0,context,0xad])),
                        (node+64,b'\xff\xff'),(TIMER,[node+8]if timed else[])]
                    one(short,[4],fix,label=f'wake-{priority}-{context}-{timed}',psr=0x71f,reply=-42)
    # Queue the current task, finite/forever waits, rollover and epoch wrap.
    for timeout in [-1,1,2,7,0x7fffffff]:
        for tick,epoch in [(0,0),(100,3),(0xfffffffe,3),(0xffffffff,0xffff)]:
            for reply in [0,-85,-49]:
                one('twai_sem',[4,timeout&0xffffffff],[(READY+7*8,[TASKS[0]]),(0x2319e08,w(tick)),
                    (0x2319e04,struct.pack('<H',epoch))],label=f'wait-block-{timeout}-{tick}-{epoch}-{reply}',
                    psr=0x71f,reply=reply)
    scope={'description':__doc__,'context_switch_fixture':True,'queue_helper_fixtures':False,
        'outer_PSR_and_callee_saved_SP_exact':True,'TCB68_PSR_exact':True,
        'actual_suspended_task_resumption_tested':False,'physical_device':False}
    return {'per_function':counts,'cases':records,'scope':scope}
