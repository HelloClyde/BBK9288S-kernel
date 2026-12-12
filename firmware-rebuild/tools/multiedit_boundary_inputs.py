"""Legal application messages and real allocator pressure for MultiEdit.

No control/state/function output is supplied here. Text buffers and clip
rectangles are application inputs; every state change is made by target code.
"""
import struct
from gui_lifecycle_cases import INPUT,U,W

def pressure(g,n,remaining):
    """Own all existing free holes, then an ordinary malloc tail allocation."""
    owned=[];before=g.remote.read(0x231a790,20)
    for _ in range(2048):
        first,high,end,low,count=struct.unpack('<5I',g.remote.read(0x231a790,20))
        hole=None
        for j in range(count):
            address,size=struct.unpack('<2I',g.remote.read(high-8*(j+1),8))
            if not size&1:hole=(address,size);break
        if hole is None:break
        address,size=hole;actual,events=g.run(n['native_runtime_malloc'],[size])
        assert not events and actual==address,('actual exact free-hole ownership',hole,actual)
        owned.append(actual)
    else:raise AssertionError('allocator hole enumeration exceeded bound')
    first,high,end,low,count=struct.unpack('<5I',g.remote.read(0x231a790,20))
    size=low-end-remaining-8
    assert size>0 and not size&3
    actual,events=g.run(n['native_runtime_malloc'],[size]);assert not events and actual==end
    owned.append(actual)
    assert U(g.remote,0x231a79c)-U(g.remote,0x231a798)==remaining
    return dict(before_controls=before.hex(),owned=owned,remaining=remaining,tail_size=size)

def release_pressure(g,n,lease):
    for address in reversed(lease['owned']):
        unused,events=g.run(n['native_runtime_free'],[address]);assert not events
    assert g.remote.read(0x231a790,20).hex()==lease['before_controls'],'actual pressure allocations must restore prior allocator ownership'

def exercise(g,n,window,data,style,send,capture,*,large_heap=False):
    actions=[]
    def perform(label,msg,wp=0,lp=0):
        result=send(msg,wp,lp);capture('boundary-'+label,result)
        actions.append(dict(label=label,message=msg,wparam=wp,lparam=lp,result=result))
        print('MULTIEDIT_BOUNDARY',hex(style),label,flush=True)
        return result
    def replace(label,text):
        assert len(text)<3000
        g.remote.write(INPUT+512,text+b'\0'+bytes(8))
        return perform(label,0x134,0,INPUT+512)
    perform('writable',0xf0cf,0)
    perform('limit-default',0xf0c5,100000)
    for length in (999,1000,1001):
        replace('ascii-length-'+str(length),b'A'*length)
        perform('ascii-length-query-'+str(length),0x132)
        perform('long-home-'+str(length),0x10,102)
        perform('long-end-'+str(length),0x10,107)
        perform('long-insert-ascii-'+str(length),0x11,ord('Z'))
        perform('long-insert-GBK-'+str(length),0x11,0xd0d6)
        perform('long-paint-'+str(length),0xb1)
    for label,text in [('lead-only',b'A\x81'),('invalid-trail',b'A\x81 '),('ff-pair',b'A\xff\xff'),('mixed',b'A\xd6\xd0B\x81')]:
        replace('gbk-'+label,text)
        perform('gbk-paint-'+label,0xb1)
        perform('gbk-home-'+label,0x10,102)
        perform('gbk-end-'+label,0x10,107)
        perform('gbk-backspace-'+label,0x10,14)
    replace('enter-limit-source',b'AB')
    perform('enter-limit-three',0xf0c5,3)
    perform('enter-limit-rejected',0x10,28)
    perform('enter-limit-five',0xf0c5,5)
    perform('enter-limit-accepted',0x10,28)
    perform('enter-limit-repeat',0x10,28)
    perform('limit-restore',0xf0c5,100000)
    replace('selection-source',b'One two three four five six seven eight nine ten\r\nSecond\r\nThird')
    for label,first,count in [('past-end',9999,5),('negative',0xffffffff,8),('zero-count',0,0),('wrapping-count',2,0xffffffff),('bounded',1,7)]:
        perform('selection-'+label,0xf0b1,first,count)
        perform('selection-paint-'+label,0xb1)
    perform('selection-clear',0xf0b1,0xffffffff,0)
    for label,rect in [('outside',(-100,-100,-1,-1)),('partial',(-4,-4,20,18)),('reverse',(80,30,8,3)),('empty',(5,5,5,5))]:
        g.remote.write(INPUT+4000,W(*rect))
        ret,events=g.run(n['native_gui_InvalidateRect'],[window,INPUT+4000,1]);assert not events
        capture('boundary-clip-'+label,ret);perform('clip-paint-'+label,0xb1)
    perform('disabled',0x135,0);perform('disabled-paint',0xb1);perform('enabled',0x135,1)
    replace('pressure-source',b'AB')
    constructor_failures=[];retired_callback_windows=[]
    parent,events=g.run(n['native_gui_GetParent'],[window]);assert not events
    for capacity in (0,512,2048,6144):
        allocation_lease=pressure(g,n,capacity)
        attempted_window=U(g.remote,0x231a798)
        try:
            # A private32B+8B region makes the factory failure frees own its
            # allocations. exstyle0 would alias the live parent's region and
            # has not been approved as a safe factory failure domain.
            result,events=g.run(n['native_gui_CreateWindowEx'],[INPUT+64,0,0x08000800,0x40000000,99,0,0,80,24,parent,0])
            assert not events and result==0xffffffff
            if capacity:
                assert U(g.remote,attempted_window+116)==n['native_gui_multiedit_Proc']
                retired_callback_windows.append(attempted_window)
            constructor_failures.append(dict(capacity=capacity,return_value=result,actual_retired_window=attempted_window if capacity else None,private_regions=True,caption=None,DestroyControl_called_on_failed_handle=False))
            capture('boundary-constructor-real-heap-OOM-'+str(capacity),result)
        finally:release_pressure(g,n,allocation_lease)
        capture('boundary-constructor-OOM-pressure-released-'+str(capacity))
    lease=pressure(g,n,256)
    try:
        before=g.remote.read(data,1216);perform('real-heap-enter-OOM',0x10,28)
        assert U(g.remote,data+24)==1 and U(g.remote,data+76)==2
        perform('real-heap-paint-buffer-OOM',0xb1)
        lease['controls_after_subjects']=g.remote.read(0x231a790,20).hex()
    finally:release_pressure(g,n,lease)
    capture('boundary-pressure-released')
    perform('pressure-recovery-enter',0x10,28)
    perform('final-paint',0xb1)
    depth_records=[]
    if large_heap:
        # Enter's100-line quota is reached by actual SetText allocations.
        # No state counter, linked node or allocation result is supplied.
        replace('ninety-nine-lines',b'\r\n'.join([b'A']*99))
        assert U(g.remote,data+24)==99
        perform('enter-to-hundred',0x10,28);assert U(g.remote,data+24)==100
        perform('enter-at-hundred-rejected',0x10,28);assert U(g.remote,data+24)==100
        replace('one-hundred-lines',b'\r\n'.join([b'A']*100))
        perform('initial-hundred-enter-rejected',0x10,28);assert U(g.remote,data+24)==100
        replace('after-hundred-reset',b'Outer')
        parent=window
        try:
            g.remote.write(INPUT+3900,b'Nested\0')
            for depth in range(8):
                child,events=g.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+3900,0x08000800,0,100+depth,0,0,80,24,parent,0])
                assert not events and child not in(0,0xffffffff)
                assert U(g.remote,child+116)==n['native_gui_multiedit_Proc']
                child_data=U(g.remote,child+112)
                depth_records.append(dict(depth=depth+1,window=child,state_address=child_data,initial_state=g.remote.read(child_data,1216).hex()))
                parent=child;capture('boundary-real-child-depth-'+str(depth+1))
            result,events=g.run(n['native_gui_InvalidateRect'],[window,0,1]);assert not events
            capture('boundary-recursive-invalidation-depth-eight',result)
        finally:
            for row in reversed(depth_records):
                result,events=g.run(n['native_gui_DestroyControl'],[row['window']]);assert not events and result==1
                row['normal_DestroyControl_return']=result
        capture('boundary-nested-controls-destroyed')
    return dict(actions=actions,real_heap_pressure=lease,constructor_real_failures=constructor_failures,nested_real_controls=depth_records,retired_callback_windows=retired_callback_windows)
