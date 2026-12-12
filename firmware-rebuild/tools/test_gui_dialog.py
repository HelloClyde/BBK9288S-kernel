"""Three-way dialog ABI, traversal, indirect construction and modal oracle.

Construction/free, ShowWindow/SetFocus and OS message delivery are fixtures.
Queue operations, tab search, EnableWindow, EndDialog, character translation
and message dispatch execute. Stack addresses are normalized by their role.
"""
import collections,hashlib,json,random,struct
BASE=0x2770000;DIALOG=BASE;OWNER=BASE+0x100;CHILDREN=[BASE+0x200+i*0x100 for i in range(3)]
OTHER=BASE+0x500;TEMPLATE=BASE+0x600;RECORDS=BASE+0x700;RESULT=BASE+0x7e0
QUEUE=BASE+0x900;RING=BASE+0xa00;NODES=BASE+0xb00;MARK=BASE+0xf00
CALLBACK=0x277fd00;IDLE=0x277fe00;PAINT=0x22932ec;IDLE_PTR=0x22932e8;COLORS=0x2292f68;DTQ=0x2293138
def word(v):return struct.pack('<I',v&0xffffffff)
def eligible(style):return style&0x0c010000==0x08010000

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928876);counts=collections.Counter();cases=[]
    def check(name,args,fix=(),label='',main_ok=True,child_failure=0,created_children=2,
            init_reply=1,messages=(0x143,0x10),end_code=7,paint=1,reply=1):
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(0x1000))
        def put(a,v):struct.pack_into('<I',raw,a-BASE,v&0xffffffff)
        for a,kind in [(DIALOG,0x11),(OWNER,0x11),(OTHER,0x12)]+[(c,0x12)for c in CHILDREN]:
            put(a,1|(kind<<16));put(a+116,CALLBACK);put(a+184,OWNER);put(a+188,OWNER)
            put(a+36,0x08010000);put(a+40,0);put(a+108,TEMPLATE);put(a+192,0);put(a+208,0);put(a+212,0);put(a+220,QUEUE)
        for i,c in enumerate(CHILDREN):
            put(c+188,DIALOG);put(c+208,CHILDREN[i+1]if i<2 else 0);put(c+212,CHILDREN[i-1]if i else 0)
        put(DIALOG+192,CHILDREN[0]);put(TEMPLATE+44,RESULT)
        template=struct.pack('<12I',0x18010000,2,3,4,40,60,BASE+0xe00,0x11111111,0x22222222,3,RECORDS,RESULT)
        raw[TEMPLATE-BASE:TEMPLATE-BASE+48]=template
        for i in range(3):
            row=struct.pack('<10I',BASE+0xe00,i*0x10000,i+1,i+2,i+10,i+11,i+100,BASE+0xe00,0x12340000+i,i*2)
            raw[RECORDS-BASE+i*40:RECORDS-BASE+(i+1)*40]=row
        raw[0xe00:0xe08]=b'fixture\0'
        q=struct.pack('<5I3i',0,0,0,0,RING,4,0,0)+b'\0'*128+word(0xffff)
        raw[QUEUE-BASE:QUEUE-BASE+len(q)]=q
        colors=b''.join(word(rng.getrandbits(32))for _ in range(37))
        initial=[(BASE,raw),(COLORS,colors),(PAINT,word(paint)),(IDLE_PTR,word(IDLE)),(DTQ,q),(0,b'\0'*256)]+list(fix)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for a,b in initial:r.write(a,b)
            def get(a):return struct.unpack('<I',r.read(a,4))[0]
            def key(n):return lookup[index][n]
            allocations=0;children=0;received=0;result_pointer=None
            is_modal=name=='native_gui_DialogBoxIndirectParam'
            def event(kind,argv):return {'kind':kind,'args':argv,'paint':get(PAINT)}
            def allocate(remote,regs):
                nonlocal allocations
                address=NODES+allocations*64;allocations+=1
                return address,event('notify-allocate',[regs[6]])
            def create_main(remote,regs):
                nonlocal result_pointer
                fields=list(struct.unpack('<13I',remote.read(regs[6],52)))
                record=list(fields)
                if fields[6]==key('native_gui_DefaultMainWinProc'):record[6]='DefaultMainWinProc'
                if is_modal:
                    result_pointer=get(TEMPLATE+44)
                    record.append({'initial_result':get(result_pointer)})
                if main_ok:
                    remote.write(DIALOG+36,word(fields[0]));remote.write(DIALOG+40,word(fields[1]));remote.write(DIALOG+116,word(fields[6]))
                    remote.write(DIALOG+108,word(fields[12]));remote.write(DIALOG+192,word(CHILDREN[0]if is_modal and created_children else 0))
                    if is_modal and created_children:remote.write(CHILDREN[created_children-1]+208,word(0))
                return DIALOG if main_ok else 0xffffffff,event('create-main',record)
            def create_child(remote,regs):
                nonlocal children
                argv=list(regs[6:10])+list(struct.unpack('<7I',remote.read(regs[18]+4,28)))
                children+=1
                if children==child_failure:return 0xffffffff,event('create-child',argv)
                child=CHILDREN[children-1];remote.write(child+208,word(0))
                if children==1:remote.write(DIALOG+192,word(child))
                else:remote.write(CHILDREN[children-2]+208,word(child))
                return child,event('create-child',argv)
            def destroy_child(remote,regs):
                child=regs[6];next_child=get(child+208)
                remote.write(child+208,word(0));remote.write(child,word(0xdddddddd))
                remote.write(DIALOG+192,word(next_child))
                return reply,event('destroy-child',[child])
            def destroy_main(remote,regs):return reply,event('destroy-main',[regs[6]])
            def cleanup(remote,regs):
                remote.write(regs[6],word(0xeeeeeeee))
                return 0x12345678,event('main-cleanup',[regs[6]])
            def show(remote,regs):
                remote.write(regs[6]+36,word(get(regs[6]+36)|0x08000000))
                return 0,event('show-window',list(regs[6:8]))
            def focus(remote,regs):return OTHER,event('focus',[regs[6]])
            def callback(remote,regs):
                target,msg,wp,lp=regs[6:10]
                if target==0 and msg==0x100:
                    style=get(wp+36);remote.write(wp+36,word(style&~0x04000000 if lp else style|0x04000000))
                return init_reply if msg==0x123 else reply,event('callback',list(regs[6:10]))
            def get_message(remote,regs):
                nonlocal received
                assert regs[7]==DIALOG
                if received<len(messages):
                    msg=messages[received];received+=1
                    packet=[DIALOG,msg,30,3,0,0,0];remote.write(regs[6],struct.pack('<7I',*packet))
                    return 1,event('get-message',[DIALOG,msg])
                if result_pointer is not None:remote.write(result_pointer,word(end_code))
                return 0,event('get-message',[DIALOG,'quit'])
            def idle(remote,regs):
                remote.write(MARK,word(0xface1234))
                return 0,event('idle',[])
            hooks={CALLBACK:callback,lookup[index].get('native_gui_desktop_proc',0x2036518):callback,key('native_gui_block_alloc'):allocate}
            if name=='native_gui_DestroyAllControls':hooks[key('native_gui_DestroyControl')]=destroy_child
            if name in ['native_gui_CreateMainWindowIndirect','native_gui_DestroyMainWindowIndirect','native_gui_DialogBoxIndirectParam']:
                hooks.update({key('native_gui_CreateMainWindow'):create_main,key('native_gui_CreateWindowEx'):create_child,
                    key('native_gui_DestroyControl'):destroy_child,key('native_gui_DestroyMainWindow'):destroy_main,
                    key('native_gui_MainWindowCleanup'):cleanup,key('native_gui_ShowWindow'):show,key('native_gui_SetFocus'):focus})
            if is_modal:hooks.update({key('native_gui_GetMessage'):get_message,IDLE:idle})
            value,events=g.run(key(name),args,handlers=hooks)
            memory=bytearray(r.read(BASE,0x1000))
            # The template deliberately retains a dangling stack-result pointer
            # after return. Compare its role/value, not identical stack frames.
            if result_pointer is not None:struct.pack_into('<I',memory,TEMPLATE-BASE+44,0x5a5a5a5a)
            if get(DIALOG+116)==key('native_gui_DefaultMainWinProc'):struct.pack_into('<I',memory,116,0xca11bac0)
            results.append({'return':value,'events':events,'memory':memory.hex(),
                'globals':[r.read(a,n).hex()for a,n in [(COLORS,148),(PAINT,4),(IDLE_PTR,4),(DTQ,164),(0,256)]],
                'result_slot_value':get(result_pointer)if result_pointer is not None else None})
        if any(v!=results[0]for v in results[1:]):
            (out/'dialog-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'writes':[(hex(a),bytes(b).hex())for a,b in initial],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see dialog-first-difference.json')
        counts[name]+=1;cases.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%100==0:print(f'Dialog differential cases passed: {len(cases)}',flush=True)
    for window in [0,DIALOG,OTHER]:
        for tag in [0,1,2,0x8001]:
            for kind in [0x11,0x12]:
                fix=[(window,struct.pack('<HH',tag,kind)),(window+108,word(0x87654321))]
                check('native_gui_IsMainWindow',[window],fix,label=f'main-type-{window:x}-{tag}-{kind}')
                check('native_gui_GetWindowAdditionalData',[window],fix,label=f'additional-{window:x}-{tag}-{kind}')
    for color in list(range(38))+[0x80000000,0xffffffff]:
        check('native_gui_GetWindowElementColor',[color],label=f'color-{color:x}')
    for window in [DIALOG,OTHER]:
        for style in [0,0x04000000,0x08000000,0xffffffff]:
            for enable in [0,1,2,0xffffffff]:
                check('native_gui_EnableWindow',[window,enable],[(window+36,word(style))],label=f'enable-{window:x}-{style:x}-{enable:x}')
    styles=[0,0x10000,0x08000000,0x08010000,0x04010000,0x0c010000,0xffffffff,0xfbfefeed]
    for a in styles:
        for b in styles:
            for current in [0,CHILDREN[0],CHILDREN[1]]:
                for previous in [0,1]:
                    fix=[(CHILDREN[0]+36,word(a)),(CHILDREN[1]+36,word(b)),(CHILDREN[1]+208,word(0))]
                    check('native_gui_GetNextDlgTabItem',[DIALOG,current,previous],fix,label=f'tab-{a:x}-{b:x}-{current:x}-{previous}')
    for current in [0,CHILDREN[0],OTHER]:
        for previous in [0,1,2]:
            check('native_gui_GetNextDlgTabItem',[DIALOG,current,previous],[(DIALOG+192,word(0))],label=f'tab-empty-{current:x}-{previous}')
    for count in range(4):
        for reply in [0,1,0xffffffff]:
            fix=[(DIALOG+192,word(CHILDREN[0]if count else 0))]
            if count:fix.append((CHILDREN[count-1]+208,word(0)))
            check('native_gui_DestroyAllControls',[DIALOG],fix,label=f'destroy-all-{count}-{reply:x}',reply=reply)
    for additional in [0,TEMPLATE]:
        for result in [0,2,0x80000000,0xffffffff]:
            check('native_gui_EndDialog',[DIALOG,result],[(DIALOG+108,word(additional))],label=f'end-{additional:x}-{result:x}')
    check('native_gui_EndDialog',[DIALOG,7],[(DIALOG+220,word(0))],label='end missing queue still succeeds')
    for count in [-1,0,1,3]:
        for owner in [0,OWNER]:
            for proc in [0,CALLBACK]:
                for failure in ['none','main','child']:
                    fix=[(TEMPLATE+36,word(count))]
                    check('native_gui_CreateMainWindowIndirect',[TEMPLATE,owner,proc],fix,
                        label=f'indirect-{count}-{owner:x}-{proc:x}-{failure}',main_ok=failure!='main',child_failure=2 if failure=='child'else 0)
    check('native_gui_CreateMainWindowIndirect',[TEMPLATE,OWNER,CALLBACK],[(TEMPLATE+40,word(0))],label='indirect no controls pointer')
    for reply in [0,1]:
        check('native_gui_DestroyMainWindowIndirect',[DIALOG],label=f'destroy indirect ignores veto-{reply}',reply=reply)
    for owner in [0,OWNER,OTHER]:
        for init in [0,1]:
            for children in [0,2]:
                for messages in [(),(0x143,0x10),(0x144,)]:
                    for end in [0,7,0xffffffff]:
                        check('native_gui_DialogBoxIndirectParam',[TEMPLATE,owner,CALLBACK,0x87654321],
                            label=f'modal-{owner:x}-{init}-{children}-{messages}-{end:x}',init_reply=init,
                            created_children=children,messages=messages,end_code=end)
    for owner in [0,OWNER]:
        check('native_gui_DialogBoxIndirectParam',[TEMPLATE,owner,CALLBACK,0],label=f'modal main allocation fails-{owner:x}',main_ok=False)
        check('native_gui_DialogBoxIndirectParam',[TEMPLATE,owner,CALLBACK,0],[(TEMPLATE+40,word(0))],label=f'modal no controls pointer-{owner:x}')
    return {'per_function':counts,'cases':cases}
