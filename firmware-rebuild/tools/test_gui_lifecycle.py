"""Three-way window/queue lifecycle oracle with real native call chains.

Allocation/free, menu/DC resources and window callback bodies are fixtures.
System-menu creation records both HWND and the captured style argument.
String routines, queue invalidation and client-state helper execute.
"""
import collections,hashlib,json,random,struct
BASE=0x27a0000;WINDOW=BASE;HOST=BASE+0x200;CONTROL=BASE+0x300;HOST2=BASE+0x400
PARAM=BASE+0x600;CAPTION=BASE+0x680;NEW=BASE+0x800;STRING=BASE+0xa00
QUEUE=BASE+0xb00;RING=BASE+0xc00;NODES=BASE+0xd00;AUX=BASE+0xe00
CALLBACK=0x27afe00;DTQ=0x2293138;POOL=0x2293708;INIT_GLOBAL=0x2293718;CLEAN_GLOBAL=0x2380248
CALLOC=0x20972da;MALLOC=0x20972b4;FREE=0x2097514;CAPALLOC=0x2036fc8;CAPFREE=0x2037094
CREATE_SYSTEM_MENU=0x202ad78;DESTROY_MENU=0x202b238
REGION=0x20337aa;PRIVATE=0x2025c6e;DELETE=0x2025ccc

def word(v):return struct.pack('<I',v&0xffffffff)

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928854);counts=collections.Counter();cases=[]
    def check(name,args,fix=(),label='',calloc_ok=True,malloc_ok=True,fail_message=0,fail_host=0,
            fail_private=0,free_reply=0x12345678,caption_length=7,create_at=PARAM):
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(0x1000))
        def put(a,v):struct.pack_into('<I',raw,a-BASE,v&0xffffffff)
        for a,kind in [(WINDOW,0x11),(HOST,0x11),(CONTROL,0x12),(HOST2,0x11)]:
            put(a,1|(kind<<16));put(a+116,CALLBACK);put(a+184,WINDOW)
            put(a+212,0);put(a+216,0);put(a+220,QUEUE);put(a+100,AUX);put(a+60,0)
        put(WINDOW+120,STRING);put(WINDOW+48,0);put(WINDOW+56,0);put(WINDOW+96,AUX+64)
        data=bytes(0x41+i%26 for i in range(caption_length))+b'\0'
        raw[CAPTION-BASE:CAPTION-BASE+len(data)]=data
        create=struct.pack('<13I',0,0,CAPTION,0,0,0,CALLBACK,2,3,159,239,0xabcdef01,0x12345678)
        raw[create_at-BASE:create_at-BASE+52]=create
        q=struct.pack('<5I3i',0,0,0,0,RING,3,0,0)+b'\0'*128+word(0xffff)
        raw[QUEUE-BASE:QUEUE-BASE+len(q)]=q
        initial=[(BASE,raw),(DTQ,q),(POOL,struct.pack('<4I',64,4,4,NODES)),
            (INIT_GLOBAL,word(0x88888888)),(CLEAN_GLOBAL,b'\x55'*16),
            (0x23806d4,struct.pack('<2I',160,240)),(0xdc,word(0))]+list(fix)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for at,data in initial:r.write(at,data)
            entry_style=struct.unpack('<I',r.read(args[0],4))[0]if name=='native_gui_CreateMainWindow'else None
            def calloc(remote,regs):
                n,size=regs[6:8];assert (n,size)==(256,1),(n,size,label)
                if calloc_ok:
                    # A controlled parameter/output overlap distinguishes the
                    # factory's captured style from a later volatile re-read.
                    saved=remote.read(create_at,52)if NEW<=create_at<NEW+256 else None
                    remote.write(NEW,b'\0'*256)
                    if saved is not None:remote.write(create_at,saved)
                return NEW if calloc_ok else 0,{'kind':'calloc','args':[n,size]}
            def malloc(remote,regs):
                n=regs[6]
                if malloc_ok and n<=256:remote.write(AUX,b'\x55'*n)
                return AUX if malloc_ok else 0,{'kind':'malloc','args':[n]}
            def free(remote,regs):
                address=regs[6]
                if BASE<=address<BASE+0x1000:remote.write(address,word(0xdddddddd))
                return free_reply,{'kind':'free','args':[address]}
            def resource(kind,value=0,write=False,argument_count=1):
                def invoke(remote,regs):
                    address=regs[6]
                    if write and BASE<=address<BASE+0x1000:remote.write(address,word(0xeeeeeeee))
                    return value,{'kind':kind,'args':list(regs[6:6+argument_count])}
                return invoke
            def capalloc(remote,regs):return STRING,{'kind':'caption-allocate','args':[regs[6]]}
            def callback(remote,regs):
                target,message,wp,lp=regs[6:10];record=[target,message,wp,lp]
                if message==0x26:
                    # Native helper passes stack rectangles. Compare contents,
                    # not frame addresses that legitimately differ in C.
                    record=[target,message,remote.read(wp,16).hex(),remote.read(lp,16).hex()]
                    remote.write(lp,struct.pack('<4I',4,5,154,233))
                if message==0x25:remote.write(lp,remote.read(wp,16))
                if target==NEW and message==fail_message and fail_private:remote.write(NEW+60,word(fail_private))
                reply=1 if (message==fail_message or(message==0x66 and target==fail_host))else 0
                if message==0x26:reply=1
                return reply,{'kind':'callback','args':record}
            handlers={lookup[index].get('native_runtime_calloc',CALLOC):calloc,
                lookup[index].get('native_runtime_malloc',MALLOC):malloc,lookup[index].get('native_runtime_free',FREE):free,lookup[index].get('native_gui_caption_alloc',CAPALLOC):capalloc,
                lookup[index].get('native_gui_caption_free',CAPFREE):resource('caption-free'),lookup[index].get('native_gui_CreateSystemMenu',CREATE_SYSTEM_MENU):resource('create-system-menu',AUX+64,argument_count=2),
                lookup[index].get('native_gui_DestroyMenu',DESTROY_MENU):resource('destroy-menu',write=True),lookup[index].get('native_gui_EmptyClipRgn',REGION):resource('cleanup-region',write=True),
                lookup[index].get('native_gui_CreatePrivateClientDC',PRIVATE):resource('private-dc',AUX+32),lookup[index].get('native_gui_DeletePrivateDC',DELETE):resource('delete-dc',write=True),
                CALLBACK:callback,lookup[index].get('native_gui_desktop_proc',0x2036518):callback}
            value,events=g.run(lookup[index][name],args,handlers=handlers)
            results.append({'return':value,'events':events,
                'memory':[r.read(a,n).hex()for a,n in [(BASE,0x1000),(DTQ,164),(POOL,20),(CLEAN_GLOBAL,16),(0xdc,4)]]})
        if any(v!=results[0]for v in results[1:]):
            (out/'lifecycle-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'writes':[(hex(a),bytes(b).hex())for a,b in initial],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see lifecycle-first-difference.json')
        menu_calls=[e['args']for e in results[0]['events']if e['kind']=='create-system-menu']
        if name=='native_gui_CreateMainWindow':
            expected=[[NEW,entry_style]]if calloc_ok and entry_style&0x30000000==0x30000000 else[]
            assert menu_calls==expected,(label,'system-menu HWND/captured-style contract',menu_calls,expected)
        counts[name]+=1;cases.append({'function':name,'label':label,'system_menu_calls':menu_calls,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%100==0:print(f'Lifecycle differential cases passed: {len(cases)}',flush=True)
    for capacity in [-2147483648,-1,0,1,2,3,16,17,0x7fffffff]:
        for allocated in [False,True]:
            check('native_gui_internal_InitQueue',[QUEUE,capacity&0xffffffff],label=f'queue-init-{capacity}-{allocated}',malloc_ok=allocated)
    for count in range(4):
        for heap_bits in range(1<<count):
            fix=[(QUEUE+4,word(NODES+4 if count else 0))]
            for i in range(count):
                node=NODES+i*64
                fix.extend([(node,word(1 if heap_bits&(1<<i)else 2)),(node+32,word(node+68 if i+1<count else 0))])
            check('native_gui_internal_CleanupQueue',[QUEUE],fix,label=f'queue-clean-{count}-{heap_bits}')
    for window in [0,WINDOW,CONTROL]:
        for tag in [0,1,2,0x8001,0xffff]:
            for kind in [0,0x11,0x12]:
                check('native_gui_internal_CheckedMainWindow',[window],[(WINDOW,struct.pack('<HH',tag,kind)),(CONTROL,struct.pack('<HH',tag,kind))],label=f'checked-{window:x}-{tag}-{kind}')
    for capacity in [1,2,3,5]:
        for read in range(capacity):
            for write in range(capacity):
                for window in [0,WINDOW,CONTROL]:
                    at=DTQ if not window else QUEUE
                    fix=[(at,struct.pack('<5I3i',0xffffffff,NODES+4,NODES+132,0,RING,capacity,read,write))]
                    targets=[WINDOW,CONTROL,HOST,0,0xffffffff]
                    for i in range(capacity):fix.append((RING+i*28,word(targets[i])))
                    for i,target in enumerate([WINDOW,CONTROL,HOST]):
                        fix.extend([(NODES+4+i*64,word(target)),(NODES+32+i*64,word(NODES+68+i*64 if i<2 else 0))])
                    check('native_gui_ThrowAwayMessages',[window],fix,label=f'discard-{capacity}-{read}-{write}-{window:x}')
    check('native_gui_ThrowAwayMessages',[WINDOW],[(WINDOW+220,word(0))],label='discard missing queue')
    for style in [0,0x10000000,0x30000000,0x80000,0x40000,0xc0000,0xffffffff]:
        for exstyle in [0,2]:
            for fail in ['none','calloc','malloc','create','created']:
                fix=[(PARAM,struct.pack('<2I',style,exstyle))]
                check('native_gui_CreateMainWindow',[PARAM],fix,label=f'create-{style:x}-{exstyle}-{fail}',
                    calloc_ok=fail!='calloc',malloc_ok=fail!='malloc',fail_message={'create':0x61,'created':0x60}.get(fail,0))
    # All min/max box and state combinations, with both menu/caption gates.
    menu_bits=[0x00010000,0x00020000,0x01000000,0x02000000]
    for selected in range(16):
        flags=sum(bit for i,bit in enumerate(menu_bits)if selected&(1<<i))
        for caption_menu in [0,0x10000000,0x20000000,0x30000000]:
            for exstyle in [0,2]:
                style=caption_menu|flags
                check('native_gui_CreateMainWindow',[PARAM],[(PARAM,struct.pack('<2I',style,exstyle))],
                    label=f'system-menu-style-{style:08x}-exstyle-{exstyle}')
        style=0x30000000|flags;at=NEW+40
        # Writing window.exstyle at +40 overwrites this input style before
        # the menu call; native R7 still contains the earlier captured word.
        check('native_gui_CreateMainWindow',[at],[(at,struct.pack('<2I',style,0)),(at+12,word(CAPTION))],
            label=f'system-menu-captured-style-alias-{style:08x}',create_at=at)
    for host in [0,HOST,CONTROL]:
        for extent in [(-1,-1),(160,240),(0x7fffffff,0x7fffffff),(-2147483648,-2147483648)]:
            for length in [0,1,31,127]:
                fix=[(PARAM+20,word(host)),(PARAM+36,struct.pack('<2I',*[x&0xffffffff for x in extent]))]
                check('native_gui_CreateMainWindow',[PARAM],fix,label=f'create-host-{host:x}-{extent}-{length}',caption_length=length)
    for fail in [0x61,0x60]:
        check('native_gui_CreateMainWindow',[PARAM],label=f'create-private-cleanup-{fail:x}',fail_message=fail,fail_private=AUX+32)
    for count in range(4):
        for veto in [0,HOST,HOST2]:
            for dc in [0,AUX+32]:
                fix=[(WINDOW+212,word(HOST if count else 0)),(WINDOW+60,word(dc)),(HOST+216,word(HOST2 if count>=2 else 0)),
                    (HOST2+216,word(CONTROL if count>=3 else 0)),(CONTROL+216,word(0))]
                check('native_gui_DestroyMainWindow',[WINDOW],fix,label=f'destroy-{count}-{veto:x}-{dc:x}',fail_host=veto)
    for tag,kind in [(0,0x11),(1,0),(2,0x11),(1,0x12)]:
        check('native_gui_DestroyMainWindow',[WINDOW],[(WINDOW,struct.pack('<HH',tag,kind))],label=f'destroy-invalid-{tag}-{kind}')
    for menu in [0,AUX]:
        for system_menu in [0,AUX+64]:
            for reply in [0,1,0x12345678,0xffffffff]:
                fix=[(WINDOW+48,word(menu)),(WINDOW+56,word(system_menu))]
                check('native_gui_MainWindowCleanup',[WINDOW],fix,label=f'main-cleanup-{menu:x}-{system_menu:x}-{reply:x}',free_reply=reply)
    return {'per_function':counts,'cases':cases}
