"""Native/C/moved-C default dialogs, groups, focus, activation and ShowWindow.

Window/desktop callback bodies, invalidation and control allocation/free are
explicit fixtures. Recovered object, style, traversal, notification and focus
logic executes. The separate full GUI test uses the real backends.
"""
import collections,hashlib,json,random,struct
BASE=0x2760000;MAIN=BASE;OTHER=BASE+0x100;CHILDREN=[BASE+0x200+i*0x100 for i in range(5)]
TEMPLATE=BASE+0x800;RECORDS=BASE+0x900;PARAM=BASE+0xb00;QUEUE=BASE+0xc00
RING=BASE+0xd00;NODES=BASE+0x1000;RESULT=BASE+0x1f00
CALLBACK=0x276fe00;ACTIVE=0x22931dc;DTQ=0x2293138
def word(v):return struct.pack('<I',v&0xffffffff)

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928887);counts=collections.Counter();cases=[]
    def check(short,args=(),fix=(),label='',active=MAIN,flags=None,mutate_focus=False,fail_child=0):
        name='native_gui_'+short
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(0x2000))
        def put(a,v):struct.pack_into('<I',raw,a-BASE,v&0xffffffff)
        for a,kind in [(MAIN,0x11),(OTHER,0x11)]+[(c,0x12)for c in CHILDREN]:
            put(a,1|(kind<<16));put(a+36,0x08010000);put(a+40,0);put(a+104,0)
            put(a+108,TEMPLATE);put(a+116,CALLBACK);put(a+184,MAIN);put(a+188,MAIN)
            put(a+192,0);put(a+196,0);put(a+208,0);put(a+212,0);put(a+220,QUEUE)
        put(MAIN+192,CHILDREN[0]);put(MAIN+196,CHILDREN[0])
        for i,c in enumerate(CHILDREN):
            put(c+124,10+i);put(c+208,CHILDREN[i+1]if i<4 else 0);put(c+212,CHILDREN[i-1]if i else 0)
            put(c+36,0x08010000|(0x20000 if i in [0,3]else 0))
            put(c+104,(flags or [0]*5)[i])
        raw[TEMPLATE-BASE:TEMPLATE-BASE+48]=struct.pack('<12I',0,0,1,2,30,40,BASE+0x1e00,0,0,3,RECORDS,RESULT)
        put(PARAM+48,TEMPLATE)
        for i in range(5):
            raw[RECORDS-BASE+i*40:RECORDS-BASE+(i+1)*40]=struct.pack('<10I',BASE+0x1e00,i+1,i+2,i+3,i+10,i+11,100+i,BASE+0x1e00,0x12340000+i,2*i)
        raw[0x1e00:0x1e08]=b'fixture\0'
        q=struct.pack('<5I3i',0,0,0,0,RING,4,0,0)+b'\0'*128+word(0xffff)
        raw[QUEUE-BASE:QUEUE-BASE+len(q)]=q
        initial=[(BASE,raw),(DTQ,q),(ACTIVE,word(active)),(0,b'\0'*0x400)]+list(fix)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for a,b in initial:r.write(a,b)
            def get(a):return struct.unpack('<I',r.read(a,4))[0]
            def key(n):return lookup[index]['native_gui_'+n]
            allocated=0;created=0
            def callback(remote,regs):
                target,message,wp,lp=regs[6:10]
                reply=0x12345678
                if target==0:
                    if message==0xf4:reply=get(ACTIVE)
                    if message==0xf3:reply=get(ACTIVE);remote.write(ACTIVE,word(wp))
                    if message in [0xf2,0xf5,0xf6]:remote.write(wp+36,word(get(wp+36)&~0x08000000 if message==0xf6 else get(wp+36)|0x08000000))
                    if message==0x122:reply=0
                elif message==0x122:reply=get(target+104)
                if mutate_focus and message==0x31:remote.write(MAIN+196,word(CHILDREN[4]))
                return reply,{'kind':'callback','args':list(regs[6:10]),'reply':reply}
            def default(remote,regs):return 0x3456789a,{'kind':'default-main','args':list(regs[6:10])}
            def invalidate(remote,regs):
                window,rect,erase=regs[6:9]
                return 0xa5a5a5a5,{'kind':'invalidate','args':[window,rect,erase],
                    'rectangle':remote.read(rect,16).hex()if rect else None}
            def allocate(remote,regs):
                nonlocal allocated
                a=NODES+allocated*64;allocated+=1
                return a,{'kind':'notify-allocate','args':[regs[6]]}
            def create(remote,regs):
                nonlocal created
                argv=list(regs[6:10])+list(struct.unpack('<7I',remote.read(regs[18]+4,28)))
                created+=1
                if created==fail_child:return 0xffffffff,{'kind':'create-control','args':argv,'result':0xffffffff}
                c=CHILDREN[created-1];remote.write(c+208,word(0))
                if created==1:remote.write(MAIN+192,word(c))
                else:remote.write(CHILDREN[created-2]+208,word(c))
                return c,{'kind':'create-control','args':argv,'result':c}
            def destroy(remote,regs):
                c=regs[6];next_child=get(c+208);remote.write(MAIN+192,word(next_child));remote.write(c,word(0xdddddddd));remote.write(c+208,word(0))
                return 1,{'kind':'destroy-control','args':[c]}
            hooks={CALLBACK:callback,lookup[index].get('native_gui_desktop_proc',0x2036518):callback,lookup[index].get('native_gui_InvalidateRect',0x203143a):invalidate,
                key('block_alloc'):allocate,key('DefaultMainWinProc'):default,
                key('CreateWindowEx'):create,key('DestroyControl'):destroy}
            value,events=g.run(key(short),args,handlers=hooks)
            results.append({'return':value,'events':events,'memory':r.read(BASE,0x2000).hex(),
                'active':get(ACTIVE),'low_memory':r.read(0,0x400).hex(),'desktop_queue':r.read(DTQ,164).hex()})
        if any(v!=results[0]for v in results[1:]):
            (out/'focus-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'writes':[(hex(a),bytes(b).hex())for a,b in initial],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see focus-first-difference.json')
        counts[name]+=1;cases.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%100==0:print(f'Focus/default-dialog differential cases passed: {len(cases)}',flush=True)
    for window in [0,MAIN,CHILDREN[0]]:
        for tag in [0,1,2,0x8001]:
            for mask in [0,1,0x10000,0x08000000,0xffffffff]:
                fix=[(window,struct.pack('<HH',tag,0x11 if window==MAIN else 0x12))]
                for short in ['ExcludeWindowStyle','IncludeWindowStyle']:check(short,[window,mask],fix,label=f'style-{window:x}-{tag}-{mask:x}')
    for window in [MAIN,CHILDREN[0],CHILDREN[1]]:
        for active in [0,MAIN,OTHER]:
            for old in [0,CHILDREN[0],CHILDREN[1]]:
                for mutate in [False,True]:
                    check('SetFocus',[window],[(MAIN+196,word(old))],active=active,mutate_focus=mutate,label=f'set-focus-{window:x}-{active:x}-{old:x}-{mutate}')
    for window in [0,MAIN,CHILDREN[0]]:
        check('SetActiveWindow',[window],label=f'activate-{window:x}')
    for active in [0,MAIN,OTHER]:
        for focus in [0,CHILDREN[0],CHILDREN[4]]:
            check('GetFocus',[],[(MAIN+196,word(focus)),(OTHER+196,word(focus))],active=active,label=f'focus-{active:x}-{focus:x}')
    for window in [MAIN,CHILDREN[0],0xffffffff]:
        for focus in [0,CHILDREN[0],CHILDREN[4]]:
            check('GetFocusChild',[window],[(MAIN+196,word(focus))],label=f'focus-child-{window:x}-{focus:x}')
    for window in [MAIN,CHILDREN[0]]:
        for ex in [0,0x40000000]:
            for style in [0,0x08000000]:
                for command in [0,1,0x10,0x100,0xffffffff,0x80000000,0x11]:
                    check('ShowWindow',[window,command],[(window+40,word(ex)),(window+36,word(style))],label=f'show-{window:x}-{ex:x}-{style:x}-{command:x}')
    for window in [0,MAIN]+CHILDREN:
        check('GetDlgCtrlID',[window],label=f'ctrl-id-{window:x}')
    for first in [-1,0,1,4]:
        flags=[0]*5
        if first>=0:flags[first]=0x100
        check('GetDlgDefPushButton',[MAIN],flags=flags,label=f'default-button-{first}')
    check('GetDlgDefPushButton',[MAIN],[(MAIN+192,word(0))],label='default button empty')
    for groups in range(32):
        for current in [0,CHILDREN[0],CHILDREN[2],CHILDREN[4]]:
            for previous in [0,1]:
                fix=[(c+36,word((0x08000000 if (groups+i)%3 else 0x0c000000)|(0x20000 if groups>>i&1 else 0)))for i,c in enumerate(CHILDREN)]
                check('GetNextDlgGroupItem',[MAIN,current,previous],fix,label=f'group-{groups}-{current:x}-{previous}')
    for previous in [0,1,2]:
        check('GetNextDlgGroupItem',[MAIN,0,previous],[(MAIN+192,word(0))],label=f'group empty-{previous}')
    for n in [-1,0,1,3]:
        for failure in [0,1,2]:
            check('DefaultDialogProc',[MAIN,0x60,0,PARAM],[(MAIN+192,word(0)),(TEMPLATE+36,word(n))],
                fail_child=failure,label=f'dialog create-{n}-{failure}')
    for message in [0,0x11,0x66,0x123,0x124,0x126,0xffffffff,0x80000000]:
        for default_button in [-1,0,2]:
            flags=[0]*5
            if default_button>=0:flags[default_button]=0x100
            check('DefaultDialogProc',[MAIN,message,0,0],flags=flags,label=f'dialog-message-{message:x}-{default_button}')
    for ident in [0,2,10,11,14,0xffffffff]:
        for capability in [0,0x100,0x200,0x300]:
            flags=[0x100,capability,0,0,0]
            check('DefaultDialogProc',[MAIN,0x127,ident,0],flags=flags,label=f'dialog-default-{ident:x}-{capability:x}')
    for style in [0,0x08000000,0x0c000000]:
        check('DefaultDialogProc',[MAIN,0x120,2,0],[(CHILDREN[1]+124,word(2)),(CHILDREN[1]+36,word(style))],label=f'dialog cancel-{style:x}')
    for scan in [0,1,0x1c,0x67,0x68,0x69,0x6a,0x6b,0x6c,0xffff,0x1006a]:
        for focus in [0,CHILDREN[0],CHILDREN[1]]:
            for capability in [0,1,0x100,0x200,0x400,0x1000,0x1400]:
                flags=[capability]*5;flags[2]|=0x100
                check('DefaultDialogProc',[MAIN,0x10,scan,0x80000000],[(MAIN+196,word(focus))],flags=flags,
                    label=f'dialog-key-{scan:x}-{focus:x}-{capability:x}')
    return {'per_function':counts,'cases':cases}
