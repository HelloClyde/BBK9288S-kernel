"""Native/C/moved-C control ABI, creation, visibility and teardown oracle.

Class/desktop/window callbacks, allocation, DC/region cleanup, invalidation
and input transition are fixtures. Strings, client helper and queue cleanup
execute. Full GUI regression separately exercises the native backends.
"""
import collections,hashlib,json,random,struct
BASE=0x2790000;CONTROL=BASE;MAIN=BASE+0x200;PARENT=BASE+0x300;OTHER=BASE+0x400
CLASS=BASE+0x500;CLASSNAME=BASE+0x580;CAPTION=BASE+0x600;NEW=BASE+0x800;STRING=BASE+0xa00
QUEUE=BASE+0xb00;RING=BASE+0xc00;NODE=BASE+0xd00;AREA=BASE+0xe00;AUX=BASE+0xe40;DC=BASE+0xe80
CALLBACK=0x279fe00;DTQ=0x2293138
CALLOC=0x20972da;MALLOC=0x20972b4;FREE=0x2097514;CAPALLOC=0x2036fc8;CAPFREE=0x2037094
PRIVATE=0x2025c6e;DELETE=0x2025ccc;REGION=0x20337aa;INVALIDATE=0x203143a;INPUT=0x202d5c8
def word(v):return struct.pack('<I',v&0xffffffff)

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928860);counts=collections.Counter();cases=[]
    def check(name,args,fix=(),label='',missing_class=False,calloc_ok=True,fail_malloc=0,
            fail_message=0,caption_length=7):
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(0x1000))
        def put(a,v):struct.pack_into('<I',raw,a-BASE,v&0xffffffff)
        for a,kind in [(CONTROL,0x12),(MAIN,0x11),(PARENT,0x12),(OTHER,0x11)]:
            put(a,1|(kind<<16));put(a+116,CALLBACK);put(a+184,MAIN);put(a+188,MAIN)
            put(a+36,0);put(a+40,0);put(a+60,0);put(a+96,AREA);put(a+100,AUX)
            put(a+120,STRING);put(a+192,0);put(a+196,0);put(a+200,0);put(a+204,0);put(a+208,0);put(a+220,QUEUE)
        raw[CLASS-BASE:CLASS-BASE+28]=struct.pack('<7I',CLASSNAME,0,0,0,0,0x12345678,CALLBACK)
        raw[CLASSNAME-BASE:CLASSNAME-BASE+8]=b'fixture\0'
        text=bytes(0x41+i%26 for i in range(caption_length))+b'\0'
        raw[CAPTION-BASE:CAPTION-BASE+len(text)]=text
        q=struct.pack('<5I3i',0x10000000,NODE,NODE,0,RING,3,0,1)+b'\0'*128+word(0xffff)
        raw[QUEUE-BASE:QUEUE-BASE+len(q)]=q
        put(NODE,CONTROL);put(NODE+28,0);put(RING,CONTROL)
        initial=[(BASE,raw),(DTQ,q),(0,b'\0'*0x100)]+list(fix)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for at,data in initial:r.write(at,data)
            malloc_count=0
            def calloc(remote,regs):
                assert regs[6:8]==[220,1],(label,regs[6:8])
                if calloc_ok:remote.write(NEW,b'\0'*220)
                return NEW if calloc_ok else 0,{'kind':'calloc','args':[220,1]}
            def malloc(remote,regs):
                nonlocal malloc_count
                malloc_count+=1;n=regs[6];assert n in [8,32],(label,n)
                result=0 if malloc_count==fail_malloc else(AREA if n==32 else AUX)
                if result:remote.write(result,b'\x55'*n)
                return result,{'kind':'malloc','args':[n],'result':result}
            def resource(kind,result=0,write=False):
                def invoke(remote,regs):
                    address=regs[6]
                    if write and BASE<=address<BASE+0x1000:remote.write(address,word(0xdddddddd))
                    return result,{'kind':kind,'args':[address]}
                return invoke
            def capalloc(remote,regs):return STRING,{'kind':'caption-allocate','args':[regs[6]]}
            def invalidate(remote,regs):
                window,rect,erase=regs[6:9]
                return 0xa5a5a5a5,{'kind':'invalidate','args':[window,rect,erase],
                    'rectangle':remote.read(rect,16).hex()if rect else None}
            def input_transition(remote,regs):
                fifth=struct.unpack('<I',remote.read(regs[18]+4,4))[0]
                return 0x12345678,{'kind':'input-transition','args':list(regs[6:10])+[fifth]}
            def callback(remote,regs):
                target,message,wp,lp=regs[6:10];record=[target,message,wp,lp]
                if not target and message==0x16b:
                    return 0 if missing_class else CLASS,{'kind':'class-lookup','args':record}
                if message==0x25:
                    record=[target,message,remote.read(wp,16).hex(),lp]
                    remote.write(lp,remote.read(wp,16))
                if message==0x26:
                    record=[target,message,remote.read(wp,16).hex(),remote.read(lp,16).hex()]
                    remote.write(lp,struct.pack('<4I',1,2,30,40))
                # Admissible callback mutations check load/order contracts;
                # they do not claim to implement the native desktop backend.
                if not target and message==0x169:remote.write(wp+192,word(lp))
                if not target and message==0x16a and fail_message!=0x16a:remote.write(wp+192,word(0))
                reply=1 if message==fail_message else 0
                if message==0x26:reply=1
                return reply,{'kind':'callback','args':record}
            handlers={lookup[index].get('native_runtime_calloc',CALLOC):calloc,
                lookup[index].get('native_runtime_malloc',MALLOC):malloc,
                lookup[index].get('native_runtime_free',FREE):resource('free',0x98765432,True),lookup[index].get('native_gui_caption_alloc',CAPALLOC):capalloc,
                lookup[index].get('native_gui_caption_free',CAPFREE):resource('caption-free'),lookup[index].get('native_gui_CreatePrivateClientDC',PRIVATE):resource('private-dc',DC),lookup[index].get('native_gui_DeletePrivateDC',DELETE):resource('delete-dc',write=True),
                lookup[index].get('native_gui_EmptyClipRgn',REGION):resource('cleanup-region',write=True),lookup[index].get('native_gui_InvalidateRect',INVALIDATE):invalidate,lookup[index].get('native_gui_input_transition',INPUT):input_transition,
                CALLBACK:callback,lookup[index].get('native_gui_desktop_proc',0x2036518):callback}
            value,events=g.run(lookup[index][name],args,handlers=handlers)
            results.append({'return':value,'events':events,
                'memory':[r.read(a,n).hex()for a,n in [(BASE,0x1000),(DTQ,164),(0,0x100)]]})
        if any(v!=results[0]for v in results[1:]):
            (out/'control-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'writes':[(hex(a),bytes(b).hex())for a,b in initial],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see control-first-difference.json')
        counts[name]+=1;cases.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%100==0:print(f'Control differential cases passed: {len(cases)}',flush=True)
    for window in [0,CONTROL,MAIN]:
        for tag in [0,1,2,0x8001,0xffff]:
            for kind in [0,0x11,0x12]:
                at=window if window else 0
                fix=[(at,struct.pack('<HH',tag,kind)),(at+188,word(OTHER))]
                check('native_gui_IsControl',[window],fix,label=f'control-tag-{window:x}-{tag}-{kind}')
                check('native_gui_GetParent',[window],fix,label=f'parent-tag-{window:x}-{tag}-{kind}')
    for main_style in [0,0x08000000,0xffffffff]:
        for parent_style in [0,0x08000000,0xffffffff]:
            for child_style in [0,0x08000000,0xffffffff]:
                fix=[(MAIN+36,word(main_style)),(PARENT+36,word(parent_style)),(CONTROL+36,word(child_style)),(CONTROL+188,word(PARENT))]
                for window in [MAIN,PARENT,CONTROL]:
                    check('native_gui_IsWindowVisible',[window],fix,label=f'visible-chain-{main_style:x}-{parent_style:x}-{child_style:x}-{window:x}')
    for low_mask in [0,0x08000000]:
        check('native_gui_IsWindowVisible',[0],[(0x23,word(low_mask))],label=f'visible-zero-native-low-read-{low_mask:x}')
    check('native_gui_IsWindowVisible',[CONTROL],[(CONTROL,word(0))],label='visible invalid tag')
    for window in [0,CONTROL,MAIN]:
        for erase in [0,1,2,0x80000000,0xffffffff]:
            check('native_gui_UpdateWindow',[window,erase],label=f'update-{window:x}-{erase:x}')
    def create(style=0,exstyle=0,parent=MAIN,caption=CAPTION,x=3,y=4,width=32,height=40):
        return [CLASSNAME,caption,style,exstyle,0x12345678,x&0xffffffff,y&0xffffffff,width&0xffffffff,height&0xffffffff,parent,0xabcdef01]
    for style in [0,0x08000000,0x80000,0x40000,0xc0000,0xffffffff]:
        for exstyle in [0,0x40000000]:
            for class_flags in [0,32]:
                for failure in ['none','calloc','create','created']:
                    fix=[(CLASS+16,word(class_flags)),(MAIN+36,word(0x08000000))]
                    check('native_gui_CreateWindowEx',create(style,exstyle),fix,label=f'create-control-{style:x}-{exstyle:x}-{class_flags}-{failure}',
                        calloc_ok=failure!='calloc',fail_message={'create':0x61,'created':0x60}.get(failure,0))
    for class_flags in [0,32]:
        for failure in [1,2]:
            check('native_gui_CreateWindowEx',create(exstyle=0x40000000),[(CLASS+16,word(class_flags))],
                label=f'create-control-malloc-{class_flags}-{failure}',fail_malloc=failure)
    check('native_gui_CreateWindowEx',create(),label='create-control missing class',missing_class=True)
    check('native_gui_CreateWindowEx',create(),[(MAIN,word(0))],label='create-control invalid parent')
    for parent in [MAIN,PARENT]:
        for extent in [(3,4,0,0),(3,4,-1,-1),(-1,-2,4,5),(0x7fffffff,0x7fffffff,2,2),(-2147483648,-2147483648,-1,-1)]:
            for length in [0,1,63,127]:
                check('native_gui_CreateWindowEx',create(parent=parent,x=extent[0],y=extent[1],width=extent[2],height=extent[3]),
                    label=f'create-control-geometry-{parent:x}-{extent}-{length}',caption_length=length)
    check('native_gui_CreateWindowEx',create(caption=0),label='create-control null caption')
    for own in [0,0x40000000]:
        for dc in [0,DC]:
            for visible in [0,0x08000000]:
                for selected in range(8):
                    for veto in [0,0x64,0x16a]:
                        fix=[(CONTROL+40,word(own)),(CONTROL+60,word(dc)),(MAIN+36,word(visible)),
                            (MAIN+196,b''.join(word(CONTROL if selected&(1<<i)else OTHER)for i in range(3)))]
                        check('native_gui_DestroyControl',[CONTROL],fix,label=f'destroy-control-{own:x}-{dc:x}-{visible:x}-{selected}-{veto:x}',fail_message=veto)
    for tag,kind in [(0,0x12),(1,0x11),(2,0x12)]:
        check('native_gui_DestroyControl',[CONTROL],[(CONTROL,struct.pack('<HH',tag,kind))],label=f'destroy-control-invalid-{tag}-{kind}')
    return {'per_function':counts,'cases':cases}
