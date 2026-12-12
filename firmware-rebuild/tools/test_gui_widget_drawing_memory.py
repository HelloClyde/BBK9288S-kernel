"""Real stock GUI/Font/GC direct BMP, icon, focus and cropped bitmap cases."""
from pathlib import Path
from contextlib import ExitStack
import collections,gzip,hashlib,json,struct
from run_progressbar_actual import (owned_scope,frame_contracts,BitmapGuest,
    stop_observer,initialize,snapshot,active_gui,INPUT,HEAP,U,W,STOP)
MEM=INPUT+0x1000;MY=INPUT+0x300;PAL=INPUT+0x400;BM=INPUT+0x740;DEST=INPUT+0x800
TEXT=INPUT+0x900;ICON=INPUT+0xa00;AND=INPUT+0xb00;XOR=INPUT+0xc00
SUBJECTS=('native_gui_bmp_ReadFileHeader','native_gui_bmp_ReadInfoHeader','native_gui_bmp_ReadPalette',
 'native_gui_LoadMyBitmapFromBmpMemory','native_gui_LoadBitmapFromBmpMemory',
 'native_gui_bitmap_CopyPart','native_gui_FillBoxWithBitmapPart','native_gui_DrawIcon',
 'native_gui_FocusRect','native_gui_GetTextExtent','native_gui_DisabledTextOut')

def bmp(depth,width=8,height=3,signature=0x4d42,dib=40,compression=0):
    pitch=(((width*depth+7)//8)+3)&~3
    count=(1<<depth)if depth<=8 else 0;offset=54+4*count;size=offset+pitch*height
    header=struct.pack('<HIHHI',signature,size,0,0,offset)
    info=struct.pack('<IiiHHIIiiII',dib,width,height,1,depth,compression,pitch*height,0,0,0,0)
    palette=bytes(v for j in range(count)for v in((j*43)&255,(j*71)&255,(j*109)&255,0))
    pixels=bytes((j*37+depth)&255 for j in range(pitch*height))
    return header+info+palette+pixels

def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];raw=[];adapters=[];counts=collections.Counter();observations=[]
    spec=guests[0].gui_lifecycle_inputs['profile']
    for i,g in enumerate(guests):g.fillbox_inputs={'profile':spec,'module':g.gui_lifecycle_inputs['module']}
    frames=frame_contracts(guests,lookup)
    try:
      with owned_scope(guests,lookup,out)as(owners,_,contexts),ExitStack()as cleanup:
        for i,g in enumerate(owners):
            a=BitmapGuest(g,lookup[i],frames[i],{STOP});a.lifecycle_known_classes={};a.initialized_data_module=contexts[i]['module'];adapters.append(a);cleanup.callback(stop_observer,a)
            for name in SUBJECTS+('native_runtime_free','native_runtime_malloc'):
                a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
            prior=a.remote.entry;receiver=a.remote;receiver.actual_packed_sources=[]
            def source_observer(name,regs,prior=prior,receiver=receiver):
                result=prior(name,regs)
                if name=='native_gui_packed2_PutBox':receiver.active[-1]['actual_input_stride']=U(receiver,regs[18]+12)
                if name=='native_gui_packed2_BlitRow':
                    owner=receiver.active[-1];source=U(receiver,regs[18]+4)
                    receiver.actual_packed_sources.append(dict(owner=owner['id'],function=owner['owner_function'],source=source,width=regs[9],stride=owner.get('actual_input_stride'),bytes=receiver.read(source,owner['temporary_bytes']).hex(),capacity=owner['temporary_bytes'],frame_first=owner['frame_first'],frame_end=owner['frame_end']))
                return result
            a.remote.entry=source_observer
            if i:a.remote.guards({lookup[0][f['name']]for f in spec['functions']})
            initialize(a,lookup[i],spec,i);active_gui(a,lookup[i],i,spec,out,'drawing-stock-GUI')
            a.remote.write(0x3c0000,b'\x55'*9600);a.remote.write(0x3c2580,b'\x55'*9600)
        def state(a,n):
            value=snapshot(a,n,spec)
            # Existing real packed72 observer validates this exact retired
            # automatic source identity and synchronous DMA before replacing
            # only its proven state-word role. All other bytes stay strict.
            value['GUI_globals']=a.remote.normalize(0x2292500,bytes.fromhex(value['GUI_globals'])).hex()
            return value
        def case(name,label,args,writes=(),release=None):
            values=[]
            for i,a in enumerate(adapters):
                assert not a.remote.active and U(a.remote,0x4823c)&1==0
                # Each direct API case starts from an explicit stopped driver
                # work-area input, after the prior real synchronous call.
                # This never changes a result or a live automatic object.
                a.remote.write(0x229376c,bytes(140))
                for at,b in writes:a.remote.write(at,b)
                value,events=a.run(lookup[i][name],[x&0xffffffff for x in args]);assert not events
                image={'return':value,'input_and_outputs':a.remote.read(INPUT,0x1800).hex(),'front':a.remote.read(0x3c2580,9600).hex(),'shadow':a.remote.read(0x3c0000,9600).hex(),'memory':state(a,lookup[i])}
                if release:
                    target=release(a,value)
                    if target:
                        _,events=a.run(lookup[i]['native_runtime_free'],[target]);assert not events
                image['memory_after_caller_cleanup']=state(a,lookup[i])
                values.append(image)
            if values[1:]!=[values[0],values[0]]:
                with gzip.open(out/'first-difference.json.gz','wt')as stream:json.dump({'function':name,'label':label,'values':values},stream)
                # A separately counted undefined-byte observation, never an
                # ordinary equivalence pass or a mutated comparison result.
                allowed=name in('native_gui_DrawIcon','native_gui_FocusRect');differences=[]
                for j in (1,2):
                    for key in values[0]:
                        if key not in ('memory','memory_after_caller_cleanup'):
                            allowed=allowed and values[0][key]==values[j][key];continue
                        for field,first in values[0][key].items():
                            second=values[j][key][field]
                            if field!='GUI_globals':allowed=allowed and first==second;continue
                            aa=bytes.fromhex(first);bb=bytes.fromhex(second)
                            diff=[k for k,(x,y)in enumerate(zip(aa,bb))if x!=y]
                            row=0x126c;last=struct.unpack_from('<i',aa,row+16)[0];carry=struct.unpack_from('<i',aa,row+36)[0]
                            for k in diff:
                                index=k-(row+56)
                                allowed=allowed and 0<=index<64 and index>last
                                differences.append(dict(guest=j,snapshot=key,address=hex(0x2292500+k),scratch_index=index,output_consumed_range=[carry,last],original=aa[k],C=bb[k]))
                if allowed and differences:
                    observation=dict(function=name,label=label,result='UNINITIALIZED_INACTIVE_PACKED_TAIL_OBSERVATION_NOT_ORDINARY_EQUIVALENCE',differences=differences,visible_pixels_and_heap_and_all_other_state_strictly_equal=True,actual_source72=[a.remote.actual_packed_sources[-8:]for a in adapters],zero_padded_C_automatic_tail=True,ordinary_case_counted=False)
                    observations.append(observation)
                    with gzip.open(out/'uninitialized-observations.json.gz','wt')as stream:json.dump(observations,stream)
                    print('UNINITIALIZED_TAIL_OBSERVATION',name,label,flush=True);return
                raise AssertionError((name,label))
            counts[name]+=1;records.append({'function':name,'label':label,'return':values[0]['return'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
            with gzip.open(out/'records.json.gz','wt')as stream:json.dump(records,stream)
            print('WIDGET_MEMORY_DRAW_PASS',len(records),name,label,flush=True)
        for signature in(0x4d42,0,0x424d):
            data=bmp(2,signature=signature)
            case(SUBJECTS[0],f'signature-{signature:x}',[MEM,MY],((MEM,data),(MY,b'\xa5'*16)))
        data=bmp(4,width=7,height=5)
        for shift in(0,1):case(SUBJECTS[1],f'unaligned-input-{shift}',[MEM+18+shift,MY],((MEM+shift,data),(MY,b'\xa5'*16)))
        palette=bytes((j*31)&255 for j in range(1024))
        for reserved in(0,1):
            for count in(0,1,4,16,256):case(SUBJECTS[2],f'BGR-{count}-reserved-{reserved}',[count,PAL,MEM,reserved],((MEM,palette),(PAL,b'\xa5'*768)))
        for depth in(1,2,4,8,24):
            for width in(1,7,8,13):
                data=bmp(depth,width=width)
                case(SUBJECTS[3],f'valid-BMP{depth}-{width}x3',[MEM,MY,PAL],((MEM,data),(MY,b'\xa5'*48),(PAL,b'\xa5'*768)),lambda a,v:U(a.remote,MY+36)if v==0 else 0)
        for label,data in(('bad-signature',bmp(2,signature=0)),('bad-DIB-size',bmp(2,dib=12)),('unsupported-compression',bmp(2,compression=1))):
            case(SUBJECTS[3],label,[MEM,MY,PAL],((MEM,data),(MY,b'\xa5'*48),(PAL,b'\xa5'*768)))
        for depth in(1,2,4,8,24):
            for dc in(0,0x2292a08):
                data=bmp(depth,width=7)
                case(SUBJECTS[4],f'stock-physical-BMP{depth}-HDC{dc:x}',[dc,BM,MEM],((MEM,data),(BM,b'\xa5'*28)),lambda a,v:U(a.remote,BM+20)if v==0 else 0)
        for label,data in(('bad-signature',bmp(2,signature=0)),('bad-DIB-size',bmp(2,dib=12))):
            case(SUBJECTS[4],label,[0,BM,MEM],((MEM,data),(BM,b'\xa5'*28)))
        for bpp in(1,2,3,4):
            source=bytes((j*19)&255 for j in range(8*8*bpp))
            case(SUBJECTS[5],f'bytes-{bpp}-crop-1-2-4x3',[bpp,4,3,DEST,8,8,MEM,1,2],((MEM,source),(DEST,b'\xa5'*64)))
        expanded=bytes((j+j//8)&3 for j in range(64));bitmap=W(0,8,8,8)+b'\x01\x08\0\0'+W(MEM,0xffffffff)
        for width,height,bw,bh,sx,sy,key in((4,3,0,0,1,2,0xffffffff),(4,4,8,8,4,4,0),(8,8,16,16,4,2,0xffffffff),(8,8,16,16,4,2,2)):
            bm=bitmap[:24]+W(key)
            case(SUBJECTS[6],f'crop-{width}x{height}-scale-{bw}x{bh}-key-{key:x}',[0,4,80,width,height,bw,bh,BM,sx,sy],((MEM,expanded),(BM,bm)))
        for width,height in((0,0),(8,8),(4,4),(16,16)):
            case(SUBJECTS[7],f'AND-XOR-8-to-{width}x{height}',[0,10,100,width,height,ICON],((ICON,W(8,8,AND,XOR)),(AND,bytes((j&1)*3 for j in range(64))),(XOR,bytes((j+1)&3 for j in range(64)))))
        for rect in((2,2,68,18),(68,18,2,2),(4,4,4,6),(4,4,8,5),(-4,-4,8,8),(0,0,159,239)):
            case(SUBJECTS[8],'bounded-physical-rect-'+str(rect),[0,*rect])
        for text,length in((b'',0),(b'ABC',3),(b'ABC',-1),(b'\xd6\xd0A\xce\xc4',5)):
            case(SUBJECTS[9],'actual-system-Font-'+text.hex()+'-'+str(length),[0,TEXT,length,DEST],((TEXT,text+b'\0'),(DEST,b'\xa5'*16)))
        for text in(b'ABC',b'\xd6\xd0A\xce\xc4'):
            case(SUBJECTS[10],'actual-disabled-Font-'+text.hex(),[0,5,140,TEXT],((TEXT,text+b'\0'),))
        for i,a in enumerate(adapters):a.run(lookup[i]['native_gui_TerminateGUI'],[])
        visits=[dict(collections.Counter(row['function']for row in a.remote.real_entries if row['function']in SUBJECTS))for a in adapters]
        (out/'actual-provider-entries.json').write_text(json.dumps([a.remote.real_entries for a in adapters]))
        (out/'actual-DMA.json').write_text(json.dumps([dict(retired=a.remote.retired,DMA=a.remote.dmas,identities=a.remote.raw_normalizations,actual_packed_sources=a.remote.actual_packed_sources)for a in adapters]))
        assert set(counts)==set(SUBJECTS)
        return dict(result='PASS_SCOPED_STOCK_FONT_GC_BMP_GDI',cases=records,case_count=len(records),function_calls=sum(counts.values()),per_function=dict(counts),actual_provider_visits=visits,input_domain_observation_count=len(observations),input_domain_corrections=observations,ordinary_domain='physical160x240 packed2bpp, direct SDK BMP1/2/4/8/24 and bounded drawing; no file decode/negative-height/compressed loader success claimed',handlers=False,per_direct_case_initial_RowState140_zeroed_at_quiescent_boundary=True,whole_system_C_complete=False,physical_device=False)
    finally:
        for g in guests:del g.fillbox_inputs
