"""Complete original/main/moved public-image matrix with actual GUI/DC/GAL.

No VM construction, module loading or kernel result substitution.  Callers
lease exact Data1/module context and dispose the hardware after this family.
"""
import collections,hashlib,json,struct
from test_c_recovery import config
from gui_lifecycle_cases import initialize,U,W,INPUT,OUTPUT
from gui_lifecycle_natural import active_gui
IMG=INPUT+0x400;REGION=INPUT+0x100;RECT=INPUT+0x140
pixels=bytes((x+3*y+(x//5))&3 for y in range(32)for x in range(32))
packed=bytes(sum(pixels[j+k]<<(6-2*k)for k in range(4))for j in range(0,len(pixels),4))
image=bytes(8)+struct.pack('<HH',32,32)+bytes(4)+packed+bytes(16)
scenes=[
 ('sub-screen',False,'screen',6,10,8,6,3,4,0,None),
 ('sub-explicit-screen',False,'explicit-screen',12,15,10,7,1,2,0,None),
 ('sub-cached',False,'cached',6,10,8,6,3,4,0,None),
 ('sub-mapped',False,'cached',6,10,8,6,3,4,1,None),
 ('sub-clip',False,'cached',6,10,8,6,3,4,0,[(10,12,30,30)]),
 ('sub-two-clips',False,'cached',6,10,14,8,3,4,0,[(7,10,11,30),(16,10,22,30)]),
 ('sub-offscreen',False,'screen',180,10,8,6,3,4,0,None),
 ('sub-zero-width',False,'cached',6,10,0,6,3,4,0,None),
 ('sub-reversed-width',False,'cached',16,10,-8,6,3,4,0,None),
 ('full-screen-header-size',True,'screen',6,10,1,1,0,0,0,None),
 ('full-cached',True,'cached',6,10,32,32,0,0,0,None),
 ('full-clip',True,'cached',6,10,32,32,0,0,0,[(10,12,30,30)]),
]
def rects(r,dc):
    node=U(r,dc+192);out=[];seen=set()
    while node:
        assert node not in seen;seen.add(node);q=struct.unpack('<5I',r.read(node,20));out.append(tuple(q[:4]));node=q[4]
    return out

def expected(before,clips,x,y,w,h,dx,dy,bound):
    data=bytearray(before);left,right=sorted((x,x+w-1));top,bottom=sorted((y,y+h-1));w=right-left+1;h=bottom-top+1
    area=(max(left,bound[0]),max(top,bound[1]),min(right,bound[2]),min(bottom,bound[3]))
    if area[0]>area[2]or area[1]>area[3]:return bytes(data)
    for l,t,r,b in clips:
        if area[0]>r or l>area[2]or area[1]>b or t>area[3]:continue
        # The factory GAL setter stores node.right/bottom as its maxima;
        # its image path treats these bounds as inclusive (one extra edge).
        for yy in range(max(y,t,0),min(y+h,b+1,240)):
            for xx in range(max(x,l,0),min(x+w,r+1,160)):
                sx=dx+xx-x;sy=dy+yy-y;assert 0<=sx<32 and 0<=sy<32,(sx,sy)
                color=pixels[sy*32+sx];at=yy*40+xx//4;shift=(3-(xx&3))*2;data[at]=(data[at]&~(3<<shift))|(color<<shift)
    return bytes(data)

def exercise(adapters,lookup,out,spec,traces):
    implementations=[]
    for i,a in enumerate(adapters):
        trace=traces[i]
        initialize(a,lookup[i],spec,i);active_gui(a,lookup[i],i,spec,out,'images');r=a.remote;r.write(IMG,image);values=[];code_identity_witnesses=[]
        for label,full,kind,x,y,w,h,dx,dy,mapping,clip in scenes:
            handle=0 if kind=='screen'else int(spec['fixed_RAM_objects']['native_gui_screen_dc']['address'],0)if kind=='explicit-screen'else a.run(lookup[i]['native_gui_GetClientDC'],[0])[0]
            dc=handle or int(spec['fixed_RAM_objects']['native_gui_screen_dc']['address'],0)
            if mapping:
                # Valid private DC mapping data, set before the normal public call.
                a.run(lookup[i]['native_gui_SetMapMode'],[handle,1]);r.write(dc+116,W(2,3,2,2,0,0,1,1));mx,my=2*x+2,2*y+3;mw,mh=2*w,2*h
            else:mx,my,mw,mh=x,y,(32 if full else w),(32 if full else h)
            if clip and len(clip)==1:
                r.write(RECT,W(*clip[0]));a.run(lookup[i]['native_gui_SelectClipRect'],[handle,RECT])
            elif clip:
                a.run(lookup[i]['native_gui_InitClipRgn'],[REGION,int(spec['fixed_RAM_objects']['native_gui_clip_node_heap']['address'],0)])
                for j,q in enumerate(clip):
                    r.write(RECT,W(*q));a.run(lookup[i]['native_gui_SetClipRgn'if j==0 else'native_gui_AddClipRect'],[REGION,RECT])
                a.run(lookup[i]['native_gui_SelectClipRegion'],[handle,REGION]);a.run(lookup[i]['native_gui_EmptyClipRgn'],[REGION])
            else:a.run(lookup[i]['native_gui_SelectClipRect'],[handle,0])
            gc=U(r,dc+16);physical=U(r,gc+68);assert physical==0x3c2580
            base=bytes((j*37+5)&255 for j in range(9600));r.write(0x3c2580,base);r.write(0x3c0000,base)
            bounds=struct.unpack('<4I',r.read(dc+176,16));clips=rects(r,dc);start=len(trace.events)
            name='native_gui_PutImageArea'if full else'native_gui_PutSubImageArea';args=[handle,x,y,w,h,IMG]+([]if full else[dx,dy]);ret,events=a.run(lookup[i][name],[v&0xffffffff for v in args]);assert ret is None and not events
            front=r.read(0x3c2580,9600);want=expected(base,clips,mx,my,mw,mh,dx,dy,bounds)
            if front!=want:
                (out/'first-pixel-reference-difference.json').write_text(json.dumps(dict(label=label,implementation=i,actual=front.hex(),expected=want.hex(),clips=clips,bounds=bounds,mapped=[mx,my,mw,mh],source_delta=[dx,dy]),indent=2)+'\n')
                raise AssertionError(('independent packed2 reference',label,i))
            assert r.read(IMG,len(image))==image,'input image modified'
            hit=collections.Counter(v['function']for v in trace.events[start:]);assert hit[name]==1
            raw_gc=r.read(gc,88);canonical_gc=bytearray(raw_gc);witness=[]
            for offset,provider,producer in((72,'native_gui_gc_Open','initialized-Data1'),(76,'native_gui_gc_Close','initialized-Data1'),(80,'native_gui_fb2_SetPalette','GC_Open-driver20'),(84,'native_gui_fb2_GetPalette','GC_Open-driver24')):
                actual=U(r,gc+offset);original=next(int(f['start'],0)for f in spec['functions']if f['name']==provider)
                assert actual==lookup[i][provider],('exact typed GC callback',provider,offset,hex(actual))
                if offset<80:
                    slots=[row for row in spec['ROM_provider_slots']if row.get('initialized_RAM_address')and int(row['initialized_RAM_address'],0)==gc+offset]
                    assert len(slots)==1 and slots[0]['provider']==provider and int(slots[0]['original_target'],0)==original
                else:
                    source=20 if offset==80 else 24;assert actual==U(r,0x2380010+source)
                    assert struct.unpack_from('<I',config.SOURCE.read_bytes(),64+0x225271c-0x2000000+source)[0]==original
                struct.pack_into('<I',canonical_gc,offset,original);witness.append(dict(field=hex(gc+offset),provider=provider,actual=hex(actual),original=hex(original),producer=producer))
            code_identity_witnesses.append(dict(label=label,raw_GC_header=raw_gc.hex(),exact_typed_fields=witness))
            (out/('code-identity-witnesses-'+str(i)+'.json')).write_text(json.dumps(code_identity_witnesses,indent=2)+'\n')
            value=dict(label=label,front=front.hex(),shadow=r.read(0x3c0000,9600).hex(),DC=r.read(dc,212).hex(),GC_header_and_colors_exact4_callback_identities_canonicalized=canonical_gc.hex(),clip_nodes=clips,heap_metadata=r.read(0x231a790,20).hex(),return_value=ret)
            values.append(value);(out/('partial-'+str(i)+'.json')).write_text(json.dumps(values,indent=2)+'\n');print('PUBLIC_IMAGE',i,label,'PASS',flush=True)
            a.run(lookup[i]['native_gui_SelectClipRect'],[handle,0])
            if kind=='cached':a.run(lookup[i]['native_gui_ReleaseDC'],[handle])
        a.run(lookup[i]['native_gui_TerminateGUI'],[]);implementations.append(values)

    if implementations[1:]!=implementations[:1]*2:
        (out/'first-difference.json').write_text(json.dumps(dict(values=implementations),indent=2)+'\n')
        raise AssertionError('public image state/pixels differ')
    records=[];counts=collections.Counter()
    for scene,value in zip(scenes,implementations[0]):
        subject='native_gui_PutImageArea'if scene[1]else'native_gui_PutSubImageArea'
        counts[subject]+=1;records.append(dict(function=subject,label=scene[0],value=value,digest=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()))
    return records,counts
