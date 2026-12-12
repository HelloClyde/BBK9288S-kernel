"""Three-way factory heap and byte-runtime oracle, including action sequences.

Only ROS semaphore wait/signal bodies are fixtures. Heap metadata movement,
splitting/coalescing, allocation wrappers and byte/string code execute. The
arena is private scratch RAM. No NAND, filesystem or physical device opens.
"""
import collections,hashlib,json,random,struct
BASE=0x2740000;SIZE=0x1000;DATA=BASE+0x100;HIGH=BASE+0xe00
GLOBALS=0x231a790;ERRNO=0x2268278;WAIT=0x209331c;SIGNAL=0x2093274
SOURCE=BASE+0x100;SECOND=BASE+0x300;TARGET=BASE+0x500
def word(v):return struct.pack('<I',v&0xffffffff)
def exercise(guests,lookup,out,only=None):
    rng=random.Random(9288109);counts=collections.Counter();cases=[];sequences=[];unsafe_cases=[]
    def run(actions,descriptors=(),fix=(),label='',wait_result=0,signal_result=0):
        if only and any(name not in only for name,args in actions):return
        raw=bytearray(rng.getrandbits(8)for _ in range(SIZE));data_end=DATA
        for i,(n,used)in enumerate(descriptors):
            assert n%4==0
            at=HIGH-8*(i+1);struct.pack_into('<2I',raw,at-BASE,data_end,n|bool(used));data_end+=n
        initial=[(BASE,raw),(GLOBALS,struct.pack('<5I',DATA,HIGH,data_end,HIGH-8*(len(descriptors)+1),len(descriptors))),
            (ERRNO,word(0xa5a5a5a5))]+list(fix)
        for g in guests:
            for a,b in initial:g.remote.write(a,b)
        allocated=[];sequence=[]
        for ordinal,(name,args)in enumerate(actions):
            call_args=[allocated[x[1]]if isinstance(x,tuple)and x[0]=='result'else x for x in args]
            results=[]
            for index,g in enumerate(guests):
                def wait(remote,regs):return wait_result&0xffffffff,{'kind':'wait','args':list(regs[6:8]),'return':wait_result&0xffffffff}
                def signal(remote,regs):return signal_result&0xffffffff,{'kind':'signal','args':[regs[6]],'return':signal_result&0xffffffff}
                wait_pc=lookup[index].get('native_ros_twai_sem',WAIT);signal_pc=lookup[index].get('native_ros_sig_sem',SIGNAL)
                value,events=g.run(lookup[index][name],call_args,handlers={wait_pc:wait,signal_pc:signal})
                results.append({'return':value,'events':events,'arena':g.remote.read(BASE,SIZE).hex(),
                    'heap_globals':g.remote.read(GLOBALS,20).hex(),'errno':g.remote.read(ERRNO,4).hex()})
            if any(r!=results[0]for r in results[1:]):
                (out/'heap-first-difference.json').write_text(json.dumps({'function':name,'label':label,'ordinal':ordinal,
                    'args':call_args,'writes':[(hex(a),bytes(b).hex())for a,b in initial],'actions':actions,
                    'prior_steps':sequence,'results':results},indent=2)+'\n')
                raise AssertionError(name+' '+label+'; see heap-first-difference.json')
            allocated.append(results[0]['return']);counts[name]+=1
            record={'function':name,'label':f'{label} step-{ordinal}',
                'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()}
            cases.append(record);sequence.append({'function':name,'args':call_args,'return':results[0]['return']})
            if len(cases)%100==0:print(f'Heap/runtime differential actions passed: {len(cases)}',flush=True)
        if label.startswith(('fragmentation-sequence-','free-order-')):
            final=struct.unpack('<5I',bytes.fromhex(results[0]['heap_globals']))
            assert final==(DATA,HIGH,DATA,HIGH-8,0),('factory heap did not fully reclaim the sequence',label,final)
        if len(actions)>1:sequences.append({'label':label,'actions':sequence,
            'all_live_allocations_released':label.startswith(('fragmentation-sequence-','free-order-'))})
    def one(name,args,**kw):run([(name,args)],**kw)
    for first,last in [(DATA,HIGH),(DATA+1,HIGH-1),(DATA+3,DATA+16),(DATA,DATA+15),(DATA,DATA+16),
            (DATA+4,DATA),(0xfffffff0,0xffffffff),(0xffffffff,15)]:
        one('native_heap_init',[first,last],label=f'init-{first:x}-{last:x}')
    shapes=[(),((16,True),),((16,False),(32,True)),((64,False),(16,True)),
        ((16,True),(32,False),(48,True)),((16,False),(32,True),(48,False),(64,True)),
        ((16,True),(32,False),(48,False),(64,True))]
    for shape in shapes:
        for request in [0,1,2,3,4,8,16,17,31,32,48,63,64,65,128,0xfffffffd,0xfffffffe,0xffffffff]:
            for name in ['native_heap_allocate','native_runtime_malloc']:
                one(name,[request],descriptors=shape,label=f'allocate-{shape}-{request:x}')
    for gap in [0,4,7,8,12,16]:
        one('native_heap_allocate',[8],fix=[(GLOBALS+8,word(HIGH-8-gap))],label=f'gap-{gap}')
    for shape in shapes:
        pointers=[0,DATA-4,DATA+1,DATA+0x888]
        cursor=DATA
        for n,used in shape:pointers.append(cursor);cursor+=n
        for pointer in pointers:
            for name in ['native_heap_release','native_runtime_free','native_heap_block_size']:
                one(name,[pointer],descriptors=shape,label=f'release-size-{shape}-{pointer:x}')
    # Include both-neighbor coalescing, top trimming and zero/failed requests.
    for seed in range(16):
        local=random.Random(1000+seed);actions=[];live=[]
        for k in range(18):
            if live and local.randrange(3)==0:
                j=local.randrange(len(live));old=live.pop(j)
                if local.randrange(2):
                    size=local.choice([0,4,12,24,80])
                    if size:live.append(len(actions))
                    actions.append(('native_runtime_realloc',[('result',old),size]))
                else:actions.append(('native_runtime_free',[('result',old)]))
            else:
                live.append(len(actions))
                if local.randrange(2):actions.append(('native_runtime_malloc',[local.choice([1,4,8,12,32,100])]))
                else:actions.append(('native_runtime_calloc',[local.choice([1,2,3]),local.choice([1,2,3,7,16])]))
        for old in reversed(live):actions.append(('native_runtime_free',[('result',old)]))
        run(actions,label=f'fragmentation-sequence-{seed}')
    for order in [[0,1,2],[1,0,2],[0,2,1],[2,1,0],[1,2,0],[2,0,1]]:
        actions=[('native_runtime_malloc',[16]),('native_runtime_malloc',[32]),('native_runtime_malloc',[48])]
        actions +=[('native_runtime_free',[('result',i)])for i in order]
        run(actions,label=f'free-order-{order}')
    for flags in [0x80000001,0x80000011,0xffffffff,0x7fffffff]:
        one('native_heap_block_size',[DATA],descriptors=[(16,True)],
            fix=[(HIGH-4,word(flags))],label=f'block-size-mask-{flags:x}')
        one('native_heap_block_size',[DATA+64],fix=[(HIGH-8,word(DATA+64)),(HIGH-4,word(flags))],
            label=f'unused-descriptor-lookup-{flags:x}')
    for n in [0,1,2,3,7,0x80000000,0xffffffff]:
        for size in [0,1,2,3,5,8,0xfffffffd,0xffffffff]:
            stride=((size+3)&0xfffffffc)if size>2 else size
            total=(n*stride)&0xffffffff;aligned=(total+3)&0xfffffffc
            if n and size and total>0x800 and ((aligned+8)&0xffffffff)<HIGH-DATA:
                unsafe_cases.append({'function':'calloc','count':n,'size':size,'bytes':total,
                    'reason':'wrapped allocation can succeed then clear billions of bytes'})
                continue
            one('native_runtime_calloc',[n,size],label=f'calloc-{n:x}-{size:x}')
    for old in [0,DATA,DATA+1,DATA+64,0xffffffff]:
        for size in [0,1,4,8,12,16,32,128,0xfffffff0]:
            one('native_runtime_realloc',[old,size],descriptors=[(12,True),(20,True)],label=f'realloc-{old:x}-{size:x}')
    # Lock errors are intentionally ignored by the original wrappers.
    for name,args in [('native_runtime_malloc',[16]),('native_runtime_calloc',[2,3]),('native_runtime_free',[0])]:
        one(name,args,wait_result=-9,signal_result=-42,label='semaphore errors ignored '+name)
    for n in [1,2,3,5,12,31]:
        for name in ['native_heap_shift_lower','native_heap_shift_higher']:
            one(name,[BASE+0x700,n],label=f'descriptor-copy-{name}-{n}')
    for n in [1,2,3,4,7,16,63,128,255]:
        one('native_runtime_zero_bytes',[TARGET+1,n],label=f'zero-{n}')
    texts=[b'',b'a',b'aa',b'aaaab',b'aaab',b'ababa',b'bab',bytes([0xff,0x80,1]),b'a'*63]
    for text in texts:
        fixes=[(SOURCE,text+b'\0'),(SECOND,text+b'\0')]
        one('native_runtime_strlen',[SOURCE],fix=fixes,label=f'length-{text.hex()}')
        one('native_runtime_strcpy',[TARGET+1,SOURCE],fix=fixes,label=f'copy-{text.hex()}')
        one('native_runtime_strcat',[TARGET+1,SOURCE],fix=fixes+[(TARGET+1,b'prefix\0')],label=f'cat-{text.hex()}')
        for needle in [0,1,0x61,0x62,0x80,0xff,0x100,0xffffffff]:
            for name in ['native_runtime_strchr','native_runtime_strrchr']:
                one(name,[SOURCE,needle],fix=fixes,label=f'search-char-{text.hex()}-{needle:x}')
        for other in texts:
            fixes=[(SOURCE,text+b'\0'),(SECOND,other+b'\0')]
            one('native_runtime_strcmp',[SOURCE,SECOND],fix=fixes,label=f'compare-{text.hex()}-{other.hex()}')
            one('native_runtime_strstr',[SOURCE,SECOND],fix=fixes,label=f'substring-{text.hex()}-{other.hex()}')
            for n in [0,1,4,64]:
                one('native_runtime_strncmp',[SOURCE,SECOND,n],fix=fixes,label=f'compare-count-{text.hex()}-{other.hex()}-{n}')
        for n in [0,1,2,7,64]:
            one('native_runtime_strncpy',[TARGET+1,SOURCE,n],fix=[(SOURCE,text+b'\0')],label=f'padded-copy-{text.hex()}-{n}')
    for target in [SOURCE-4,SOURCE,SOURCE+1,SOURCE+4,TARGET+1]:
        for n in [0,1,2,3,4,7,8,15,32,128]:
            for name in ['native_runtime_memcpy','native_runtime_memmove']:
                one(name,[target,SOURCE,n],label=f'byte-copy-{target:x}-{n}')
    one('native_runtime_memmove',[SOURCE+4,SOURCE,0x80000000],label='signed reverse copy early stop')
    # Zero-count internal descriptor/zeroing loops have no guard. Do not run
    # their wrapping multi-billion-iteration paths as a terminating oracle.
    return {'per_function':counts,'cases':cases,'stateful_sequences':sequences,
        'unsafe_unbounded_cases_not_executed':unsafe_cases,
        'zero_count_unbounded_internal_loops_not_executed':True}
