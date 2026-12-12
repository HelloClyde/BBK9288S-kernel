"""Real FAT rows and bounded external headers; no ordinary result substitution.

Synthetic headers exercise the restored decoder, not successful word lookup.
All malformed unterminated/overlong/negative-length/overflow domains stay out.
Failure leaks are observed before fixture cleanup through real FS/heap APIs.
"""
import hashlib,json,struct
from test_stock_usb_application_actual import exhaust

W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
U=lambda r,a:int.from_bytes(r.read(a,4),'little')
TEXT=0x270b200;MODE=0x270b600;DATA=0x270c000;CAPACITY=0x5a00
FIRST=0x22f5c80;END=0x22f6c8c;NAME=0x2387c18;FILETABLE=0x23088e4

def allocated(r):
    top=U(r,0x231a794);count=U(r,0x231a7a0);assert count<4096
    values={}
    for i in range(count):
        pointer,flags=struct.unpack('<II',r.read(top-8*(i+1),8))
        if flags&1:values[pointer]=flags&~1
    return values

def streams(r):return {v for v in struct.unpack('<100I',r.read(FILETABLE,400))if v}

def swap_pairs(raw):
    result=bytearray(raw)
    for i in range(0,len(raw)-1,2):result[i],result[i+1]=result[i+1],result[i]
    return bytes(result)

def header_image(offset,first_length,second_length,*,mismatch=False):
    signature=b'DICTIONARY-SYNTHETIC\0'+bytes(range(32-len(b'DICTIONARY-SYNTHETIC\0')))
    assert len(signature)==32
    head=bytearray(64);head[6:38]=signature
    block=bytearray((i*29+17)&255 for i in range(8192))
    for at,length,bias in((0,first_length,0x31),(0x800,second_length,0x71)):
        assert 0<=length<=1000
        struct.pack_into('>IIHI',block,at,0x80+bias,0x400+bias,length,0xabc01234+bias)
        block[at+14:at+14+length]=bytes((i*7+bias)&255 for i in range(length))
        block[at+14+length:at+14+2*length]=bytes((i*11+bias+3)&255 for i in range(length))
    block[0x1000]=0x4e;block[0x1001:0x1021]=signature
    if mismatch:block[0x1001]^=1
    struct.pack_into('>I',block,0x1040,0x76543210)
    return bytes([0x5c])*offset+bytes(head)+bytes(block),bytes(block)

def expected_globals(block,offset,mode):
    result=bytearray([0xa5])*(END-FIRST)
    def word(at,value):struct.pack_into('<I',result,at-FIRST,value&0xffffffff)
    def half(at,value):struct.pack_into('<H',result,at-FIRST,value&0xffff)
    def copy(at,value):result[at-FIRST:at-FIRST+len(value)]=value
    copy(0x22f5c84,block[0x1001:0x1021]);word(0x22f5c80,0x76543210)
    a,b,length,count=struct.unpack_from('>IIHI',block,0)
    count&=65535
    first_base=offset+0x2000+a
    for at,value in((0x22f6c44,offset+0x2000),(0x22f6c48,first_base),(0x22f6c4c,0x22f5ca4),
        (0x22f6c54,0x22f608c),(0x22f6c5c,count),(0x22f6c60,NAME),(0x22f6c64,offset+0x1540),(0x22f6c88,NAME)):
        word(at,value)
    half(0x22f6c50,length);half(0x22f6c58,length)
    copy(0x22f5ca4,swap_pairs(block[14:14+length]));copy(0x22f608c,swap_pairs(block[14+length:14+2*length]))
    if mode:
        a2,_,length2,_=struct.unpack_from('>IIHI',block,0x800);base=first_base+b
        for at,value in((0x22f6c6c,base),(0x22f6c70,base+a2),(0x22f6c74,0x22f6474),
            (0x22f6c7c,0x22f685c),(0x22f6c84,count)):word(at,value)
        half(0x22f6c78,length2);half(0x22f6c80,length2)
        copy(0x22f6474,swap_pairs(block[0x80e:0x80e+length2]));copy(0x22f685c,swap_pairs(block[0x80e+length2:0x80e+2*length2]))
    return bytes(result)

def exercise(g,n,r,out,implementation):
    rows=[]
    def run(name,args=()):
        result,events=g.run(n[name],list(args));assert not events,(name,events)
        return result
    def write_file(path,data):
        r.write(TEXT,path+b'\0');r.write(MODE,b'wb\0');r.write(DATA,data)
        handle=run('native_fs_fopen',(TEXT,MODE));assert handle not in(0,0xffffffff)
        if data:assert run('native_fs_fwrite',(DATA,1,len(data),handle))==len(data)
        assert run('native_fs_fclose',(handle,))==0
    prefix=r.read(0x2206458,23).split(b'\0',1)[0];assert len(prefix)==22 and prefix.endswith(b'\\')
    # FindFirst failure clears an existing count and preserves caller storage.
    r.write(DATA,b'\x6b'*(CAPACITY+32));r.write(0x23874a4,W(7))
    before=r.read(0x231a790,20);run('native_dictionary_InitializeSearchRows',(DATA,))
    assert U(r,0x23874a4)==0 and r.read(DATA,CAPACITY+32)==b'\x6b'*(CAPACITY+32)
    assert r.read(0x231a790,20)==before
    rows.append(dict(label='row-first-find-failure-clears-count',count=0,storage_sha256=hashlib.sha256(r.read(DATA,CAPACITY+32)).hexdigest()))
    def search_initialize(expected_names,label):
        r.write(0x2387b34,W(1));r.write(0x23874a4,W(0));r.write(0x22e951c,W(0));before=r.read(0x231a790,20)
        assert run('native_dictionary_SearchInitialize')==1
        pointer=U(r,0x22e951c);assert pointer and U(r,0x23874a4)==len(expected_names)
        expected=bytearray(CAPACITY)
        for i,name in enumerate(expected_names):
            path=prefix+name+b'\0';assert len(path)<=256;expected[256*i:256*i+len(path)]=path
        actual=r.read(pointer,CAPACITY);assert actual==expected
        rows.append(dict(label=label,count=len(expected_names),storage=actual.hex()))
        run('native_runtime_free',(pointer,));r.write(0x22e951c,W(0));r.write(0x23874a4,W(0))
        assert r.read(0x231a790,20)==before
    search_initialize([], 'real-malloc23040-and-empty-FindFirst')
    r.write(TEXT,prefix[:-1]+b'\0');assert run('native_fs_mkdir',(TEXT,))==0
    names=[b'alpha-entry.edt',b'beta-entry.edt']
    for name in names+[b'ignored-file.bin']:write_file(prefix+name,b'')
    search_initialize(names,'real-malloc23040-and-two-file-iteration-close')
    for count in(2,88):
        r.write(DATA,b'\x6b'*(CAPACITY+32));r.write(0x23874a4,W(count));before=r.read(0x231a790,20)
        run('native_dictionary_InitializeSearchRows',(DATA,));expected=bytearray(b'\x6b'*(CAPACITY+32))
        for i,name in enumerate(names):
            path=prefix+name+b'\0';at=256*(count+i);expected[at:at+len(path)]=path
        actual=r.read(DATA,CAPACITY+32);assert actual==expected and U(r,0x23874a4)==count+2
        assert r.read(0x231a790,20)==before
        rows.append(dict(label='row-appends-without-reset-and-safe-capacity',initial_count=count,count=count+2,storage=actual.hex()))
    r.write(0x23874a4,W(0))
    # Exact byte values and read offsets; swap's genuine callers are aligned.
    patterns=[bytes(8),bytes([255])*8,bytes.fromhex('0102030480ff7f00'),bytes.fromhex('8000000000000001'),
        bytes.fromhex('55aa33cc0ff09669'),bytes.fromhex('ffffffff00000000'),bytes(range(8)),bytes(reversed(range(8)))]
    for pattern in patterns:
        for displacement in range(4):
            r.write(DATA,pattern+b'\xa5'*8);value=run('native_dictionary_ReadSourceBE32',(DATA+displacement,))
            assert value==int.from_bytes(pattern[displacement:displacement+4],'big')and r.read(DATA,16)==pattern+b'\xa5'*8
            value16=run('native_dictionary_ReadSourceBE16',(DATA+displacement,))
            assert value16==int.from_bytes(pattern[displacement:displacement+2],'big')and r.read(DATA,16)==pattern+b'\xa5'*8
            rows.append(dict(label='read-BE32-and-BE16-real-bytes',pattern=pattern.hex(),offset=displacement,value32=value,value16=value16))
        for displacement in(0,2):
            initial=pattern+b'\xa5'*8;r.write(DATA,initial);assert run('native_dictionary_SwapSourceBE16',(DATA+displacement,))==1
            expected=bytearray(initial);expected[displacement:displacement+2]=expected[displacement:displacement+2][::-1]
            assert r.read(DATA,16)==expected
            rows.append(dict(label='swap-BE16-real-aligned-bytes',pattern=pattern.hex(),offset=displacement,result=bytes(expected).hex()))
    # All three helpers were observed executing real entry instructions above.
    # Leave the large table loops running normally rather than single-stepping
    # thousands of repeated probe hits. Old-provider guards remain installed;
    # complete linked-image and code identities are still checked afterwards.
    for name in('native_dictionary_ReadSourceBE32','native_dictionary_ReadSourceBE16','native_dictionary_SwapSourceBE16'):
        pc=n[name];assert pc in r.positive and pc not in r.negative
        r.unown(pc);del r.positive[pc]
    # Complete, terminated matching signatures and bounded table copies.
    path=b'A:\\PARSER.EDT'
    for offset,mode,length,length2 in((0,0,0,0),(3,1,0,0),(0,0,1,3),(3,1,3,1),(0,1,2,15),(3,255,15,3),(0,1,1000,999),(3,0,999,1000)):
        image,block=header_image(offset,length,length2);write_file(path,image)
        r.write(TEXT,path+b'\0');r.write(FIRST,b'\xa5'*(END-FIRST));r.write(NAME,b'\xa5'*520);r.write(0x23874ac,W(offset))
        before=r.read(0x231a790,20);slots=r.read(FILETABLE,400)
        assert run('native_dictionary_OpenExternalSource',(TEXT,mode))==1
        actual=r.read(FIRST,END-FIRST);assert actual==expected_globals(block,offset,mode)
        assert r.read(NAME,520)==path+b'\0'+b'\xa5'*(519-len(path)) and r.read(0x238739b,1)==b'N'
        assert r.read(0x231a790,20)==before and r.read(FILETABLE,400)==slots
        rows.append(dict(label='external-real-stream-complete-safe-header',offset=offset,mode=mode,lengths=[length,length2],globals=actual.hex(),type=78))
    image,block=header_image(3,15,3);write_file(path,image)
    r.write(TEXT,path+b'\0');r.write(FIRST,b'\xa5'*(END-FIRST));r.write(NAME,b'\xa5'*520);r.write(0x23874ac,W(3));r.write(0x2387494,b'\x33')
    assert run('native_dictionary_OpenSource',(0x89abcdef,TEXT,10))==78
    assert r.read(FIRST,END-FIRST)==expected_globals(block,3,1) and r.read(0x2387494,1)==b'3'
    rows.append(dict(label='external-kind10-real-dispatch',result=78,status=51))
    # Inspect ownership before cleanup. The production routine still leaks.
    for kind in('missing-file','signature-mismatch'):
        if kind=='signature-mismatch':
            image,block=header_image(0,3,1,mismatch=True);write_file(path,image)
        for dispatch in(False,True):
            used_path=b'A:\\ABSENT.EDT'if kind=='missing-file'else path
            r.write(TEXT,used_path+b'\0');r.write(0x23874ac,W(0));r.write(0x238739b,b'\x5a');r.write(0x2387494,b'\x33')
            before=allocated(r);before_streams=streams(r);heap_before=r.read(0x231a790,20)
            result=run('native_dictionary_OpenSource',(0,TEXT,250))if dispatch else run('native_dictionary_OpenExternalSource',(TEXT,1))
            assert result==(90 if dispatch else 0xffffffff)and r.read(0x238739b,1)==b'Z'and r.read(0x2387494,1)==b'3'
            opened=streams(r)-before_streams;after=allocated(r);leaked={p:size for p,size in after.items()if p not in before}
            assert sum(size==8192 for size in leaked.values())==1
            assert len(opened)==(1 if kind=='signature-mismatch'else 0)
            rows.append(dict(label='original-failure-and-owner-leaks-preserved',kind=kind,dispatch=dispatch,result=result,
                leaked_sizes=sorted(leaked.values()),open_streams=len(opened),cached_type=90,status=51))
            for stream in opened:assert run('native_fs_fclose',(stream,))==0
            remaining={p:size for p,size in allocated(r).items()if p not in before};assert list(remaining.values())==[8192]
            for pointer in remaining:run('native_runtime_free',(pointer,))
            assert allocated(r)==before and streams(r)==before_streams and r.read(0x231a790,20)==heap_before
    baseline=r.read(0x231a790,20);owned=exhaust(g,n)
    r.write(0x2387b34,W(1));r.write(0x23874a4,W(0));r.write(0x22e951c,W(0))
    assert run('native_dictionary_SearchInitialize')==0xffffffff and U(r,0x22e951c)==0 and U(r,0x23874a4)==0
    r.write(0x238739b,b'\x5a');r.write(0x2387494,b'\x33')
    assert run('native_dictionary_OpenExternalSource',(TEXT,1))==0xffffffff
    assert run('native_dictionary_OpenSource',(0,TEXT,255))==90
    assert r.read(0x2387494,1)==b'3'
    for pointer in reversed(owned):run('native_runtime_free',(pointer,))
    assert r.read(0x231a790,20)==baseline
    rows.append(dict(label='real-malloc-failure-search-and-external-cached-type',search_result=0xffffffff,external_result=0xffffffff,dispatch_result=90))
    (out/f'data-raw-physical-events-{implementation}.json').write_text(json.dumps(g.physical_events,indent=2)+'\n',encoding='utf-8')
    (out/f'data-cases-{implementation}.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    return rows
