"""Actual C33 mode selector, task setup, protocol, LCD capture and GUI keys.

USB wire/FIFO and scheduler execution are tested separately. STA and CPU locks
are intercepted here; native allocation, vcre_tsk, message queue and debug code run.
"""
import hashlib,json,struct,zlib
from pathlib import Path
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,EXT,RESERVE
from verify_model_backlight_qemu import Guest
from test_sd_candidate_qemu import DATA


def main():
    image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text())
    syms={k:int(v,16)for k,v in meta['symbols'].items()};g=Guest(image);r=g.r;records=[]
    try:
        g.call(int(meta['bootstrap'],16),stop=0x200468a)
        g.call(0x2004772);g.call(0x209727a,(EXT+RESERVE-1,0x26fffff))
        # No RTOS is running in this component fixture. Mask CPU IRQ sources
        # before enabling the PSR task-context bit for the guarded API.
        r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8))
        def get(a):return struct.unpack('<I',r.read(a,4))[0]
        def put(a,v):r.write(a,struct.pack('<I',v))
        base=0x027d0000;current=base+72
        for a in (0x22523f8,0x2252428,0x2252430,0x225243c,0x2252440):put(a,base)
        put(0x2319df8,current);r.write(0x2319e00,bytes(4))
        calls=[]
        def sta(reg):
            assert reg[6]==8
            # Exercise the native STA current-TCB side effect explicitly.
            put(0x2319df8,base+8*72);r.write(base+8*72+63,b'\3');return 0
        handlers={0x20938e2:sta,0x20927de:lambda _:0,0x2092808:lambda _:0,
                  0x209331c:lambda _:0,0x2093274:lambda _:0}
        for address in handlers:assert r.command(f'Z0,{address:x},2')=='OK'
        def call(name,*args,extra=None):
            entry=syms[name]if isinstance(name,str)else name
            h=dict(handlers);h.update(extra or {})
            v,_=r.invoke4(entry,args,handlers=h,psr=0x10)
            records.append({'call':name if isinstance(name,str)else hex(name),'return':hex(v)})
            return v
        assert get(0x21e8cbc)==syms['usb_mode_menu']
        # First disk selection after cold bootstrap must not start Debug or
        # allocate its context. Use real debug_stop and the real CDC owner.
        popup=0x205e672;native=0x2043408;notice=0x202a60a
        for address in (popup,native,notice):assert r.command(f'Z0,{address:x},2')=='OK'
        first_disk=[]
        def first_native(reg):first_disk.append(tuple(reg[6:10]));return 0x5678
        assert get(syms['debug_state'])==get(syms['owner'])==0
        assert call('usb_mode_menu',1,2,3,4,extra={popup:lambda _:0,native:first_native})==0x5678
        assert first_disk==[(1,2,3,4)]
        assert get(syms['debug_state'])==get(syms['debug_context'])==get(syms['debug_task_created'])==0
        assert call('debug_start')==0
        context=get(syms['debug_context']);assert EXT+RESERVE<=context<0x26fffff
        assert get(0x2319df8)==current,'STA leaked worker TCB into GUI context'
        assert get(base+8*72+24)==syms['debug_worker']
        assert get(base+8*72+20)>context
        assert call('d88_input_available')==1
        call('debug_protocol_init')
        sequence=0
        def request(op,payload=b'',ack=True):
            nonlocal sequence
            sequence+=1
            head=struct.pack('<4sBBHHH',b'88DB',1,op,sequence,len(payload),0)
            raw=head+payload+struct.pack('<I',zlib.crc32(head+payload)&0xffffffff)
            r.write(DATA,raw);assert call('dbg_feed',context,DATA,len(raw))==len(raw)
            pointer=call('dbg_reply',context,DATA+0x1000);size=get(DATA+0x1000)
            response=r.read(pointer,size)
            magic,version,got_op,seq,n,status=struct.unpack_from('<4sBBHHH',response)
            assert (magic,version,got_op,seq)==(b'88DB',1,op|0x80,sequence)
            assert len(response)==16+n and zlib.crc32(response[:-4])&0xffffffff==struct.unpack_from('<I',response,len(response)-4)[0]
            if ack:call('dbg_consume_reply',context)
            return status,response[12:-4]
        assert request(2)[0]==4,'status before identity handshake was accepted'
        status,identity=request(1);assert status==0 and identity==meta['usb_modes']['protocol'].encode()
        status,data=request(2);assert status==0
        image_id,caps,*_=struct.unpack('<8I',data)
        assert image_id==int(meta['usb_modes']['debug_image_id'],16) and caps==0x13f
        r.write(DATA+0x2000,b'C33 debug RAM!')
        assert request(3,struct.pack('<II',DATA+0x2000,14))==(0,b'C33 debug RAM!')
        for addr,length in ((0x1000000,4),(0xfffffff0,64),(0x2800000,1)):
            assert request(3,struct.pack('<II',addr,length))[0]==1
        status,info=request(10);scratch,size=struct.unpack('<II',info);assert status==0 and size==512
        assert request(9,struct.pack('<I',DATA)+b'unsafe')[0]==1
        assert request(9,struct.pack('<I',scratch+1)+b'12345')[0]==0
        assert request(3,struct.pack('<II',scratch+1,5))==(0,b'12345')
        # Real LCD pixel expansion: 160x240, 2bpp, high pixel first.
        put(0x23806d4,160);put(0x23806d8,240)
        r.write(0x380200,b'\1\0');r.write(0x380042,struct.pack('<H',19));r.write(0x38004c,struct.pack('<H',239));r.write(0x380210,bytes(2))
        for i,value in enumerate((0,84,168,252)):r.write(0x380401+i*4,bytes([value]))
        vram=bytes(range(256))*38;r.write(0x3c0000,vram[:9600])
        status,screen=request(5);token,w,h,bpp,stride,n,fmt,flags=struct.unpack('<8I',screen)
        assert status==0 and (w,h,bpp,stride,n,fmt)==(160,240,8,160,38400,1)
        expected=bytes(((byte>>shift)&3)*85 for byte in vram[:9600]for shift in (6,4,2,0))
        for offset in (0,480,160*120,38400-480):
            assert request(6,struct.pack('<III',token,offset,480))==(0,expected[offset:offset+480])
        assert request(7,struct.pack('<I',token))[0]==0
        # Original PostMessage writes a real native desktop queue.
        queue,ring=0x2293138,DATA+0x4000
        r.write(queue,bytes(32));put(queue+16,ring);put(queue+20,8);put(0x22931dc,0)
        assert request(4,struct.pack('<I',75))[0]==0
        call('d88_input_poll');call('d88_input_poll')
        assert struct.unpack('<4I',r.read(ring,16))==(0,0x10,75,0)
        assert struct.unpack('<4I',r.read(ring+28,16))==(0,0x12,75,0)
        assert not call('d88_input_pending')
        # Escape belongs to the validated active dialog; navigation, Enter
        # and game keys retain the focused-control route. Use native queues.
        key_routing=[]
        window,focus=DATA+0x8000,DATA+0x8100
        other,other_focus=DATA+0x8200,DATA+0x8300
        def make_window(main,child):
            r.write(main,bytes(0xe0));r.write(main,struct.pack('<HH',1,0x11))
            put(main+0xdc,queue);put(main+0xc4,child)
            r.write(child,bytes(0xbc));r.write(child,struct.pack('<HH',1,0x12))
            put(child+0xb8,main)
        make_window(window,focus);make_window(other,other_focus)
        for scan in (1,103,108,105,106,28,44,45,30,57):
            put(queue+24,0);put(queue+28,0);put(0x22931dc,window)
            assert request(4,struct.pack('<I',scan))[0]==0
            assert call('d88_input_poll')==0
            chosen=window if scan==1 else focus
            assert struct.unpack('<4I',r.read(ring,16))==(chosen,0x10,scan,0)
            # A focus/active switch between DOWN and UP must never retarget UP.
            put(0x22931dc,other)
            assert call('d88_input_poll')==0
            assert struct.unpack('<4I',r.read(ring+28,16))==(chosen,0x12,scan,0)
            assert not call('d88_input_pending')
            key_routing.append({'scan':scan,'target':'main' if scan==1 else 'focus','up_pinned':True})
        # A closed/destroyed dialog cannot receive UP through its old handle,
        # and the new active window must not receive a stray release either.
        put(queue+24,0);put(queue+28,0);put(0x22931dc,window)
        assert request(4,struct.pack('<I',1))[0]==0;call('d88_input_poll')
        r.write(window,bytes(4));put(0x22931dc,other)
        assert call('d88_input_poll')==0xffffffff
        assert get(queue+28)==1 and not call('d88_input_pending')
        assert call('d88_input_last_error')==0xffffffff
        key_routing.append({'scan':1,'destroyed_dialog':'UP dropped, no retarget'})
        # Escape does not dereference a stale child focus; main/queue guards
        # still apply. Non-Escape keys continue to reject the invalid focus.
        make_window(window,focus);put(window+0xc4,0x1000000)
        put(queue+24,0);put(queue+28,0);put(0x22931dc,window)
        assert request(4,struct.pack('<I',1))[0]==0
        call('d88_input_poll');call('d88_input_poll')
        assert struct.unpack('<4I',r.read(ring,16))==(window,0x10,1,0)
        assert request(4,struct.pack('<I',28))[0]==0
        assert call('d88_input_poll')==0xffffffff and get(queue+28)==2
        r.write(window,struct.pack('<HH',1,0x12))
        assert request(4,struct.pack('<I',1))[0]==0
        assert call('d88_input_poll')==0xffffffff and get(queue+28)==2
        key_routing.append({'stale_focus':'Escape uses valid main; Enter rejected','invalid_main':'Escape rejected'})
        put(0x22931dc,0);put(queue+24,0);put(queue+28,2)
        call('d88_input_reset')
        # Touch uses the desktop, independent of keyboard focus. Native GUI
        # hit testing is exercised separately with the full ROS/GUI runtime.
        def touch(action,x=10,y=20):
            return request(22,struct.pack('<III',action,x,y))[0]
        for payload in (b'',struct.pack('<II',1,10),struct.pack('<III',0,0,0),
                        struct.pack('<III',4,0,0),struct.pack('<III',1,160,0),
                        struct.pack('<III',1,0,240),struct.pack('<III',1,0xffffffff,0)):
            assert request(22,payload)[0]==1
        assert touch(2)==1,'MOVE without DOWN was accepted'
        assert touch(3)==0,'idle UP should be harmless'
        assert touch(1)==0 and touch(2)==2,'pending DOWN was overwritten'
        call('d88_input_cancel');assert not call('d88_input_pending')
        assert touch(1,0,0)==0;call('d88_input_poll')
        assert touch(1)==1,'duplicate DOWN was accepted'
        assert request(4,struct.pack('<I',75))[0]==2,'key interleaved into held pen'
        assert touch(2,159,239)==0;call('d88_input_poll')
        # Cancel after accepted DOWN sends UP at the last delivered point.
        call('d88_input_cancel');call('d88_input_poll')
        assert not call('d88_input_pending')
        rows=[struct.unpack('<4I',r.read(ring+28*i,16))for i in (2,3,4)]
        assert rows==[(0,1,0x1000,0),(0,4,0x1000,159|(239<<16)),(0,2,0,159|(239<<16))],rows
        # A full native message ring keeps the pending release for a retry.
        assert touch(1,10,20)==0;call('d88_input_poll')
        put(queue+24,0);put(queue+28,7)
        call('d88_input_cancel');assert call('d88_input_poll')==0xfffffffe
        assert call('d88_input_pending')
        put(queue+24,1);call('d88_input_poll');assert not call('d88_input_pending')
        assert struct.unpack('<4I',r.read(ring+28*7,16))==(0,2,0,10|(20<<16))
        put(queue+24,get(queue+28)) # Simulate the GUI consuming queued input.
        # STOP is deferred until its response is consumed, including a ZLP.
        _,pending,stopped,_=struct.unpack('<4I',r.read(syms['debug_core_layout'],16))
        status,_=request(8,ack=False);assert status==0
        assert get(context+pending)==1 and get(context+stopped)==0
        call('dbg_consume_reply',context);assert get(context+stopped)==1
        call('dbg_reset_session',context)
        assert request(2)[0]==4
        # Run the delivered Python client's framing/identity logic against the
        # actual C33 protocol code. The adapter replaces the USB wire only.
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'debugger'))
        from host.client import Client
        class Wire:
            def reset_input_buffer(self):
                self.data=b'';call('dbg_reset_session',context)
            def write(self,data):
                r.write(DATA,data);assert call('dbg_feed',context,DATA,len(data))==len(data)
                pointer=call('dbg_reply',context,DATA+0x1000)
                self.data=r.read(pointer,get(DATA+0x1000));return len(data)
            def read(self,n):
                data,self.data=self.data[:min(n,7)],self.data[min(n,7):]
                if not self.data:call('dbg_consume_reply',context)
                return data
            def flush(self):pass
            def close(self):pass
        with Client(transport=Wire(),timeout=30)as client:
            assert client.identity==identity.decode()
            assert client.status()['caps']==0x13f
            assert client.read_memory(scratch+1,5)==b'12345'
            client.touch('down',50,60);call('d88_input_poll')
            client.touch('move',51,61);call('d88_input_poll')
            client.touch('up',51,61);call('d88_input_poll')
            assert not call('d88_input_pending')
        # Exercise menu choices without invoking the modal native disk dialog.
        popup=0x205e672;native=0x2043408
        for address in (popup,native):assert r.command(f'Z0,{address:x},2')=='OK'
        def menu(reg):
            assert get(reg[6])==2
            assert reg[8]==0,'popup must use the full desktop, not the short status bar'
            text=r.read(get(reg[6]+4),40)
            assert '普通磁盘模式'.encode('gbk')in text and b'Debug 'in text
            return 0xffffffff
        assert call('usb_mode_menu',extra={popup:menu})==0
        assert get(syms['debug_state'])==1
        # Simulate already-completed worker stop for disk delegation.
        put(syms['debug_state'],4)
        def native_entry(reg):calls.append(tuple(reg[6:10]));return 0x1234
        assert call('usb_mode_menu',10,20,30,40,extra={popup:lambda _:0,native:native_entry})==0x1234
        assert calls==[(10,20,30,40)]
        # Reproduce the old generic -404: an inactive Debug task and retained
        # ownership failure. Surface the actual failure without entering MSC.
        errors=[]
        def error_box(reg):
            def string(address):
                raw=r.read(address,64);return raw.split(b'\0',1)[0]
            errors.append((string(reg[7]),string(reg[8])));return 0
        put(syms['owner'],5);put(syms['owner']+4,-37&0xffffffff)
        assert call('usb_mode_menu',extra={popup:lambda _:0,notice:error_box})==(-37&0xffffffff)
        assert errors[-1]==(b'USB error: FFFFFFDB\nD=4 U=5',b'USB Disk')
        assert len(calls)==1
        put(syms['owner'],0);put(syms['owner']+4,0)
        # Native disk preparation errors use the disk title/code, once; an
        # original storage-readiness notice remains delegated unchanged.
        def failed_disk(_):put(syms['usb_disk_error'],-204&0xffffffff);return 0
        assert call('usb_mode_menu',extra={popup:lambda _:0,native:failed_disk,notice:error_box})==(-204&0xffffffff)
        assert errors[-1]==(b'USB error: FFFFFF34\nD=4 U=0',b'USB Disk')
        count=len(errors)
        assert call('usb_disk_notice',extra={notice:error_box})==0 and len(errors)==count
        put(syms['usb_disk_error'],0)
        assert call('usb_disk_notice',0,syms['usb_disk_error'],syms['debug_state'],0,extra={notice:lambda _:0x4321})==0x4321
        # Preserve file-service cleanup errors too; do not flatten them to -404.
        progress=syms['d88_files_gui_progress'];assert r.command(f'Z0,{progress:x},2')=='OK'
        put(syms['debug_state'],2);put(syms['files_diagnostic']+4,1)
        assert call('usb_mode_menu',extra={popup:lambda _:0,progress:lambda _:(-876&0xffffffff),notice:error_box})==(-876&0xffffffff)
        assert errors[-1]==(b'USB error: FFFFFC94\nD=2 U=0',b'USB Disk')
        report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
                'debug_identity':identity.decode(),'caps':caps,'snapshot':[160,240],
                'fixtures':'Mocked STA, CPU locks and allocator semaphores; synthetic LCD pixels and initialized native queue; no RTOS scheduling or physical USB',
                'key_routing':key_routing,
                'cases':records}
        (BUILD_DIR/'debug-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(f'PASS {len(records)} debug C33 operations; core/ABI/LCD/GUI keys/menu')
    finally:g.close()


if __name__=='__main__':main()
