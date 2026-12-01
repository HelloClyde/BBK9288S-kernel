"""Python client -> actual C33 protocol/FSM/GUI hook/native A FAT operations.

Only NAND sector transport and ROS scheduling/CPU locks are fixtures. Native
PostMessage and desktop procedure run; this component test dequeues messages
and switches synthetic GUI/worker TCBs explicitly. USB wire is a Python adapter.
"""
import hashlib,json,struct,sys,tempfile
from pathlib import Path
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,EXT,RESERVE
from verify_model_backlight_qemu import Guest
from test_sd_candidate_qemu import DATA,fat16_fixture


def main():
    image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text())
    syms={k:int(v,16)for k,v in meta['symbols'].items()};g=Guest(image);r=g.r
    records=[];sectors=[]
    try:
        g.call(int(meta['bootstrap'],16),stop=0x200468a);g.call(0x2004772)
        g.call(0x209727a,(EXT+RESERVE-1,0x26fffff))
        r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8))
        def get(a):return struct.unpack('<I',r.read(a,4))[0]
        def put(a,v):r.write(a,struct.pack('<I',v))
        base=0x027d0000;gui=base+72;worker=base+8*72
        for a in (0x22523f8,0x2252428,0x2252430,0x225243c,0x2252440):put(a,base)
        put(base+72+24,0x203863e);put(0x2319df8,gui);r.write(0x2319e00,bytes(4))
        def lock(reg):reg[17]&=~0x10;r.write(0x2319e01,b'\3');return 0
        def unlock(reg):reg[17]|=0x10;r.write(0x2319e01,b'\0');return 0
        handlers={0x20927de:lock,0x2092808:unlock,0x209331c:lambda _:0,0x2093274:lambda _:0,
                  0x20938e2:lambda _:0,0x20803f6:lambda _:0}
        disk=fat16_fixture()
        def sector(reading):
            def transfer(reg):
                assert get(0x2319df8)==gui,'native FS escaped the GUI task'
                assert reg[17]&0x10 and not r.read(0x2319e01,1)[0],'native FS called under CPU lock'
                lba,count,buffer=reg[7:10];offset=(lba-32+63)*512;n=count*512
                assert 0<=offset<=len(disk)-n
                if reading:r.write(buffer,disk[offset:offset+n])
                else:disk[offset:offset+n]=r.read(buffer,n)
                sectors.append(('read'if reading else 'write',lba,count));return 0
            return transfer
        handlers.update({0x2081e62:sector(True),0x2081ec0:sector(False)})
        for address in handlers:assert r.command(f'Z0,{address:x},2')=='OK'
        def call(name,*args,task=worker):
            put(0x2319df8,task)
            result,_=r.invoke4(syms[name]if isinstance(name,str)else name,args,handlers=handlers,psr=0x10)
            return result
        queue,ring=0x2293138,DATA+0x4000
        r.write(queue,bytes(32));put(queue+16,ring);put(queue+20,32);put(0x22931dc,0)
        assert call('debug_start',task=gui)==0
        context=get(syms['debug_context']);assert context
        assert call('d88_files_start')==0
        assert get(0x22932e4)!=0
        call('debug_protocol_init')
        def dispatch():
            assert call('d88_files_poll')==0
            rd,wr=get(queue+24),get(queue+28)
            if rd!=wr:
                message=struct.unpack('<4I',r.read(ring+rd*28,16))
                assert message[:2]==(0,0x7f88),message
                put(queue+24,(rd+1)%32)
                assert call(0x2036518,*message,task=gui)==0
        sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'debugger'))
        from host.client import Client,FileError
        class Wire:
            def reset_input_buffer(self):self.data=b'';call('dbg_reset_session',context)
            def write(self,data):
                dispatch();r.write(DATA,data)
                assert call('dbg_feed',context,DATA,len(data))==len(data)
                ptr=call('dbg_reply',context,DATA+0x1000)
                self.data=r.read(ptr,get(DATA+0x1000));return len(data)
            def read(self,n):
                part,self.data=self.data[:min(n,97)],self.data[min(n,97):]
                if not self.data:call('dbg_consume_reply',context)
                return part
            def flush(self):pass
            def close(self):pass
        with tempfile.TemporaryDirectory()as tmp,Client(transport=Wire(),timeout=30)as client:
            assert client.status()['caps']==0x7f
            path='A:\\中文文件.bin';source=Path(tmp)/'upload.bin';dest=Path(tmp)/'download.bin'
            for payload,replace in ((b'first file\n',False),(bytes(range(251))*81,True)):
                source.write_bytes(payload)
                put_result=client.put_file(source,path,replace=replace)
                get_result=client.get_file(path,dest)
                assert dest.read_bytes()==payload
                records.append({'bytes':len(payload),'replace':replace,'put':put_result,'get':get_result})
            before=bytes(disk)
            try:client.put_file(source,path)
            except FileError as e:assert e.result==-705
            else:raise AssertionError('existing target accepted without replace')
            assert bytes(disk)==before,'refused upload changed the medium'
            try:client.get_file('A:\\missing.bin',dest)
            except FileError as e:assert e.result==-704
            else:raise AssertionError('missing file did not report NOT_FOUND')
        # Drain cancellation and detach ownership before exit.
        call('d88_files_reset',0)
        for _ in range(64):
            dispatch()
            if call('d88_files_shutdown_poll')==0:break
        else:raise AssertionError('file shutdown did not finish')
        assert get(0x22932e4)==0 and call('d88_file_pending')==0
        report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
            'caps':127,'cases':records,'sector_operations':len(sectors),'native_context_checked':True,
            'existing_file_refused_without_change':True,'missing_file_notfound':True,'hook_released':True}
        (BUILD_DIR/'debug-files-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(f'PASS C33 file upload/replace/download, GBK, readback, errors and GUI hook cleanup; {len(sectors)} native sector operations')
    finally:g.close()


if __name__=='__main__':main()
