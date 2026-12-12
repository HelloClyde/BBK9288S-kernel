"""Original/C/moved-C oracle for GetMessage and fixed-block pool semantics.

Real consumer, paint traversal and pool code execute. Only OS wait, LCD flush,
calloc/free bodies are fixtures. The native arithmetic helpers execute.
"""
import collections,hashlib,json,random,struct
BASE=0x27c0000;WINDOWS=[BASE+i*0x100 for i in range(4)];OUT=BASE+0x480
QUEUE=BASE+0x500;RING=BASE+0x600;NODES=BASE+0x800;LIST=BASE+0xa00
POOL=BASE+0xb00;ARENA=BASE+0xc00;FALLBACK=BASE+0x1100
DTQ=0x2293138;PAINT_STACK=0x22933e8;PAINT_ROOTS=0x2293218
DISPLAY=0x23806cc;NOTIFY_POOL=0x2293708;WAIT=0x27bfe00
CALLOC=0x20972da;FREE=0x2097514;SCREEN=0x2007124
def word(v):return struct.pack('<I',v&0xffffffff)

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928847);counts=collections.Counter();cases=[]
    def check(name,args,fix=(),label='',allocations=(),free_return=0,wake_flags=(0x80000000,),wake_time=None):
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(0x1400))
        def put(at,v):struct.pack_into('<I',raw,at-BASE,v&0xffffffff)
        for i,w in enumerate(WINDOWS):
            put(w,1|(0x11<<16));put(w+0xb8,WINDOWS[0]);put(w+0xc0,0);put(w+0xd0,0)
            put(w+0xdc,QUEUE);put(w+80,0);put(w+36,0)
            for j,v in enumerate([1,1,20,20]):put(w+4+4*j,v)
        q=struct.pack('<5I3i',0,0,0,WAIT,RING,3,0,0)+b''.join(word(WINDOWS[i%4])for i in range(16))+b''.join(word(0x12340000+i)for i in range(16))
        raw[QUEUE-BASE:QUEUE-BASE+len(q)]=q
        initial=[(BASE,raw),(DTQ,q),(NOTIFY_POOL,struct.pack('<4I',64,2,2,NODES)),
            (PAINT_STACK,b'\0'*512),(PAINT_ROOTS,b'\0'*16),(DISPLAY,b'\0'*8+struct.pack('<2I',160,240))]+list(fix)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for at,data in initial:r.write(at,data)
            alloc_index=0;wait_index=0
            def calloc(remote,regs):
                nonlocal alloc_index
                if alloc_index>=len(allocations):raise AssertionError('unexpected allocation '+label)
                result=allocations[alloc_index];alloc_index+=1
                n,size=regs[6:8];total=n*size;assert total<=0x400,(n,size,label)
                if result:remote.write(result,b'\0'*total)
                return result,{'kind':'calloc','args':[n,size],'result':result}
            def free(remote,regs):
                remote.write(regs[6],word(0xdddddddd))
                return free_return,{'kind':'free','args':[regs[6]]}
            def wait(remote,regs):
                nonlocal wait_index
                if wait_index>=len(wake_flags):raise AssertionError('consumer did not return after wake '+label)
                flags=wake_flags[wait_index];wait_index+=1;remote.write(regs[6],word(flags))
                if wake_time is not None:remote.write(args[0]+16,word(wake_time))
                return 0x12345678,{'kind':'wait','args':list(regs[6:8]),'wake_flags':flags}
            def screen(remote,regs):return 0,{'kind':'screen','args':list(regs[6:10])}
            value,events=g.run(lookup[index][name],args,handlers={lookup[index].get('native_runtime_calloc',CALLOC):calloc,
                lookup[index].get('native_runtime_free',FREE):free,WAIT:wait,lookup[index].get('native_gui_MemToScreen',SCREEN):screen})
            snapshot=[r.read(at,n).hex()for at,n in [(BASE,0x1400),(DTQ,160),(NOTIFY_POOL,16),
                (PAINT_STACK,512),(PAINT_ROOTS,16),(DISPLAY,16)]]
            results.append({'return':value,'events':events,'memory':snapshot})
        if any(v!=results[0]for v in results[1:]):
            (out/'consumer-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'allocations':allocations,'writes':[(hex(at),bytes(data).hex())for at,data in initial],
                'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see consumer-first-difference.json')
        counts[name]+=1;cases.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%100==0:print(f'Consumer/pool differential cases passed: {len(cases)}',flush=True)
    # Cached arenas, free/occupied markers, cursor exhaustion and fallback.
    for size in [8,12,36,40]:
        for count in [0,1,3,8]:
            for cursor in sorted({0,count//2,count,count+2}):
                for occupancy in [0,1,2,0xffffffff]:
                    area=b''.join(word(occupancy)+bytes([0xa5])*(size-4)for _ in range(max(count,1)))
                    fix=[(POOL,struct.pack('<4I',size,count,cursor,ARENA)),(ARENA,area)]
                    check('native_gui_block_alloc',[POOL],fix,label=f'cached-{size}-{count}-{cursor}-{occupancy}',allocations=[FALLBACK])
        for count in [0,1,3]:
            for first in [0,ARENA]:
                fix=[(POOL,struct.pack('<4I',size,count,7,0))]
                check('native_gui_block_alloc',[POOL],fix,label=f'initial-{size}-{count}-{first}',allocations=[first,FALLBACK])
        for cursor in [0,1,3,8]:
            for slot in [0,1,2]:
                header=ARENA+size*slot
                fix=[(POOL,struct.pack('<4I',size,3,cursor,ARENA)),(header,word(2))]
                check('native_gui_block_free',[POOL,header+4],fix,label=f'pooled-free-{size}-{cursor}-{slot}')
    for marker in [b'\0'*4,b'\1\0\0\0',b'\3\0\0\0',b'\0\0\x80\0',b'\1\xff\0\0',b'\xff'*4]:
        for returned in [0,1,0xffffffff]:
            check('native_gui_block_free',[POOL,FALLBACK+4],[(FALLBACK,marker)],label='header-'+marker.hex()+str(returned),free_return=returned)
    # Depth-first invalid-region traversal, including dirty parent priority.
    for bits in range(16):
        fix=[(WINDOWS[0]+0xc0,word(WINDOWS[1])),(WINDOWS[1]+0xd0,word(WINDOWS[2])),(WINDOWS[1]+0xc0,word(WINDOWS[3]))]
        fix +=[(w+80,word(0x12340000+i if bits&(1<<i)else 0))for i,w in enumerate(WINDOWS)]
        check('native_gui_internal_FindPaintWindow',[WINDOWS[0]],fix,label=f'dirty-tree-{bits}')
    # All class-priority combinations, present/absent notification and ring.
    flags_bits=[0x80000000,0x10000000,0x40000000,0x02000000,0x20000000,4]
    for mask in range(64):
        flags=sum(bit for i,bit in enumerate(flags_bits)if mask&(1<<i))
        for present in [False,True]:
            for window in [0,WINDOWS[0],WINDOWS[1]]:
                qaddr=DTQ if not window else QUEUE
                q=struct.pack('<5I3i',flags,NODES+4 if present else 0,NODES+68,WAIT,RING,3,1,2 if present else 1)
                fix=[(qaddr,q),(NODES,word(2)),(NODES+4,struct.pack('<7I',WINDOWS[2],0x133,1,2,3,4,5)),
                    (NODES+32,word(NODES+68)),(PAINT_ROOTS+12,word(LIST)),(LIST,struct.pack('<2I',WINDOWS[0],0)),
                    (WINDOWS[0]+80,word(1))]
                check('native_gui_GetMessage',[OUT,window],fix,label=f'priority-{mask}-{present}-{window:x}')
    for bit in range(16):
        for extra in [0,0xffff,0x70000]:
            flags=(1<<bit)|extra
            check('native_gui_GetMessage',[OUT,WINDOWS[0]],[(QUEUE,word(flags))],label=f'timer-{bit}-{extra:x}')
    # Paint stack construction, cover/occlusion and paint-drain wait paths.
    for dirty in range(8):
        for cover in [False,True]:
            fix=[(QUEUE,word(0x02000000)),(PAINT_ROOTS+12,word(LIST)),(PAINT_ROOTS,word(LIST+16)),
                (LIST,struct.pack('<4I',WINDOWS[0],LIST+8,WINDOWS[1],0)),(LIST+16,struct.pack('<2I',WINDOWS[2],0))]
            fix +=[(w+80,word(1 if dirty&(1<<i)else 0))for i,w in enumerate(WINDOWS[:3])]
            if cover:fix +=[(WINDOWS[0]+36,word(0x08000000)),(WINDOWS[0]+4,struct.pack('<4I',0,0,159,239))]
            check('native_gui_GetMessage',[OUT,WINDOWS[0]],fix,label=f'paint-list-{dirty}-{cover}')
    for index in [0,1,3,127,128,255]:
        fix=[(QUEUE,word(0x02000000)),(DISPLAY,bytes([1,index])),(PAINT_STACK,word(WINDOWS[0])*128),(WINDOWS[0]+80,word(1))]
        check('native_gui_GetMessage',[OUT,WINDOWS[0]],fix,label=f'paint-active-{index}')
    for flags in [0x80000000,0x20000000,1,0x10000000,0x40000000]:
        fix=[(QUEUE,struct.pack('<5I3i',0,NODES+4,NODES+4,WAIT,RING,3,1,2)),(NODES,word(2)),
            (NODES+32,word(0)),(NODES+4,struct.pack('<7I',WINDOWS[0],0x133,1,2,3,4,5))]
        check('native_gui_GetMessage',[OUT,WINDOWS[0]],fix,label=f'wake-{flags:x}',wake_flags=[0,flags],wake_time=0xa5a5a5a5)
    check('native_gui_GetMessage',[OUT,WINDOWS[0]],[(WINDOWS[0]+0xdc,word(0))],label='missing queue')
    check('native_gui_GetMessage',[RING,WINDOWS[0]],[(QUEUE,struct.pack('<5I3i',0x40000000,0,0,WAIT,RING,3,0,1))],label='output aliases ring slot')
    return {'per_function':counts,'cases':cases}
