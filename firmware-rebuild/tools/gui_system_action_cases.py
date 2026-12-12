"""Actual heap/DMA screen stack and full message consumers; caller owns VMs."""
from pathlib import Path
import collections,gzip,hashlib,json,struct
from gui_lifecycle_cases import initialize,snapshot,HEAP,HEAP_BYTES,INPUT,OUTPUT,U,W
from gui_lifecycle_natural import active_gui
from gui_event_cases import prepare_flag
NEW=('native_gui_SaveScreen','native_gui_RestoreScreen','native_gui_WaitPainted','native_gui_Sys_ClearRepeatMsg','native_gui_internal_RedirectCapturedMessage','native_gui_internal_PollMessage')
TIMER_REPAIRS=('native_gui_desk_SetTimer','native_gui_desk_KillTimer','native_gui_desk_AdvanceTimers')
CAP=0x22931e0;MSG=OUTPUT;CREATE=INPUT+0x400

def screen_cases(guests,lookup,out,spec,traces):
    out=Path(out);records=[];counts=collections.Counter()
    def compare(subject,label,action):
        values=[]
        for i,g in enumerate(guests):
            n=lookup[i];initialize(g,n,spec,i)
            assert g.run(n['native_gui_gal_InitOutput'],[])[0]==1
            g.remote.write(0x23806a0,b'\0');g.remote.write(0x2293340,bytes(40))
            result=action(g,n,i)
            value={'result':result,'memory':snapshot(g,n,spec),'framebuffers':g.remote.read(0x3c0000,19200).hex()};values.append(value)
        if values[1:]!=values[:1]*2:
            (out/'first-difference.json').write_text(json.dumps(dict(subject=subject,label=label,values=values),indent=2)+'\n');raise AssertionError(label+' differs')
        records.append(dict(function=subject,label=label,digest=hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()));counts[subject]+=1
        print('GUI_SYSTEM_SCREEN_PASS',len(records),label,flush=True)
    def fill(g,mode,pattern):
        g.remote.write(0x23806d0,W(mode));source=U(g.remote,0x2268098 if mode==1 else 0x226809c)
        g.remote.write(source,pattern);return source
    for mode in(1,0):
        for depth in(0,2):
            def save(g,n,i,mode=mode,depth=depth):
                for j in range(depth):
                    fill(g,mode,bytes([0x31+j])*9600);assert g.run(n[NEW[0]],[])[0]==j+1
                data=bytes((k*23+mode*41)&255 for k in range(9600));fill(g,mode,data)
                result=g.run(n[NEW[0]],[]);assert result[0]==depth+1
                ptr=U(g.remote,0x2293340+4*depth);assert ptr and g.remote.read(ptr,9600)==data
                return result
            compare(NEW[0],f'actual-DMA-save-mode{mode}-depth{depth}',save)
        for depth in((1,2)if mode==0 else()):
            def restore(g,n,i,mode=mode,depth=depth):
                for j in range(depth):
                    data=bytes([0x51+j])*9600;fill(g,mode,data);assert g.run(n[NEW[0]],[])[0]==j+1
                source=fill(g,mode,b'\xe4'*9600);result=g.run(n[NEW[1]],[])
                assert result[0]==depth and g.remote.read(0x23806a0,1)==bytes([depth-1])
                assert g.remote.read(source,9600)==data
                return result
            compare(NEW[1],f'actual-DMA-restore-mode{mode}-depth{depth}',restore)
    def maximum(g,n,i):g.remote.write(0x23806a0,b'\x0a');return g.run(n[NEW[0]],[])
    compare(NEW[0],'ten-slot-stack-full-guard',maximum)
    def allocation_failure(g,n,i):
        assert g.run(n['native_heap_init'],[HEAP+0x100,HEAP+0x1100])[0]==0
        result=g.run(n[NEW[0]],[]);assert result[0]==0 and U(g.remote,0x2293340)==0 and g.remote.read(0x23806a0,1)==b'\0';return result
    compare(NEW[0],'real-small-heap-allocation-failure',allocation_failure)
    compare(NEW[1],'empty-stack',lambda g,n,i:g.run(n[NEW[1]],[]))
    for pattern in(0x55,0xc7):
        def reset(g,n,i,pattern=pattern):
            g.remote.write(0x226816c,bytes([pattern])*128);g.remote.write(0x2293373,bytes([pattern])*11);g.remote.write(0x23806ac,W(0x12345678))
            result=g.run(n[NEW[3]],[])
            assert g.remote.read(0x226816c,128)==bytes(9)+bytes([pattern])*119
            assert g.remote.read(0x2293373,11)==bytes([pattern])+bytes(9)+bytes([pattern]) and U(g.remote,0x23806ac)==0
            return result
        compare(NEW[3],f'actual-keyboard-and-repeat-nine-byte-clear-{pattern}',reset)
    # Mode1 restoration calls the uninitialized low-IRAM LCD commit entry74.
    # Its original W00 failure is retained; do not execute it again before
    # the exact original code initializer is proved and recovered.
    assert len(records)==11
    return records,counts

def message_cases(guests,lookup,out,spec,traces):
    out=Path(out);records=[];counts=collections.Counter();raw=[]
    def reset_queue(g,n,window):
        q=g.run(n['native_gui_internal_MessageQueue'],[window])[0]
        # ThrowAwayMessages marks entries invalid; it does not dequeue them.
        # Use the real C queue lifecycle to create a genuinely empty ring.
        idle=U(g.remote,q+12);assert idle==n['native_gui_lifecycle_AcquireEvents']
        assert g.run(n['native_gui_internal_CleanupQueue'],[q])[0]==0
        assert g.run(n['native_gui_internal_InitQueue'],[q,16])[0]==1
        assert U(g.remote,q+12)==idle and U(g.remote,q)==0
        return q
    def windows(g,n,i,label,count=1):
        active_gui(g,n,i,spec,out,label);result=[]
        for _ in range(count):
            g.run(n['native_time_BuildWindow'],[CREATE,n['native_gui_DefaultMainWinProc'],0x2230fa0,0,0])
            assert U(g.remote,CREATE+24)==n['native_gui_DefaultMainWinProc']
            # A normal SDK borderless main window is sufficient for message
            # consumers. Caption bitmaps have another explicit pixel-source
            # domain, outside the strict62/72 automatic-row observer here.
            # Keep that observer's original guard unchanged.
            g.remote.write(CREATE,W(0x10000000))
            w=g.run(n['native_gui_CreateMainWindow'],[CREATE])[0];assert w not in(0,0xffffffff)
            assert U(g.remote,w+116)==n['native_gui_DefaultMainWinProc'];result.append(w)
        return result
    def compare(subject,label,action):
        values=[]
        for i,g in enumerate(guests):
            n=lookup[i];initialize(g,n,spec,i);result,owned=action(g,n,i)
            memory=snapshot(g,n,spec);heap=bytearray.fromhex(memory['private_heap']);ids=[]
            for w in owned:
                at=w+116;actual=U(g.remote,at);assert actual==n['native_gui_DefaultMainWinProc']
                struct.pack_into('<I',heap,at-HEAP,lookup[0]['native_gui_DefaultMainWinProc'])
                ids.append(dict(field=hex(at),actual=hex(actual),original=hex(lookup[0]['native_gui_DefaultMainWinProc']),producer='native_time_BuildWindow -> native_gui_CreateMainWindow',provider='native_gui_DefaultMainWinProc'))
            memory['private_heap']=heap.hex();memory['GUI_globals']=g.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
            value=dict(result=result,memory=memory,message=g.remote.read(MSG,28).hex(),pixels=g.remote.read(0x3c0000,19200).hex())
            raw.append(dict(label=label,implementation=i,value=value,window_callback_identities=ids));values.append(value)
        if values[1:]!=values[:1]*2:
            (out/'first-difference.json').write_text(json.dumps(dict(subject=subject,label=label,values=values),indent=2)+'\n');raise AssertionError(label+' differs')
        records.append(dict(function=subject,label=label,digest=hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()));counts[subject]+=1
        print('GUI_SYSTEM_MESSAGE_PASS',len(records),label,flush=True)
        with gzip.open(out/'raw-three-way.json.gz','wt',encoding='utf8')as f:json.dump(raw,f)
    for code in(0,1,15,16):
        for capture in('none','invalid','window'):
            for target in('none','window'):
                label=f'capture-code{code}-{capture}-{target}'
                def redirect(g,n,i,code=code,capture=capture,target=target,label=label):
                    ws=windows(g,n,i,label,2);cap=0 if capture=='none'else 0xffffffff if capture=='invalid'else ws[1]
                    old=0 if target=='none'else ws[0];g.remote.write(CAP,W(cap));g.remote.write(MSG,W(old,code,0x37,0x41,0x55,0x66,0x77))
                    result=g.run(n[NEW[4]],[MSG]);want=cap if code in(1,15)and cap not in(0,0xffffffff)and old else old
                    assert U(g.remote,MSG)==want;return result,ws
                compare(NEW[4],label,redirect)
    for kind in('posted','notify','quit','paint','tick','wait','stale'):
        label='poll-'+kind
        def poll(g,n,i,kind=kind,label=label):
            ws=windows(g,n,i,label);w=ws[0];q=reset_queue(g,n,w)
            prepare_flag(g,n,spec,0x100)
            if kind=='posted':assert g.run(n['native_gui_PostMessage'],[w,0x777,0x123,0x456])[0]==0
            elif kind=='notify':assert g.run(n['native_gui_SendNotifyMessage'],[w,0x778,0x234,0x567])[0]==0
            elif kind=='quit':assert g.run(n['native_gui_PostQuitMessage'],[w])[0]==0
            elif kind=='paint':assert g.run(n['native_gui_InvalidateRect'],[w,0,1])[0]==1
            elif kind=='tick':g.remote.write(q,W(0x20000000))
            elif kind=='stale':g.remote.write(q,W(0x50000000))
            result=g.run(n[NEW[5]],[MSG,w])
            (out/(label+'-actual-'+str(i)+'.json')).write_text(json.dumps(dict(result=result,message_all7=list(struct.unpack('<7I',g.remote.read(MSG,28))),queue=g.remote.read(q,164).hex()),indent=2)+'\n')
            assert result[0]==(0 if kind in('wait','stale')else 1)
            if kind=='posted':assert g.remote.read(MSG,16)==W(w,0x777,0x123,0x456)
            if kind=='notify':assert g.remote.read(MSG,16)==W(w,0x778,0x234,0x567)
            if kind=='quit':assert U(g.remote,MSG+4)==0x140
            if kind=='paint':assert U(g.remote,MSG)==w and U(g.remote,MSG+4)==0xb1
            if kind=='tick':assert g.remote.read(MSG,16)==W(0,0x144,0,0)
            return result,ws
        compare(NEW[5],label,poll)
    for slot in range(16):
        label='poll-real-registered-timer-slot'+str(slot)
        def timer(g,n,i,slot=slot,label=label):
            ws=windows(g,n,i,label);w=ws[0];q=reset_queue(g,n,w)
            for j in range(16):assert g.run(n['native_gui_SetTimer'],[w,100+j,7])[0]==1
            assert U(g.remote,q+32+4*slot)==w
            expected_id=U(g.remote,q+96+4*slot);g.remote.write(q,W(1<<slot))
            result=g.run(n[NEW[5]],[MSG,w]);assert result[0]==1 and g.remote.read(MSG,16)==W(w,0x144,expected_id,0)
            assert not(U(g.remote,q)&(1<<slot));return result,ws
        compare(NEW[5],label,timer)
    for kind,subject in zip(('set-last','kill-last','advance-all'),TIMER_REPAIRS):
        label='actual-timer-provider-'+kind
        def repaired(g,n,i,kind=kind,subject=subject,label=label):
            ws=windows(g,n,i,label);w=ws[0];q=reset_queue(g,n,w)
            for j in range(15 if kind=='set-last'else 16):assert g.run(n['native_gui_SetTimer'],[w,100+j,7])[0]==1
            if kind=='set-last':
                result=g.run(n[subject],[w,115,7]);assert result[0]==1
                assert g.remote.read(q+32,64)==W(*([w]*16))and g.remote.read(q+96,64)==W(*range(100,116))
                assert g.remote.read(q+160,2)==b'\0\0'
            elif kind=='kill-last':
                g.remote.write(q,W(0x8000));result=g.run(n[subject],[w,115]);assert result[0]==1
                assert struct.unpack('<H',g.remote.read(q+160,2))[0]==0x8000 and not(U(g.remote,q)&0x8000)
            else:
                result=g.run(n[subject],[7]);assert result[0]is None and U(g.remote,q)&0xffff==0xffff
            return result,ws
        compare(subject,label,repaired)
    for kind in('posted','wait','quit'):
        label='wait-painted-'+kind
        def painted(g,n,i,kind=kind,label=label):
            ws=windows(g,n,i,label);w=ws[0];q=reset_queue(g,n,w)
            prepare_flag(g,n,spec,0x100)
            if kind=='posted':
                for code in(0x777,0x778,0x143):assert g.run(n['native_gui_PostMessage'],[w,code,0x57,0x69])[0]==0
            elif kind=='quit':assert g.run(n['native_gui_PostQuitMessage'],[w])[0]==0
            result=g.run(n[NEW[2]],[w]);assert result[0]==0
            return result,ws
        compare(NEW[2],label,painted)
    assert len(records)==53
    return records,counts
