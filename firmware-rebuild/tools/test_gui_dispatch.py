"""Differential GUI callback and message producer fixtures.

Real dispatch/producer code executes. Only callback bodies and block allocation
are trapped, with their arguments and side effects compared. Queue resolution,
native signed modulo, ring writes, flags and list links execute unchanged.
"""
import collections,hashlib,json,random,struct
BASE=0x27d0000;WINDOW=BASE;CONTROL=BASE+0x100;MESSAGE=BASE+0x200
QUEUE=BASE+0x400;RING=BASE+0x500;NODES=BASE+0x700;CALLBACK=0x27cf000
DESKTOP_QUEUE=0x2293138;ALLOC=0x203350c;DESKTOP_PROC=0x2036518

def u32(value):return struct.pack('<I',value&0xffffffff)

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928840);counts=collections.Counter();cases=[]
    def check(name,args=(),fix=(),reply=0,allocate=NODES+64,label='',callbacks=False):
        if only and name not in only:return
        initial=bytearray(rng.getrandbits(8)for _ in range(0x800))
        # No uncontrolled owner/queue pointers: main and child are real typed
        # prefixes, all physical low-vector access is explicit test memory.
        for addr,kind in [(WINDOW,0x11),(CONTROL,0x12)]:
            off=addr-BASE;struct.pack_into('<I',initial,off,1|(kind<<16))
            struct.pack_into('<I',initial,off+0x74,CALLBACK)
            struct.pack_into('<I',initial,off+0xb8,WINDOW)
            struct.pack_into('<I',initial,off+0xdc,QUEUE)
        writes=[(BASE,initial),(DESKTOP_QUEUE,bytes(rng.getrandbits(8)for _ in range(32))),(0xdc,u32(0))]+list(fix)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for at,raw in writes:r.write(at,raw)
            handlers={}
            if callbacks:
                def call_hook(remote,regs):
                    args4=list(regs[6:10]);remote.write(BASE+0x3e0,u32(args4[0]^args4[2]^args4[3]))
                    return reply,{'kind':'callback','args':args4}
                handlers.update({CALLBACK:call_hook,lookup[index].get('native_gui_desktop_proc',DESKTOP_PROC):call_hook})
            if name=='native_gui_SendNotifyMessage':
                allocator=lookup[index].get('native_gui_block_alloc',ALLOC)
                handlers[allocator]=lambda remote,regs:(allocate,{'kind':'allocate','args':[regs[6]]})
            value,events=g.run(lookup[index][name],args,handlers=handlers)
            results.append({'return':value,'events':events,'memory':r.read(BASE,0x800).hex(),
                'desktop_queue':r.read(DESKTOP_QUEUE,32).hex(),'low_vector':r.read(0xdc,4).hex()})
        if any(r!=results[0]for r in results[1:]):
            (out/'dispatch-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'reply':reply,'allocate':allocate,'writes':[(hex(a),bytes(b).hex())for a,b in writes],
                'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see dispatch-first-difference.json')
        counts[name]+=1;cases.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%200==0:print(f'Dispatch differential cases passed: {len(cases)}',flush=True)
    for window in [0,~0&0xffffffff,WINDOW,CONTROL]:
        for message in [0,0xb1,0x133,0x80000000,0xffffffff]:
            for reply in [0,1,0x80000000,0xffffffff]:
                args=[window,message,0xabcdef01,0x10203040]
                check('native_gui_SendMessage',args,reply=reply,callbacks=True,label=f'{window:x}-{message:x}-{reply:x}')
                fix=[(MESSAGE,struct.pack('<4I',*args))]
                check('native_gui_DispatchMessage',[MESSAGE],fix,reply=reply,callbacks=True,label=f'{window:x}-{message:x}-{reply:x}')
    # Dispatch explicitly tolerates a null callback, unlike SendMessage.
    for window in [WINDOW,CONTROL]:
        check('native_gui_DispatchMessage',[MESSAGE],[(MESSAGE,struct.pack('<4I',window,0x133,1,2)),(window+0x74,u32(0))],callbacks=True,label='null callback')
    for window in [0,0xffffffff,WINDOW,CONTROL]:
        for tag in [0,1,2,0x8001,0xffff]:
            for kind in [0,0x11,0x12]:
                fix=[(WINDOW,struct.pack('<HH',tag,kind)),(CONTROL,struct.pack('<HH',tag,kind))]
                check('native_gui_internal_MainWindow',[window],fix,label=f'{window:x}-tag-{tag}-kind-{kind}')
                check('native_gui_internal_MessageQueue',[window],fix,label=f'{window:x}-tag-{tag}-kind-{kind}')
    for capacity in [1,2,3,8]:
        for read in range(capacity):
            for write in range(capacity):
                for window in [0,WINDOW,CONTROL]:
                    for message in [0,0xb1,0x133,0xffffffff]:
                        q=struct.pack('<5I3i',rng.getrandbits(32),0,0,0,RING,capacity,read,write)
                        at=DESKTOP_QUEUE if window==0 else QUEUE
                        check('native_gui_PostMessage',[window,message,0x12345678,0xfedcba98],[(at,q)],
                            label=f'{window:x}-{capacity}-{read}-{write}-{message:x}')
    for window in [0,WINDOW,CONTROL]:
        for flags in [0,1,0x02000000,0x10000000,0x40000000,0x80000000,0xffffffff]:
            at=DESKTOP_QUEUE if window==0 else QUEUE
            check('native_gui_PostQuitMessage',[window],[(at,u32(flags))],label=f'{window:x}-{flags:x}')
            for head,tail in [(0,0),(NODES,NODES),(NODES,NODES+32)]:
                for allocate in [0,NODES+64]:
                    fix=[(at,struct.pack('<3I',flags,head,tail))]
                    check('native_gui_SendNotifyMessage',[window,0x133,0x12345678,0xfedcba98],fix,
                        allocate=allocate,label=f'{window:x}-{flags:x}-{head:x}-{allocate:x}')
    for window in [WINDOW,CONTROL]:
        fix=[(WINDOW+0xdc,u32(0))]
        for name,args in [('native_gui_PostMessage',[window,0x133,1,2]),
                ('native_gui_PostQuitMessage',[window]),('native_gui_SendNotifyMessage',[window,0x133,1,2])]:
            check(name,args,fix,label='missing queue')
    check('native_gui_SendNotifyMessage',[0xffffffff,0x133,1,2],label='invalid window')
    flags_to_test=[0,0xffffffff]+[1<<i for i in range(32)]
    for window in [0,WINDOW,CONTROL]:
        at=DESKTOP_QUEUE if window==0 else QUEUE
        for flags in flags_to_test:
            for head in [0,NODES]:
                for write in [0,1]:
                    q=struct.pack('<5I3i',flags,head,head,0,RING,3,0,write)
                    check('native_gui_HavePendingMessage',[window],[(at,q)],label=f'pending-{window:x}-{flags:x}-{head:x}-{write}')
        for capacity in [2,3,8]:
            states=sorted({(0,0),(0,1),(capacity-1,0),(capacity-1,capacity-1),(1,0)})
            for read,write in states:
                for flags in [0,0x40000000]:
                    for remove in [0,1,2,0xffffffff]:
                        q=struct.pack('<5I3i',flags,0,0,0,RING,capacity,read,write)
                        check('native_gui_PeekPostMessage',[MESSAGE,window,0,0,remove],[(at,q)],
                            label=f'peek-{window:x}-{capacity}-{read}-{write}-{flags:x}-{remove}')
        for message in [0,0xb1,0x133,0x80000000,0xffffffff]:
            for minimum,maximum in [(0,0),(0xb1,0x133),(0x200,0x100),(0x80000000,0xffffffff),(0xffffffff,0)]:
                for remove in [0,1,2,0xffffffff]:
                    q=struct.pack('<5I3i',0x40000000,0,0,0,RING,3,1,2)
                    fix=[(at,q),(RING+28+4,u32(message))]
                    check('native_gui_PeekPostMessage',[MESSAGE,window,minimum,maximum,remove],fix,
                        label=f'filter-{window:x}-{message:x}-{minimum:x}-{maximum:x}-{remove}')
        for output in [RING,at]:
            q=struct.pack('<5I3i',0x40000000,0,0,0,RING,3,0,1)
            check('native_gui_PeekPostMessage',[output,window,0,0,1],[(at,q)],label=f'output-alias-{window:x}-{output:x}')
    for window in [WINDOW,CONTROL]:
        fix=[(WINDOW+0xdc,u32(0))]
        check('native_gui_HavePendingMessage',[window],fix,label='missing queue')
        check('native_gui_PeekPostMessage',[MESSAGE,window,0,0,1],fix,label='missing queue')
    return {'per_function':counts,'cases':cases}
