from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from gui_pixel_raster_oracle import trace_real,word
ROWS=[('SetPixel', 33685326, 33685710, 'void', 'gdi_pixel.c'), ('SetPixelRGB', 33685710, 33686132, 'void', 'gdi_pixel.c'), ('GetPixel', 33686132, 33686464, 'unsigned', 'gdi_pixel.c'), ('GetPixelRGB', 33686464, 33686844, 'void', 'gdi_pixel.c'), ('RGB2Pixel', 33686844, 33686908, 'unsigned', 'gdi_pixel.c'), ('gal_GetFgColor', 33657514, 33657524, 'int', 'gal_color.c'), ('gal_SetFgColor', 33657524, 33657532, 'int', 'gal_color.c'), ('gal_MapColor', 33657532, 33657548, 'unsigned', 'gal_color.c'), ('gal_UnmapPixel', 33657548, 33657750, 'int', 'gal_color.c'), ('fb_MapColor', 33584984, 33585378, 'unsigned', 'gal_color.c')]
BASE=0x2740000
SIZE=0x6000
GC=BASE+0x100
DC=BASE+0x400
NODES=BASE+0x600
GAL=BASE+0x800
STATE=BASE+0xa00
WIN=BASE+0xb00
OUT=BASE+0xc00
RGB=BASE+0xd00
FB=BASE+0x1000
SHADOW=BASE+0x4000
SCREEN=0x2292a08
GLOBALS=0x2292500
GS=0x1100
GALPTR=0x22925bc
FLAG=0x22932ec
SHADOWPTR=0x226809c
WIDTH=0x23806d4
DEPTHS=[1,2,4,8,15,16,24,32]
NEW={'native_gui_'+n for n,_,_,_,_ in ROWS}
PIXEL_SLOTS=[(GC+108,'native_gui_fb2_DrawPixel'),(GC+112,'native_gui_fb2_ReadPixel'),(GC+160,'native_gui_fb_MapColor'),
 (GAL+68,'native_gui_gal_SetClipping'),(GAL+84,'native_gui_gal_GetFgColor'),(GAL+88,'native_gui_gal_SetFgColor'),
 (GAL+92,'native_gui_gal_MapColor'),(GAL+96,'native_gui_gal_UnmapPixel'),(GAL+176,'native_gui_gal_DrawPixel'),(GAL+180,'native_gui_gal_GetPixel')]

def u32(v):return v&0xffffffff

def pack(values):return b''.join(word(v)for v in values)

def ints(raw):return list(struct.unpack('<'+'I'*(len(raw)//4),raw))

def exercise(guests,lookup,original,out):
    rng=random.Random(0x9288c01);counts=collections.Counter();records=[];traces=[];invalid=[]
    def scene(depth=2,handle=DC,rects=((0,0,159,47),),fix=(),setter=True,map_present=True,poison=0x5a):
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(GS)
        def put(address,raw):
            dest,start=(arena,BASE)if BASE<=address<BASE+SIZE else(glob,GLOBALS)
            assert start<=address and address+len(raw)<=start+len(dest),(hex(address),len(raw))
            dest[address-start:address-start+len(raw)]=raw
        put(GC,pack([160,48,160,48,1,depth,40,1920,0x12345678,0,0,0,0,160,48,4,5,FB]))
        for address in [DC,SCREEN]:
            put(address,bytes(212));put(address,pack([8,0x83,1,WIN,GC]));put(address+64,pack([0,0,159,47]))
            put(address+112,pack([0,0,0,1,1,0,0,1,1]));put(address+176,pack([0,0,159,47,NODES if rects else 0,NODES+20*(len(rects)-1)if rects else 0,0,STATE,7]))
        for i,rect in enumerate(rects):put(NODES+20*i,pack([*rect,NODES+20*(i+1)if i+1<len(rects)else 0]))
        put(STATE,bytes(28)+word(7));put(WIN,pack([0x00110001]));put(WIN+36,word(0x08000000));put(WIN+184,word(0))
        put(GAL,bytes(200));put(GALPTR,word(GAL));put(FLAG,word(0));put(RGB,bytes([17,128,239,0x5a]))
        writes=[(BASE,arena),(GLOBALS,glob),(SHADOWPTR,word(SHADOW)),(WIDTH,word(160)),*fix]
        return writes,setter,map_present,poison
    def check(short,args,*,label='',trace=False,depth=2,handle=DC,rects=((0,0,159,47),),fix=(),setter=True,map_present=True,poison=0x5a,edge=None):
        name='native_gui_'+short;initial,setter,map_present,poison=scene(depth,handle,rects,fix,setter,map_present,poison)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for at,raw in initial:r.write(at,raw)
            slots=[]
            for address,symbol in PIXEL_SLOTS:
                value=lookup[index][symbol]
                if (address==GAL+88 and not setter)or(address==GC+160 and not map_present):value=0
                r.write(address,word(value));slots.append((address,symbol,value))
            r.write(STACK-512,bytes([poison])*512)
            tracked={n:lookup[index][n]for n in set(NEW)|{'native_gui_gal_SetClipping','native_gui_gc_ClipPoint','native_gui_gal_DrawPixel','native_gui_gal_GetPixel',
                'native_gui_fb2_DrawPixel','native_gui_fb2_ReadPixel','native_gui_packed2_read_pixel','native_gui_IntersectRect','native_gui_PtInRect','native_gui_internal_RefreshDCClip','native_runtime_map_divide'}}
            if trace:value,events=trace_real(g,lookup[index][name],[u32(v)for v in args],tracked)
            else:value,events=g.run(lookup[index][name],[u32(v)for v in args])
            raw=bytearray(r.read(BASE,SIZE));globals=r.read(GLOBALS,GS).hex()
            for address,symbol,expected in slots:
                actual=struct.unpack_from('<I',raw,address-BASE)[0]
                assert actual==expected,('typed callback changed',label,symbol,hex(actual),hex(expected))
                if expected:struct.pack_into('<I',raw,address-BASE,original[symbol])
            channels=ints(r.read(OUT,12))
            if edge:raw[OUT-BASE:OUT-BASE+12]=bytes(12)
            results.append({'return':value,'events':events,'arena':raw.hex(),'globals':globals,
                'read_width':r.read(WIDTH,4).hex(),'shadow_ptr':r.read(SHADOWPTR,4).hex(),'channels':channels if not edge else None})
            if edge:results[-1]['actual_channels']=channels
        if edge:
            native=results[0].pop('actual_channels');linked=results[1].pop('actual_channels');moved=results[2].pop('actual_channels')
            assert linked==moved==[0,0,0],(label,native,linked,moved)
            assert results[0]==results[1]==results[2],('unapproved difference beyond exact RGB outputs',label)
            invalid.append({'label':label,'kind':edge,'depth':depth,'stack_poison_byte':poison,'original_channels':native,
                'C_channels':linked,'different':native!=linked,'difference_scope':'exact three OUT channel words only; all remaining arena/globals/defined return/trace equal'})
            return
        if not results[0]==results[1]==results[2]:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'depth':depth,
                'fix':[(hex(a),bytes(b).hex())for a,b in fix],'results':results},indent=2)+'\n',encoding='utf-8')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if trace:traces.append({'function':name,'label':label,'actual_body_entry_order':results[0]['events']})
        if len(records)%200==0:print('GDI/RGB strict three-way PASS',len(records),flush=True)
    # Exact thresholds, full-byte color corners, random triples, all supported
    # depths, and native unsupported-depth sentinel/no-write behavior.
    triples=[(v,v,v)for v in [0,1,31,32,63,64,127,128,129,191,192,193,223,224,254,255]]
    triples += [(r,g,b)for r in [0,255]for g in [0,255]for b in [0,255]]
    triples += [tuple(rng.randrange(256)for _ in range(3))for _ in range(64)]
    for depth in [*DEPTHS,0,3,5,31,33,-1,-2147483648]:
        for i,rgb in enumerate(triples):
            check('fb_MapColor',[GC,RGB],depth=depth,fix=[(RGB,bytes(rgb))],label=f'map-{depth}-{i}')
        for i,pixel in enumerate([0,1,2,3,4,7,15,16,17,31]if depth in [2,4]else[0,1,0x12345678,0xffffffff]):
            check('gal_UnmapPixel',[GC,pixel,OUT],depth=depth,label=f'unmap-{depth}-{i}')
        check('gal_MapColor',[GC,RGB],depth=depth,label=f'gal-map-{depth}',trace=True)
        check('gal_MapColor',[GC,RGB],depth=depth,map_present=False,label=f'gal-map-null-{depth}')
    for destination in [OUT,GC+20,GC+32,GC+40,GC+68]:
        check('gal_GetFgColor',[GC,destination],label=f'foreground-alias-{destination:x}')
    for color in [0,1,0x80000000,0xffffffff]:check('gal_SetFgColor',[GC,color],label=f'foreground-set-{color:x}')
    # Public GDI methods use the default real 2bpp framebuffer path for every
    # color depth. Format conversion is the native depth-specific algorithm;
    # byte addressing remains the factory packed renderer's independent rule.
    for depth in DEPTHS:
        for handle in [0,DC,SCREEN]:
            for point in [(2,1),(0,0),(159,47),(160,1),(-1,0)]:
                x,y=point
                check('SetPixel',[handle,x,y,0xfffffffe],depth=depth,label=f'set-{depth}-{handle:x}-{point}')
                check('SetPixelRGB',[handle,x,y,0x1ff,-128,63],depth=depth,label=f'setrgb-{depth}-{handle:x}-{point}')
                check('GetPixel',[handle,x,y],depth=depth,label=f'get-{depth}-{handle:x}-{point}')
                check('GetPixelRGB',[handle,x,y,OUT,OUT+4,OUT+8],depth=depth,label=f'getrgb-{depth}-{handle:x}-{point}',trace=(handle,x,y)==(DC,2,1))
            for rgb in [(0,0,0),(255,255,255),(-1,256,511),(128,192,224)]:
                check('RGB2Pixel',[handle,*rgb],depth=depth,label=f'rgb2pixel-{depth}-{handle:x}-{rgb}',trace=handle==DC)
    for rects in [(),((0,0,1,1),),((0,0,2,2),(2,1,4,3)),((0,0,10,10),(1,1,20,20))]:
        for short,args in [('SetPixel',[DC,2,1,3]),('SetPixelRGB',[DC,2,1,255,191,64]),('GetPixel',[DC,2,1]),('GetPixelRGB',[DC,2,1,OUT,OUT+4,OUT+8])]:
            check(short,args,rects=rects,label=f'nodes-{short}-{len(rects)}',trace=True)
    for short,args in [('SetPixel',[DC,2,1,3]),('SetPixelRGB',[DC,2,1,255,191,64])]:
        check(short,args,setter=False,label='optional-foreground-setter-null',trace=True)
    for visible in [0,0x08000000]:
        for short,args in [('SetPixel',[DC,2,1,3]),('SetPixelRGB',[DC,2,1,255,191,64]),('GetPixel',[DC,2,1]),('GetPixelRGB',[DC,2,1,OUT,OUT+4,OUT+8])]:
            check(short,args,fix=[(DC+4,word(0x82)),(WIN+36,word(visible))],label=f'refresh-{short}-{visible:x}',trace=True)
    for i in range(100):
        x,y=rng.randrange(-3,165),rng.randrange(-3,53)
        mapping=[1,rng.randrange(3),rng.randrange(3),rng.choice([0,1,2,7,0xffffffff]),rng.choice([0,1,2,7,0xffffffff]),rng.randrange(3),rng.randrange(3),rng.choice([0,1,2,7]),rng.choice([0,1,2,7])]
        fix=[(DC+112,pack(mapping)),(DC+64,pack([rng.randrange(3),rng.randrange(3),160,48]))]
        for short,args in [('SetPixel',[DC,x,y,rng.getrandbits(32)]),('GetPixel',[DC,x,y]),('GetPixelRGB',[DC,x,y,OUT,OUT+4,OUT+8])]:
            check(short,args,fix=fix,label=f'mapping-{short}-{i}')
    for outputs in [[OUT,OUT,OUT],[OUT,OUT+4,OUT],[DC+4,OUT+4,OUT+8],[DC+112,OUT+4,OUT+8],[GC+32,OUT+4,OUT+8],[DC+64,OUT+4,OUT+8]]:
        check('GetPixelRGB',[DC,10,10,*outputs],label=f'channel-alias-{outputs}',trace=True)
    # Explicitly separate deterministic input-domain corrections. The exact
    # output words are recorded, rather than broadly ignoring arena memory.
    for depth in [0,3,5,33,-1]:
        for poison in [0,0x55,0xaa]:
            check('GetPixelRGB',[DC,2,1,OUT,OUT+4,OUT+8],depth=depth,poison=poison,
                label=f'unsupported-depth-old-stack-{depth}-{poison:x}',edge='unsupported color depth')
    for poison in [0,0x55,0xaa]:
        check('GetPixelRGB',[DC,10,10,OUT,OUT+4,OUT+8],depth=8,poison=poison,
            fix=[(GC,pack([8,8]))],label=f'invalid-effective-physical-old-stack-{poison:x}',edge='effective point outside physical GC; GetPixel does not write local pixel')
    for depth in DEPTHS:
        check('GetPixelRGB',[0,160,1,OUT,OUT+4,OUT+8],depth=depth,poison=0x55,rects=((0,0,160,48),),
            fix=[(SCREEN+176,pack([0,0,160,48]))],label=f'physical-right-edge-old-stack-{depth}',edge='inclusive effective endpoint160 exceeds physical last pixel159')
    return {'counts':dict(counts),'cases':records,'real_body_chains':traces,'input_domain_corrections':invalid}

