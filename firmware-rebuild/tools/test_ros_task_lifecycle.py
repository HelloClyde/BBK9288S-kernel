"""Three-way task-lifecycle oracle, including real exit/first-dispatch paths.

Microcases use scheduler/selection-return fixtures, but real frame creation
and queue helpers. SDK void entries have no asserted R4 return. Separate
synthetic-input cases execute actual normal/IRQ restores or idle loops, with
no scheduler/context fixture. Deleted/dormant outgoing SP and inactive stack
are excluded only for task exit; bounds, alignment and guards remain checked.
For ext_tsk only, the current TCB's critical-helper PSR scratch may differ in
its low four condition bits after C arithmetic. Record the unmasked values;
IE/IPL/other bits and public RETI/restored context PSRs remain exact.
The real reset-to-first-task comparison is tools/test_ros_boot.py.
"""
import collections,hashlib,json,random,struct
from test_c_recovery import config,STACK,STOP
BASE=0x2740000;SIZE=0x5000;G=0x2319900;GS=0x1000
CURRENT=0x2319df8;DEPTH=0x2319e00;STATUS=DEPTH+1;PENDING=DEPTH+2;IRQ_SP=DEPTH+12
TIMER=0x2319e10;READY=0x2319e18;ROOT=0x231a2c8
TASKS=[ROOT+72*i for i in range(9)];SELF=TASKS[1];TARGET=TASKS[4];WAIT=BASE+0x100
def w(n):return struct.pack('<I',n&0xffffffff)
def h(n):return struct.pack('<H',n&0xffff)

def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288145);ext_scratch=[]
    raw_source=config.SOURCE.read_bytes()
    for at in [0x22523f8,0x2252428,0x225242c]:assert struct.unpack_from('<I',raw_source,64+at-0x2000000)[0]==ROOT
    def one(short,args=(),fix=(),label='',reply=0,expected=None,psr=0x71f):
        name='native_ros_'+short
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(a,data):
            region,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(region)-len(data),(hex(a),len(data))
            region[a-start:a-start+len(data)]=data
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for i,t in enumerate(TASKS):
            ring(t,[]);ring(t+8,[]);put(t+16,w(BASE+0x3000+16*i));put(t+20,w(BASE+0x1000+0x100*i))
            put(t+24,w(0x2005000+2*i));put(t+52,w(100));put(t+56,h(3));put(t+58,h(0xffff))
            put(t+60,bytes([3,3,0,16]));put(t+64,h(0x4020));put(t+68,w(0xdeadbeef))
        for p in list(range(8))+[-128,-1,127]:ring(READY+8*p,[])
        ring(READY+3*8,[SELF]);ring(TIMER,[]);ring(WAIT,[]);put(READY+64,w(0xffffffff))
        put(CURRENT,w(SELF));put(SELF+63,b'\x01');put(DEPTH,b'\0\0\0')
        for at,data in fix:
            if isinstance(data,list):ring(at,data)
            else:put(at,data)
        results=[];scratch=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            select=short=='sys_sta'
            def fixture(remote,regs):return reply&0xffffffff,{'kind':'selection-return-fixture'if select else'scheduler-return-fixture'}
            target=lookup[index]['native_ros_schedule_select'if select else'native_ros_schedule']
            value,events=g.run(lookup[index][name],[a&0xffffffff for a in args],handlers={target:fixture},
                psr=None if short in ('vcre_tsk','sys_sta')else psr)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            if short=='sta_tsk'and value==0:
                task=TASKS[args[0]];top=struct.unpack('<I',r.read(task+20,4))[0];frame=top-80
                old=bytes(arena[frame-BASE:frame-BASE+8]);entry=r.read(task+24,4)
                assert r.read(frame,80)==old+bytes(64)+w(16)+entry,(label,index,'initial task frame')
                assert r.read(CURRENT,4)==w(task)and r.read(task+16,4)==w(frame)
            if short=='sys_sta':assert r.read(IRQ_SP,4)==w(STACK)
            memory=bytearray(r.read(G,GS))
            if short=='ext_tsk':
                saved=struct.unpack_from('<I',memory,SELF+68-G)[0];scratch.append(saved)
                struct.pack_into('<I',memory,SELF+68-G,saved&~15)
            results.append({'return':None if short in ('ext_tsk','sys_sta')else value,'events':events,
                'arena':r.read(BASE,SIZE).hex(),'globals':memory.hex()})
        compare(name,label,results)
        if scratch:ext_scratch.append({'label':label,'raw_saved_PSR':list(map(hex,scratch))})
    def compare(name,label,results):
        if any(r!=results[0]for r in results[1:]):
            (out/'task-lifecycle-first-difference.json').write_text(json.dumps({'function':name,'label':label,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see task-lifecycle-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for priority in [-1,0,1,8,9,0x7fffffff,0x80000000]:
            for entry in [0,0x2005000,0xffffffff]:
                error=-35 if ident<=0 or ident>=0x80000000 else -52 if ident>8 else -33 if not 1<=priority<=8 else 0
                one('vcre_tsk',[ident,entry,priority,BASE+0x2000],label=f'create-validation-{ident}-{priority}-{entry}',expected=error)
    for state in [0,1,4,8,16,0xff]:
        for priority in [1,8]:
            for top in [0,BASE+1,0xffffffff]:
                one('vcre_tsk',[4,0,priority,top],[(TARGET+63,bytes([state])),(WAIT,[TARGET,TASKS[2]])],
                    f'create-overwrites-only-documented-fields-{state}-{priority}-{top}',expected=0)
    for depth,status in [(1,0),(0,3),(255,255)]:
        one('vcre_tsk',[4,0x2005000,1,BASE+0x2000],[(DEPTH,bytes([depth,status]))],f'create-no-service-context-guard-{depth}-{status}',expected=0)
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for exists in [0,1]:
            for state in [1,16,0xff]:
                for start_code in [0,0xffffffff]:
                    at=TASKS[ident]if 0<=ident<=8 else TARGET
                    error=-35 if ident<=0 or ident>=0x80000000 else -52 if ident>8 or not exists else -63 if not state&16 else 0
                    one('sta_tsk',[ident,start_code],[(at+24,w(0x2005000*exists)),(at+63,bytes([state]))],
                        f'start-validation-{ident}-{exists}-{state}-{start_code}',expected=error)
    for priority in [0,3,7,0x80,0xff]:
        one('sta_tsk',[4,0x12345678],[(TARGET+61,bytes([priority]))],f'start-frame-priority-{priority}-ignored-code',expected=0)
    for status in [0,1,2,3,4,0xff]:
        for reply in [0,-42,-85]:
            one('sta_tsk',[4,0x12345678],[(STATUS,bytes([status])),(WAIT,[TARGET,TASKS[2]])],
                f'start-queue-and-schedule-{status}-{reply}',reply=reply,expected=0)
    for ident in [-1,0,1,4,8,9,0x7fffffff,0x80000000]:
        for exists in [0,1]:
            for state in [0,1,4,8,16,0xff]:
                at=TASKS[ident]if 0<=ident<=8 else TARGET
                error=-35 if ident<=0 or ident>=0x80000000 else -52 if ident>8 or not exists else -63 if at==SELF or state&16 else 0
                one('ter_tsk',[ident],[(at+24,w(0x2005000*exists)),(at+63,bytes([state]))],
                    f'terminate-validation-{ident}-{exists}-{state}',expected=error)
    for context in [0,1,0xff]:
        for timed in [False,True]:
            for state in [1,4,0x0c]:
                for priority in [0,3,7,-128,127]:
                    one('ter_tsk',[4],[(TARGET+60,bytes([priority&255,3,context,state])),
                        (WAIT,[TARGET,TASKS[2]]),(TIMER,[TARGET+8]if timed else[])],
                        f'terminate-linked-{context}-{timed}-{state}-{priority}',expected=0)
    for state in [0,1,3,4,8,16,0xff]:
        for context in [0,1,0xff]:
            for status in [0,1,2,4,0xff]:
                one('ext_tsk',fix=[(SELF+63,bytes([state])),(SELF+62,bytes([context])),(STATUS,bytes([status]))],
                    label=f'exit-deferred-effects-{state}-{context}-{status}',reply=-42)
    for status in [0,1,2,3,4,7,0x80,0xff]:
        for depth in [0,1,0xff]:
            for pending in [0,0xff]:
                one('sys_sta',fix=[(DEPTH,bytes([depth,status,pending]))],label=f'first-select-effects-{status}-{depth}-{pending}',reply=-42)
    for short,args in [('sta_tsk',[4,0xffffffff]),('ter_tsk',[4]),('ext_tsk',[])]:
        for psr in [0,1,2,4,8,16,0x700,0x710,0x71f]:
            one(short,args,[(TARGET+63,b'\x10'if short=='sta_tsk'else b'\x04')],f'lifecycle-PSR-{short}-{psr}',psr=psr)

    transfer_count=collections.Counter()
    def transfer(short,full=False,priority=0,status=0,psr=0x71f,state=1,idle=False):
        name='native_ros_'+short
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(GS);stack=BASE+0x4800;frame=BASE+0x1200
        def put(a,data):
            region,start=(raw,BASE)if BASE<=a<BASE+SIZE else(glob,G);region[a-start:a-start+len(data)]=data
        def ring(head,nodes):
            chain=[head]+nodes
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for t in TASKS:
            ring(t,[]);ring(t+8,[]);put(t+24,w(0x2005000));put(t+60,bytes([7,7,0,1]));put(t+68,w(0xdeadbeef))
        for p in range(8):ring(READY+8*p,[])
        put(READY+64,w(0xffffffff));ring(TIMER,[])
        if short=='ext_tsk':ring(READY+7*8,[SELF]);put(SELF+63,bytes([state]))
        if not idle:ring(READY+8*priority,([SELF,TARGET]if short=='ext_tsk'and priority==7 else[TARGET]))
        put(CURRENT,w(SELF));put(DEPTH,bytes([0,status,0xa5]));put(TARGET+16,w(frame));put(TARGET+60,bytes([priority,3,int(full),3]))
        regs=[0x13579bdf^i*0x01010101 for i in range(21)];regs[15]=0;regs[17]=psr;regs[18]=stack
        target=[0xabcdef01^i*0x03030303 for i in range(16)];lo=0x76543210;hi=0xfedcba98;target_psr=0x710
        words=[hi,lo,*target,target_psr,STOP]if full else[0x89abcdef,*target[:4],target_psr,STOP]
        frame_bytes=struct.pack('<'+'I'*len(words),*words);put(frame,frame_bytes);put(stack,w(STOP));results=[];saved_sps=[];scratch=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,raw);r.write(G,glob);before=list(regs);before[16]=lookup[index][name];r.setregs(before)
            idle_pc=0x2094f04 if not index else lookup[index]['native_ros_schedule_idle']
            if idle:assert r.command(f'Z0,{idle_pc:x},2')=='OK'
            try:
                assert r.command('c').startswith(('T05','S05'));after=r.regs()
                if idle:
                    assert after[16]==idle_pc and after[0]==16 and after[17]==16 and after[18]==stack-4
                    assert r.read(CURRENT,4)==w(0);defined=[after[0],after[17],after[18]]
                else:
                    assert after[16]==STOP and after[17]==target_psr and after[18]==frame+len(frame_bytes)
                    if full:
                        assert after[:16]==target and after[19:21]==[lo,hi];defined=after[:16]+after[17:21]
                    else:
                        assert after[:4]==target[:4]and after[4]==0x89abcdef and after[15]==0
                        defined=after[:5]+[after[15],after[17],after[18]]
                    assert r.read(CURRENT,4)==w(TARGET)and r.read(TARGET+62,2)==b'\0\x01'
                assert r.read(frame,len(frame_bytes))==frame_bytes
                assert r.read(stack-0x180,0x40)==raw[stack-0x180-BASE:stack-0x140-BASE]
                memory=bytearray(r.read(G,GS))
                if short=='ext_tsk':
                    saved=struct.unpack_from('<I',memory,SELF+16-G)[0];assert stack-0x100<=saved<=stack-24 and not saved&3
                    assert r.read(SELF+63,1)==bytes([state|16|2])and r.read(SELF+24,4)==w(0x2005000)
                    saved_sps.append(hex(saved));struct.pack_into('<I',memory,SELF+16-G,0)
                    saved_psr=struct.unpack_from('<I',memory,SELF+68-G)[0];scratch.append(saved_psr)
                    struct.pack_into('<I',memory,SELF+68-G,saved_psr&~15)
                else:
                    assert r.read(IRQ_SP,4)==w(stack)and r.read(STATUS,1)==bytes([status&0xfc])
                results.append({'registers':defined,'globals_except_dormant_SP_for_exit':memory.hex(),
                    'arena_except_inactive_outgoing_stack':r.read(BASE,stack-0x180-BASE).hex()})
            finally:
                if idle:assert r.command(f'z0,{idle_pc:x},2')=='OK'
        label=f'lifecycle-real-transfer-{short}-{full}-{priority}-{status}-{psr}-{state}-{idle}'
        compare(name,label,results);transfer_count[short]+=1
        if scratch:ext_scratch.append({'label':label,'raw_saved_PSR':list(map(hex,scratch))})
    for full in [False,True]:
        for priority in [0,7]:
            for status in [0,1,2,3,4,7,0x80,0xff]:
                for psr in [0,0x71f]:transfer('sys_sta',full,priority,status,psr)
            for psr in [0,16,0x700,0x71f]:
                for state in [1,3]:transfer('ext_tsk',full,priority,0,psr,state)
    for status in [0,1,2,3,4,7,0x80,0xff]:
        for psr in [0,0x71f]:transfer('sys_sta',status=status,psr=psr,idle=True)
    return {'per_function':counts,'cases':records,'scope':{'description':__doc__,
        'scheduler_and_selection_return_fixture_in_microcases':True,'queue_or_initial_frame_fixtures':False,
        'microcase_all_bytes_except_ext_scratch_condition_bits_exact':True,'service_outer_PSR_and_callee_saved_SP_exact':True,
        'ext_scratch_PSR_condition_mask':15,'ext_scratch_PSR_noncondition_bits_exact':True,'ext_raw_scratch_PSR_observations':ext_scratch,
        'ext_scratch_contract':'critical-helper temporary only; factory BSET and C OR may leave different condition bits; public RETI and selected task PSRs remain exact',
        'SDK_void_R4_return_not_asserted':True,'initial_frame_ALR_AHR_preserved_and_GP_words_zeroed':True,
        'ignored_start_code_and_current_pointer_update_checked':True,'create_preserves_opaque_and_wakeup_fields':True,
        'real_ext_tsk_transfers':transfer_count['ext_tsk'],'real_sys_sta_restore_or_idle':transfer_count['sys_sta'],
        'real_transfer_scheduler_context_fixtures':False,'task_exit_transfer_exclusions':['inactive outgoing stack','dormant task saved SP; bounds/alignment checked'],
        'sys_sta_captures_original_entry_SP_and_preserves_CALL_shape':True,'physical_device':False}}
