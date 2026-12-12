"""Real three-way scheduler execution: policy and CPU context handoff.

No scheduler/queue/context fixture. Synthetic aligned TCBs, priority lists
and normal/full-interrupt frames are inputs. All defined restored registers,
PSR, SP, TCB/global bytes and live frames are compared. Inactive stack scratch
below the input frame is not an ABI output; stack guards are still checked.
The no-ready path is stopped at its real idle loop, not claimed to return.
"""
import collections,hashlib,json,random,struct
BASE=0x2740000;SIZE=0x5000;G=0x2319df8;GS=0x300
CURRENT=G;STATUS=G+9;PENDING=G+10;READY=G+32
TASKS=[BASE+0x100*(i+1)for i in range(5)];STACK=BASE+0x4800
STOP=0x27ff040;NORMAL=BASE+0x1200;IRQ=BASE+0x1600
def w(n):return struct.pack('<I',n&0xffffffff)
def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288119)
    def case(short,queues,contexts=None,states=None,status=0,pending=0xa4,psr=0x71f,current=True,label=''):
        name='native_ros_'+short
        if only and name not in only:return
        contexts=dict(contexts or{});states=dict(states or{})
        if short=='schedule_save_context':contexts[0]=1
        raw=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(a,b):
            data,start=(raw,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(data)-len(b)
            data[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+nodes
            for i,node in enumerate(chain):put(node,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for i,t in enumerate(TASKS):
            ring(t,[]);ring(t+8,[]);put(t+16,w(NORMAL if not contexts.get(i,0)&1 else IRQ))
            put(t+62,bytes([contexts.get(i,0),states.get(i,1)]))
        for priority in range(8):ring(READY+priority*8,[TASKS[i]for i in queues.get(priority,[])])
        put(READY+8*8,w(0xffffffff));put(CURRENT,w(TASKS[0]if current else 0))
        put(STATUS,bytes([status]));put(PENDING,bytes([pending]))
        regs=[0x13579bdf^i*0x01010101 for i in range(21)];regs[15]=0;regs[17]=psr;regs[18]=STACK
        target_regs=[0xabcdef01^i*0x03030303 for i in range(16)];target_regs[15]=0x24681357
        target_psr=0x710;lo=0x76543210;hi=0xfedcba98
        # Factory PUSHN/POPN place R0 first at the lowest frame address.
        normal=[0x89abcdef,*target_regs[:4],target_psr,STOP]
        irq=[hi,lo,*target_regs,target_psr,STOP]
        put(NORMAL,struct.pack('<7I',*normal));put(IRQ,struct.pack('<20I',*irq))
        if short=='schedule':
            put(STACK,w(STOP));put(STACK-24,w(0xdecafbad))
        elif short=='schedule_save_context':put(STACK,struct.pack('<20I',*irq))
        selected=next((i for priority in range(8)for i in queues.get(priority,[])if not states.get(i,1)&8),None)
        deferred=short=='schedule'and bool(status&7);idle=not deferred and selected is None
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,raw);r.write(G,glob);before=list(regs);before[16]=lookup[index][name];r.setregs(before)
            idle_pc=0x2094f04 if index==0 else lookup[index]['native_ros_schedule_idle']
            if idle:assert r.command(f'Z0,{idle_pc:x},2')=='OK'
            try:
                response=r.command('c');assert response.startswith(('T05','S05')),response
                after=r.regs();assert after[16]==(idle_pc if idle else STOP),list(map(hex,after))
            finally:
                if idle:assert r.command(f'z0,{idle_pc:x},2')=='OK'
            observed_current=struct.unpack('<I',r.read(CURRENT,4))[0]
            if deferred:
                assert after[:4]==regs[:4]and after[15]==0 and after[18]==STACK+4 and after[17]==psr
                assert after[4]==status&7 and observed_current==(TASKS[0]if current else 0)
                defined=after[:4]+[after[4],after[15],after[17],after[18]]
                frame=r.read(STACK-4,8)
            elif idle:
                assert after[17]==16 and after[0]==16 and observed_current==0
                assert after[18]==(STACK-24 if short=='schedule'else STACK)
                defined=[after[0],after[17],after[18]];frame=r.read(STACK,80)
            else:
                assert observed_current==TASKS[selected]
                full=bool(contexts.get(selected,0)&1)
                source=STACK if selected==0 and short in ('schedule','schedule_save_context')else(IRQ if full else NORMAL)
                if full:
                    assert after[:16]==target_regs,('IRQ registers',name,list(map(hex,after)))
                    assert after[19:21]==[lo,hi],('ALR/AHR',list(map(hex,after[19:21])))
                    assert after[17]==target_psr and after[18]==source+80
                    defined=after[:16]+after[17:21]
                elif selected==0 and short=='schedule':
                    assert after[:4]==regs[:4]and after[4]==0xdecafbad and after[15]==0
                    assert after[17]==psr and after[18]==STACK+4
                    defined=after[:5]+[after[15],after[17],after[18]]
                else:
                    assert after[:4]==target_regs[:4]and after[4]==normal[0]and after[15]==0,(name,label,index,'normal frame',list(map(hex,after)))
                    assert after[17]==target_psr and after[18]==source+28
                    defined=after[:5]+[after[15],after[17],after[18]]
                frame=r.read(source,80 if full else 28)
            # Original and C calls may use different inactive stack scratch.
            # All TCBs, both destination frames and the live source frame are
            # compared; the guard below a 256-byte test stack must survive.
            assert r.read(STACK-0x180,0x40)==raw[STACK-0x180-BASE:STACK-0x140-BASE]
            source_live=r.read(STACK-24,28)if short=='schedule'and not deferred else r.read(STACK,80)
            results.append({'registers':defined,'current':observed_current,'TCBs':r.read(BASE,0x800).hex(),
                'globals':r.read(G,GS).hex(),'normal_frame':r.read(NORMAL,28).hex(),'IRQ_frame':r.read(IRQ,80).hex(),
                'selected_live_frame':frame.hex(),'source_live_frame':source_live.hex()})
        if any(r!=results[0]for r in results[1:]):
            (out/'scheduler-first-difference.json').write_text(json.dumps({'name':name,'label':label,
                'queues':queues,'contexts':contexts,'states':states,'status':status,'pending':pending,
                'selected':selected,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see scheduler-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    for status in [1,2,3,4,5,6,7,0x81,0xff]:
        for pending in [0,1,0xa4,0xff]:
            for psr in [0,16,0x700,0x71f]:
                case('schedule',{7:[0]},status=status,pending=pending,psr=psr,label=f'deferred-{status}-{pending}-{psr}')
    for psr in [0,16,0x700,0x71f]:
        for state in [1,2,3,0x81,0xf7]:
            case('schedule',{7:[0]},states={0:state},psr=psr,label=f'same-task-{state}-{psr}')
    shapes=[{0:[1],7:[0]},{0:[2,1],7:[0]},{2:[1,2],7:[0]},{7:[0,1]},
        {0:[2,3],3:[1],7:[0]},{0:[2,3],7:[0,1]}]
    for short in ['schedule','schedule_save_context','schedule_select']:
        for context in [0,1,2,3,0xfe,0xff]:
            for shape_index,shape in enumerate(shapes):
                states={2:8,3:0x8c}
                case(short,shape,contexts={1:context},states=states,current=short!='schedule_select',
                    label=f'select-{short}-{shape_index}-{context}')
        for pending in [0,1,0xa4,0xff]:
            for shape in [{},{0:[1,2],7:[0]}]:
                case(short,shape,states={0:8,1:8,2:0xff},pending=pending,current=short!='schedule_select',
                    label=f'idle-{short}-{pending}-{bool(shape)}')
    # The internal save entry receives the full IRQ frame already on SP.
    for pending in [0,1,0xa4,0xff]:
        case('schedule_save_context',{7:[0]},pending=pending,label=f'IRQ-current-resume-{pending}')
    return {'per_function':counts,'cases':records,'scope':{'description':__doc__,
        'context_switch_fixtures':False,'normal_and_full_IRQ_frames_restored':True,'ALR_AHR_checked':True,
        'shared_interrupt_entry_paths_executed':True,'idle_stopped_at_real_loop':True,
        'all_live_frame_TCB_global_bytes_equal':True,'physical_device':False}}
