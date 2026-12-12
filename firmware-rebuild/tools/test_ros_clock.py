"""Factory/C/moved-C clock and IRQ-entry oracle, with real CPU frames.

No clock, queue or IRQ-entry/exit trap. Synthetic TCBs/records are inputs;
compare globals, wait/ready/timer lists, wake results, register contracts and
saved IRQ frames. Clock preserves R0-R5, R15, PSR/SP; ent_int's special live
register outputs and an ent_int/ret_int round trip are checked separately.
"""
import collections,hashlib,json,random,struct
from test_c_recovery import STACK,STOP
BASE=0x2740000;SIZE=0x5000;G=0x2319df8;GS=0x500
TASKS=[BASE+0x100*i for i in range(1,7)];CBS=[BASE+0x900+i*0x80 for i in range(5)]
CURRENT=G;DEPTH=G+8;STATUS=G+9;PENDING=G+10;EPOCH=G+12;TICK=G+16;IRQ_SP=G+20
TIMER=G+24;READY=G+32;TIMEQ=0x2319e60;PENDQ=0x2319e68;STEP=0x22523f4
def w(n):return struct.pack('<I',n&0xffffffff)
def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288124)
    def clock(label,epoch=3,tick=99,step=1,tasks=(),callbacks=(),pending_cb=(),psr=0x71f,golden=None):
        name='native_ros_sys_clk'
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(a,b):
            data,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(data)-len(b)
            data[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for i,t in enumerate(TASKS):
            ring(t,[]);ring(t+8,[]);put(t+16,w(BASE+0x1800+16*i));put(t+62,bytes([i%2,0x45]));put(t+64,b'\x20\x00')
        for priority in range(8):ring(READY+8*priority,[])
        ring(READY+7*8,[TASKS[-1]])
        for i,(ep,deadline,wait,state,priority)in enumerate(tasks):
            t=TASKS[i];put(t+52,w(deadline));put(t+56,struct.pack('<H',ep&0xffff));put(t+60,bytes([priority,0,i%2,state]))
            put(t+64,struct.pack('<H',wait));ring(BASE+0x1100+16*i,[t]);put(BASE+0x1800+16*i,w(0xdecafbad))
        ring(TIMER,[TASKS[i]+8 for i in range(len(tasks))])
        for i,c in enumerate(CBS):
            ring(c,[]);put(c+8,w(0x27c0000));put(c+34,bytes([i&3]))
        for i,(ep,deadline)in enumerate(callbacks):put(CBS[i]+32,struct.pack('<H',ep&0xffff));put(CBS[i]+28,w(deadline))
        ring(TIMEQ,CBS[:len(callbacks)]);ring(PENDQ,[CBS[i]for i in pending_cb])
        put(CURRENT,w(TASKS[-1]));put(EPOCH,struct.pack('<H',epoch));put(TICK,w(tick));put(PENDING,b'\xa4')
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob);r.write(STEP,struct.pack('<H',step))
            g.run(lookup[index][name],[],psr=psr)
            after=g.last_regs
            assert after[:6]==[0x13579bdf^i*0x01010101 for i in range(6)],'clock lost R0-R5'
            if golden=='equal':
                assert r.read(TASKS[0]+63,1)==bytes([4]) and r.read(BASE+0x1800,4)==w(0xdecafbad)
                assert r.read(PENDQ,4)==w(CBS[0]),'callback equality must expire'
            if golden=='epoch-wrap':
                assert r.read(EPOCH,2)==b'\0\0'and r.read(TICK,4)==w(0)
                assert r.read(TASKS[0]+63,1)==bytes([0])and r.read(BASE+0x1800,4)==w(0)
                assert r.read(PENDQ,4)==w(CBS[0]),'untruncated epoch carry must participate in expiry'
            results.append({'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex(),'registers':after[:6]+[after[15],after[17],after[18]]})
        compare(name,label,results)
    def compare(name,label,results):
        if any(r!=results[0]for r in results[1:]):
            (out/'clock-first-difference.json').write_text(json.dumps({'function':name,'label':label,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see clock-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    def enter(label,depth,status,psr,round_trip=False):
        name='native_ros_ent_int'
        if only and name not in only:return
        raw=bytes(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(GS);top=BASE+0x2600
        struct.pack_into('<I',glob,IRQ_SP-G,top);glob[DEPTH-G]=depth;glob[STATUS-G]=status
        struct.pack_into('<2I',glob,PENDQ-G,PENDQ,PENDQ)
        values=[0x13579bdf^i*0x01010101 for i in range(21)];values[15]=0;values[17]=psr;values[18]=STACK
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,raw);r.write(G,glob);r.write(STACK,w(STOP)+w(0x10)+w(STOP))
            v=list(values);v[16]=lookup[index][name];r.setregs(v)
            response=r.command('c');assert response.startswith(('T05','S05')),response
            after=r.regs();assert after[16]==STOP and after[18]==STACK+4
            assert after[17]==psr&~15,'ent_int must reproduce factory C/Z/V/N'
            expected=list(values[:16]);expected[0]=IRQ_SP;expected[1]=top-68;expected[2]=STACK-8;expected[4]=depth+1
            assert after[:16]==expected,(label,index,'entry registers',list(map(hex,after)))
            assert after[19:21]==values[19:21]
            frame=r.read(top-68,68)
            assert frame==struct.pack('<17I',values[20],values[19],*values[:15]),'bad native 68-byte save frame'
            entry_result={'registers':after[:16]+after[17:21],'frame':frame.hex(),'globals':r.read(G,GS).hex()}
            if round_trip:
                v=list(after);v[16]=lookup[index]['native_ros_ret_int'];v[18]-=4;r.write(v[18],w(0x27ff000));r.setregs(v)
                assert r.command('c').startswith(('T05','S05'));after=r.regs()
                assert after[16]==STOP and after[18]==STACK+12 and after[17]==0x10
                assert after[:16]==values[:16]and after[19:21]==values[19:21]
                assert r.read(IRQ_SP,4)==w(top)and r.read(DEPTH,1)==bytes([depth])
            results.append({'entry':entry_result,'after_pair':after[:16]+after[17:21],
                'globals':r.read(G,GS).hex(),'saved_IRQ':r.read(top-68,68).hex()})
        compare(name,label,results)
    clock('equal-deadlines-have-different-task-callback-semantics',tasks=[(3,100,2,4,3)],callbacks=[(3,100)],golden='equal')
    clock('epoch-register-carry-is-not-truncated',epoch=0xffff,tick=0xffffffff,step=1,
        tasks=[(0,0xffffffff,2,4,3)],callbacks=[(0,0xffffffff)],golden='epoch-wrap')
    for epoch in [0,3,0x7fff,0x8000,0xffff]:
        for tick in [0,99,0xfffffffe,0xffffffff]:
            for step in [0,1,7,0xffff]:
                now=(tick+step)&0xffffffff
                tasks=[(epoch,(now-1)&0xffffffff,2,0x45,3),(epoch,now,0x20,0xff,7),(epoch,(now+1)&0xffffffff,0x8002,4,0)]
                callbacks=[(epoch,(now-1)&0xffffffff),(epoch,now),(epoch,(now+1)&0xffffffff)]
                clock(f'clock-boundary-{epoch}-{tick}-{step}',epoch,tick,step,tasks,callbacks,pending_cb=[4])
    for wait in [0,1,2,0x20,0x8002,0xffff]:
        for state in [0,4,0x45,0xff]:
            for priority in [0,3,7]:
                clock(f'wake-result-{wait}-{state}-{priority}',tasks=[(3,1,wait,state,priority)],callbacks=[(3,100)],pending_cb=[4])
    for psr in [0,1,2,4,8,16,0x700,0x710,0x71f]:
        clock(f'clock-PSR-{psr}',psr=psr)
        for depth in [0,1,2,254,255]:
            for status in [0,1,4,0xff]:enter(f'IRQ-entry-{psr}-{depth}-{status}',depth,status,psr)
    for depth in [0,1,2,254,255]:enter(f'IRQ-entry-exit-pair-{depth}',depth,4,0x700,round_trip=True)
    return {'per_function':counts,'cases':records,'scope':{'description':__doc__,
        'clock_task_strict_and_callback_inclusive_boundary_checked':True,'untruncated_epoch_carry_checked':True,
        'entry_all_live_registers_and_68_byte_frame_checked':True,'real_entry_exit_round_trip_checked':True,
        'clock_queue_or_context_fixtures':False,'physical_device':False}}
