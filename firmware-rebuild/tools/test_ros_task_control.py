"""Factory/linked-C/moved-C task-control oracle.

Only scheduler returns are fixtures. All queue operations, TCB/state writes,
CPU boundaries and output alias ordering execute in each implementation.
Microcases compare all captured arena/global bytes, TCB+68 PSR scratch and
public PSR exactly. Additional terminal task-clear cases execute real normal
and IRQ context transfers; only the deleted task's SP and inactive outgoing
stack are excluded there, with SP bounds/alignment and stack guards checked.
"""
import collections,hashlib,json,random,struct
from test_c_recovery import config
from test_c_recovery import STOP
BASE=0x2740000;SIZE=0x2000;G=0x2319900;GS=0x1000
CURRENT=0x2319df8;DEPTH=0x2319e00;STATUS=DEPTH+1;PENDING=DEPTH+2
TIMER=0x2319e10;READY=0x2319e18;ROOT=0x231a2c8
TASKS=[ROOT+72*i for i in range(9)];SELF=TASKS[1];TARGET=TASKS[4]
OUT=BASE+0x1f00;WAIT=BASE+0x100
def w(n):return struct.pack('<I',n&0xffffffff)
def h(n):return struct.pack('<H',n&0xffff)

def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288140)
    original=config.SOURCE.read_bytes()
    for at in range(0x2252430,0x2252444,4):assert struct.unpack_from('<I',original,64+at-0x2000000)[0]==ROOT
    def one(short,args=(),fix=(),label='',psr=0x71f,reply=0,expected=None,golden=()):
        name='native_ros_'+short
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(a,b):
            data,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(data)-len(b),(hex(a),len(b))
            data[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for i,t in enumerate(TASKS):
            ring(t,[]);ring(t+8,[]);put(t+16,w(BASE+0x1800+16*i));put(t+24,w(0x2005000));put(t+52,w(100))
            put(t+56,h(3));put(t+58,h(0));put(t+60,bytes([3,0xa5,0,1]));put(t+64,h(0x4020));put(t+68,w(0xdeadbeef))
        for i in list(range(8))+[-128,-1,127]:ring(READY+8*i,[])
        ring(READY+3*8,[SELF]);ring(TIMER,[]);ring(WAIT,[])
        put(CURRENT,w(SELF));put(DEPTH,b'\0\0\0');put(DEPTH+4,h(3));put(DEPTH+8,w(100))
        for a,b in fix:
            if isinstance(b,list):ring(a,b)
            else:put(a,b)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            def schedule(remote,regs):return reply&0xffffffff,{'kind':'scheduler-return-fixture'}
            value,events=g.run(lookup[index][name],[n&0xffffffff for n in args],
                handlers={lookup[index]['native_ros_schedule']:schedule},psr=psr)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            for at,data in golden:assert r.read(at,len(data))==data,(name,label,index,hex(at),'golden state')
            result={'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex()}
            if short=='get_tid':result['ALR_AHR']=g.last_regs[19:21]
            results.append(result)
        if any(r!=results[0]for r in results[1:]):
            differences=[]
            for index in [1,2]:
                for region,start in [('arena',BASE),('globals',G)]:
                    a,b=map(bytes.fromhex,[results[0][region],results[index][region]])
                    differences.extend({'implementation':index,'address':hex(start+i),'old':v,'new':b[i]}for i,v in enumerate(a)if v!=b[i])
            (out/'ros-task-control-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'fix':[(hex(a),v if isinstance(v,list)else v.hex())for a,v in fix],
                'byte_differences':differences,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see ros-task-control-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    for short in ['dis_dsp','ena_dsp']:
        for depth in [0,1,255]:
            for status in [0,1,2,3,4,5,7,8,0xff]:
                for pending in ([0,0xff]if short=='dis_dsp'else[0,1,2,3,0xff]):
                    one(short,fix=[(DEPTH,bytes([depth,status,pending]))],label=f'dispatch-{short}-{depth}-{status}-{pending}',
                        reply=-42,expected=-69 if depth or status==3 else 0)
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for priority in [-1,0,1,8,9,0x7fffffff,0x80000000]:
            for depth in [0,1]:
                error=-35 if ident<0 or ident>=0x80000000 or(not ident and depth)else -52 if ident>8 else -33 if not 1<=priority<=8 else 0
                one('chg_pri',[ident,priority],[(DEPTH,bytes([depth]))],f'priority-validation-{ident}-{priority}-{depth}',expected=error)
    for state in [0,1,2,3,4,8,12,16,0x45,0xff]:
        for exists in [0,1]:
            for priority in [1,8]:
                one('chg_pri',[4,priority],[(TARGET+24,w(exists)),(TARGET+63,bytes([state])),(WAIT,[TARGET,TASKS[2]])],
                    f'priority-state-{state}-{exists}-{priority}',reply=-42,expected=-52 if not exists else -63 if state&16 else 0)
    for priority in [-1,0,1,3,8,9,0x80000000]:
        for length in [0,1,3]:
            index=priority-1 if 1<=priority<=8 else 3
            one('rot_rdq',[priority],[(READY+8*index,[SELF,TARGET,TASKS[2]][:length])],
                f'rotate-{priority}-{length}',reply=-42,expected=-33 if not 0<=priority<=8 else 0)
    for priority in [-128,-1,0,3,7,127]:
        one('rot_rdq',[0],[(SELF+60,bytes([priority&255])),(READY+8*priority,[SELF,TARGET,TASKS[2]])],
            f'rotate-current-signed-priority-{priority}',reply=-42,expected=0)
    for short in ['rel_wai','sus_tsk','rsm_tsk']:
        for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
            for exists in [0,1]:
                for state in [1,8,16,0xff]:
                    at=TASKS[ident]if 0<=ident<=8 else TARGET
                    error=-35 if ident<=0 or ident>=0x80000000 else -52 if ident>8 or not exists else -63 if at==SELF or state&16 else 0
                    if not error:
                        if short=='rel_wai'and not state&~3:error=-63
                        if short=='sus_tsk'and state&8:error=-73
                        if short=='rsm_tsk'and state&24!=8:error=-63
                    one(short,[ident],[(at+24,w(exists)),(at+63,bytes([state]))],
                        f'control-ID-{short}-{ident}-{exists}-{state}',reply=-42,expected=error)
    for state in [0,1,2,3,4,8,12,16,20,0x45,0xff]:
        for context in [0,1,2,0xff]:
            for timed in [False,True]:
                one('rel_wai',[4],[(TARGET+63,bytes([state])),(TARGET+62,bytes([context])),(WAIT,[TARGET,TASKS[2]]),
                    (TIMER,[TARGET+8]if timed else[])],f'release-wait-{state}-{context}-{timed}',reply=-42,
                    expected=-63 if state&16 or not state&~3 else 0)
    for priority in [-128,-1,0,3,7,127]:
        one('rel_wai',[4],[(TARGET+60,bytes([priority&255])),(TARGET+63,b'\x0c'),(WAIT,[TARGET,TASKS[2]])],
            f'release-signed-priority-{priority}',expected=0)
    for state in list(range(32))+[0x45,0x80,0xf7,0xff]:
        one('sus_tsk',[4],[(TARGET+63,bytes([state]))],f'suspend-state-{state}',expected=-63 if state&16 else -73 if state&8 else 0)
        one('rsm_tsk',[4],[(TARGET+63,bytes([state]))],f'resume-state-{state}',reply=-42,expected=0 if state&24==8 else -63)
    for priority in [-128,-1,0,7,127]:
        for opaque,context in [(0,0),(0xff,0),(0,0xff),(0xff,0xff)]:
            one('rsm_tsk',[4],[(TARGET+60,bytes([priority&255,opaque,context,0x0c]))],
                f'resume-word-{priority}-{opaque}-{context}',expected=0)
    for current in [0,ROOT,SELF,TASKS[2],TASKS[8],SELF-1,SELF+1,0x80000000,0xffffffff]:
        for depth in [0,1,255]:
            low=((current-SELF)*0x38e38e39)&0xffffffff;value=((low if low<0x80000000 else low-0x100000000)>>3)+1
            one('get_tid',[OUT],[(CURRENT,w(current)),(DEPTH,bytes([depth]))],f'get-ID-{current:x}-{depth}',expected=0,golden=[(OUT,w(value))])
    for output in [CURRENT,DEPTH,SELF+24,SELF+60]:
        for depth in [0,1]:
            current=0 if depth and output==CURRENT else SELF
            low=((current-SELF)*0x38e38e39)&0xffffffff;value=((low if low<0x80000000 else low-0x100000000)>>3)+1
            one('get_tid',[output],[(DEPTH,bytes([depth]))],f'get-ID-output-alias-{output:x}-{depth}',expected=0,golden=[(output,w(value))])
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for exists in [0,1]:
            for depth in [0,1]:
                at=SELF if not ident else TASKS[ident]if 0<ident<=8 else TARGET
                error=-35 if ident<0 or ident>=0x80000000 or(not ident and depth)else -52 if ident>8 or not exists else 0
                one('task_query',[OUT,ident],[(DEPTH,bytes([depth])),(at+24,w(exists))],f'query-ID-{ident}-{exists}-{depth}',expected=error)
    for priority in [-128,-1,0,7,127]:
        for state in [0,4,8,16,0xff]:
            one('task_query',[OUT,4],[(TARGET+60,bytes([priority&255,0xa5,0xff,state]))],
                f'query-fields-{priority}-{state}',expected=0,golden=[(OUT,w(priority+1)+w(state))])
    for output in [CURRENT,DEPTH,TARGET+24,TARGET+60,TARGET+64,OUT]:
        one('task_query',[output,4],[(TARGET+63,b'\xff')],f'query-output-alias-{output:x}',expected=0)
    for state in [0,1,4,8,16,0xff]:
        for queued in [0,1,0xffff]:
            for reply in [0,-85,-42]:
                one('task_clear_current',fix=[(SELF+63,bytes([state])),(SELF+58,h(queued)),(TIMER,[SELF+8])],
                    label=f'clear-current-{state}-{queued}-{reply}',reply=reply,expected=reply)
    for short,args in [('dis_dsp',[]),('ena_dsp',[]),('chg_pri',[4,1]),('rot_rdq',[0]),('rel_wai',[4]),
            ('get_tid',[OUT]),('task_clear_current',[]),('task_query',[OUT,4]),('sus_tsk',[4]),('rsm_tsk',[4])]:
        for psr in [0,1,2,4,8,16,0x700,0x710,0x71f]:
            one(short,args,[(TARGET+63,b'\x0c')],f'control-PSR-{short}-{psr}',psr=psr,reply=-42)
    # Clearing the current task must actually leave that task, not only call
    # a scheduler-return fixture. Seed a different runnable task's native
    # normal/IRQ frame and let each real scheduler restore it. Outgoing stack
    # scratch and the deleted task's no-longer-live SP are implementation
    # artifacts; target frames, registers, PSR and remaining memory are exact.
    transfer_cases=0;name='native_ros_task_clear_current'
    if not only or name in only:
        for full in [False,True]:
            for priority in [0,7]:
                for psr in [0,16,0x700,0x71f]:
                    for pending in [0,1]:
                        raw=bytearray(rng.getrandbits(8)for _ in range(0x5000));glob=bytearray(GS)
                        stack=BASE+0x4800;frame=BASE+0x1200
                        def put(a,data):
                            region,start=(raw,BASE)if BASE<=a<BASE+len(raw)else(glob,G)
                            region[a-start:a-start+len(data)]=data
                        def ring(head,nodes):
                            chain=[head]+nodes
                            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
                        for t in TASKS:
                            ring(t,[]);ring(t+8,[]);put(t+24,w(0x2005000));put(t+60,bytes([7,0xa5,0,1]));put(t+68,w(0xdeadbeef))
                        for p in range(8):ring(READY+8*p,[])
                        ring(READY+7*8,[SELF]);ring(READY+8*priority,([SELF,TARGET]if priority==7 else[TARGET]))
                        ring(TIMER,[]);put(CURRENT,w(SELF));put(DEPTH,bytes([0,0,pending]));put(TARGET+16,w(frame))
                        put(TARGET+60,bytes([priority,0xa5,int(full),3]));put(stack,w(STOP))
                        regs=[0x13579bdf^i*0x01010101 for i in range(21)];regs[15]=0;regs[17]=psr;regs[18]=stack
                        target=[0xabcdef01^i*0x03030303 for i in range(16)];lo=0x76543210;hi=0xfedcba98;target_psr=0x710
                        words=[hi,lo,*target,target_psr,STOP]if full else[0x89abcdef,*target[:4],target_psr,STOP]
                        frame_bytes=struct.pack('<'+'I'*len(words),*words);put(frame,frame_bytes);results=[]
                        saved_sps=[]
                        for index,g in enumerate(guests):
                            r=g.remote;r.write(BASE,raw);r.write(G,glob);before=list(regs);before[16]=lookup[index][name];r.setregs(before)
                            assert r.command('c').startswith(('T05','S05'));after=r.regs()
                            assert after[16]==STOP and after[17]==target_psr and after[18]==frame+len(frame_bytes)
                            if full:
                                assert after[:16]==target and after[19:21]==[lo,hi];defined=after[:16]+after[17:21]
                            else:
                                assert after[:4]==target[:4]and after[4]==0x89abcdef and after[15]==0
                                defined=after[:5]+[after[15],after[17],after[18]]
                            assert r.read(CURRENT,4)==w(TARGET)and r.read(SELF+24,4)==w(0)
                            assert r.read(SELF+52,14)==b'\0'*11+b'\x02'+b'\0'*2
                            assert r.read(frame,len(frame_bytes))==frame_bytes
                            assert r.read(stack-0x180,0x40)==raw[stack-0x180-BASE:stack-0x140-BASE]
                            memory=bytearray(r.read(G,GS));saved=struct.unpack_from('<I',memory,SELF+16-G)[0]
                            assert stack-0x100<=saved<=stack-24 and not saved&3
                            saved_sps.append(hex(saved));struct.pack_into('<I',memory,SELF+16-G,0)
                            results.append({'registers':defined,'globals_except_deleted_SP':memory.hex(),
                                'arena_except_inactive_outgoing_stack':r.read(BASE,stack-0x180-BASE).hex()})
                        label=f'clear-current-real-transfer-{full}-{priority}-{psr}-{pending}'
                        if any(r!=results[0]for r in results[1:]):
                            (out/'task-clear-transfer-first-difference.json').write_text(json.dumps({'label':label,
                                'deleted_task_saved_SPs':saved_sps,'results':results},indent=2)+'\n')
                            raise AssertionError(label+'; see task-clear-transfer-first-difference.json')
                        counts[name]+=1;transfer_cases+=1;records.append({'function':name,'label':label,
                            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return {'per_function':counts,'cases':records,'scope':{'description':__doc__,'scheduler_return_fixture':True,
        'queue_fixtures':False,'TCB68_PSR_exact':True,'outer_PSR_callee_saved_and_SP_exact':True,
        'dispatch_exact_status_three_guard_checked':True,'get_tid_low_product_and_fallthrough_checked':True,
        'get_tid_ALR_AHR_exact':True,'output_alias_order_checked':True,'signed_priority_and_all_low_state_bits_checked':True,
        'real_clear_current_transfer_cases':transfer_cases,'clear_current_transfer_context_fixtures':False,
        'clear_current_transfer_exclusions':['inactive outgoing stack','deleted task saved SP; alignment/range checked'],
        'actual_GUI_task_resumption_tested':False,'physical_device':False}}
