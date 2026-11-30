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
        assert image_id==int(meta['usb_modes']['debug_image_id'],16) and caps==0x3f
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
            assert client.status()['caps']==0x3f
            assert client.read_memory(scratch+1,5)==b'12345'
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
        report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
                'debug_identity':identity.decode(),'caps':caps,'snapshot':[160,240],
                'fixtures':'Mocked STA, CPU locks and allocator semaphores; synthetic LCD pixels and initialized native queue; no RTOS scheduling or physical USB',
                'cases':records}
        (BUILD_DIR/'debug-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(f'PASS {len(records)} debug C33 operations; core/ABI/LCD/GUI keys/menu')
    finally:g.close()


if __name__=='__main__':main()
