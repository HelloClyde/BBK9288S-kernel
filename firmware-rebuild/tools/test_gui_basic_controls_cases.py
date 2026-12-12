"""Full button/static procedures and tight helpers. Actual C registry,
CreateWindowEx/DestroyControl, callbacks, message/queue, clip/DC and state policy.
Typed final font/raster/GAL/resource/allocation boundaries are explicit; real C
heap and ROS semaphore4 additionally execute in constructor chains. No pixel
backend completion, physical device or NAND. Registrar additional0 is an explicit
correction: factory old-tail0 strict domain; six nonzero-tail differences retained.
"""
import collections,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
FAMILY_FUNCTIONS=('native_gui_button_register', 'native_gui_button_unregister', 'native_gui_button_CalcRects', 'native_gui_button_CalcTextRect', 'native_gui_button_DrawContent', 'native_gui_button_DrawFrame', 'native_gui_button_DrawCheck', 'native_gui_button_DrawThreeState', 'native_gui_button_DrawPressed', 'native_gui_button_InvertBox', 'native_gui_button_DrawFocus', 'native_gui_button_ClearRadioGroup', 'native_gui_button_proc', 'native_gui_static_CaptureBackground', 'native_gui_static_RestoreBackground', 'native_gui_static_register', 'native_gui_static_unregister', 'native_gui_static_proc', 'native_gui_SetBkColor', 'native_gui_SetPenColor', 'native_gui_GetSystemFont', 'native_gui_ScreenToClient', 'native_gui_SetWindowBkColor', 'native_gui_SetWindowCaption', 'native_gui_LPtoSP')
VOID_CONTRACTS=('native_gui_button_CalcRects', 'native_gui_button_CalcTextRect', 'native_gui_button_DrawContent', 'native_gui_button_DrawFrame', 'native_gui_button_DrawCheck', 'native_gui_button_DrawThreeState', 'native_gui_button_DrawPressed', 'native_gui_button_InvertBox', 'native_gui_button_DrawFocus', 'native_gui_static_RestoreBackground', 'native_gui_static_unregister', 'native_gui_ScreenToClient', 'native_gui_LPtoSP')
EXPECTED_COUNTS={'exercise':{'cases':1683,'function_calls':1683},'exercise_registration_correction':{'cases':4,'function_calls':10,'intentional_differences':6}}
EXTRA_EXERCISES=('exercise_registration_correction',)
BASE=0x2740000;SIZE=0x10000;G=0x2292500;GS=0x2000
DC=BASE+0x100;WIN=BASE+0x400;CHILD=BASE+0x600;SIB=BASE+0x800;GRAND=BASE+0xa00;PARENT=BASE+0xc00;STATE=BASE+0xe00
CARET=BASE+0x1000;ALT=BASE+0x1080;BITMAP=BASE+0x1100;GC=BASE+0x1200;GAL=BASE+0x1400;QUEUE=BASE+0x1600
RECT=BASE+0x1800;RECT2=BASE+0x1820;REGION=BASE+0x1900;PIXBUF=BASE+0x1a00;XORBUF=BASE+0x1b00;NODES=BASE+0x2000;META=BASE+0xff00
SCREEN=0x2292a08;CACHE=0x2292adc;HEAP=0x2292f00;SCREENSTATE=0x2293228;GALPTR=0x22925bc
PIXELS=0x22929c4;FONT=0x22930a0;DESKTOP=0x2293118;INSTANT=0x22932ec;DISPLAY=0x23806d0;FAKE=0x27b1000
VISIBLE=0x2293128;Z_NORMAL=0x2293210;Z_TOPMOST=0x229321c;MENU=0x22931ec;VHEAP=0x2293200;WHEAP=0x22931f0
STATES=BASE+0x3000;ZNODES=BASE+0x3400;MENUS=BASE+0x3600;SCREEN_NODES=BASE+0x4000;DESKHOOK=0x22932e4
K=0x2380500;KS=0x400;DEVICE=BASE+0x3700;CLASS=BASE+0x3900;CREATE=BASE+0x3a00;TEXT=BASE+0x3b00
DATA=BASE+0x6000;ICON=BASE+0x6400;FONTIN=BASE+0x6500
def w(x):return struct.pack('<I',x&0xffffffff)

def rect(v):return b''.join(w(x)for x in v)

def u32(r,a):return struct.unpack('<I',r.read(a,4))[0]

def _exercise_core(guests,lookup,out):
    counts=collections.Counter();records=[];rng=random.Random(928831);created_windows=[set()for _ in guests]
    def one(short,args=(),fix=(),label='',reset=True,tree=False,kind=0x12,depth=0,invalid=(),logical=(),effective=(),
            state_rects=((0,0,159,239),),input_rect=(1,2,40,50),region_rects=((0,0,40,40),),
            normal=(PARENT,),topmost=(),menus=(),version=7,dimensions=(160,240),
            hit=12,prehook=0,filter_result=1,fail_call=0,
            widget="button",style=0x48000000,status=0,image=ICON,stack_zero=False,real_heap=False,heap_bytes=0x7000,
            malloc_fail=False,calloc_fail=False,callback_mode='',backend_mode='',bits=2,bytes_per_pixel=1):
        name=short
        if reset:
            arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS));kernel=bytearray(KS);used=0
            def put(a,b):
                target,start=(arena,BASE)if BASE<=a<BASE+SIZE else(kernel,K)if K<=a<K+KS else(glob,G)
                assert start<=a and a+len(b)<=start+len(target),(hex(a),len(b));target[a-start:a-start+len(b)]=b
            def word(a,v):put(a,w(v))
            put(META,w(BASE+0x8000)+w(0));put(NODES,bytes(64*24))
            def region(at,items):
                nonlocal used
                nodes=[]
                for coords in items:
                    n=NODES+used*24;used+=1;put(n,w(2)+rect(coords)+w(0));nodes.append(n+4)
                for a,b in zip(nodes,nodes[1:]):word(a+16,b)
                bound=(min(x[0]for x in items),min(x[1]for x in items),max(x[2]for x in items),max(x[3]for x in items))if items else(0,0,0,0)
                put(at,rect(bound)+w(nodes[0]if nodes else 0)+w(nodes[-1]if nodes else 0)+w(HEAP))
            for i,window in enumerate([WIN,CHILD,SIB,GRAND,PARENT]):
                word(window,1|((kind if window==WIN else 0x11)<<16));put(window+4,rect((5,15,115,125)));put(window+20,rect((10,20,110,120)))
                word(window+36,0x08000000);word(window+40,0x40000000);word(window+60,0)
                region(window+64,invalid if window==WIN else());word(window+92,depth if window==WIN else 0)
                word(window+96,STATE);word(window+104,0);word(window+116,FAKE+i*16);word(window+184,WIN);word(window+188,0)
                word(window+192,0);word(window+196,0);word(window+200,0);word(window+204,0);word(window+208,0);word(window+212,0);word(window+216,0);word(window+220,QUEUE)
            word(WIN+184,WIN);word(WIN+188,PARENT);put(PARENT+20,rect((3,4,160,240)))
            for window,coords in [(CHILD,(20,30,50,60)),(SIB,(65,35,95,65)),(GRAND,(4,5,14,15))]:
                put(window+20,rect(coords));put(window+4,rect((coords[0]-2,coords[1]-2,coords[2]+2,coords[3]+2)))
                word(window+188,CHILD if window==GRAND else WIN)
            if tree:word(WIN+192,CHILD);word(CHILD+208,SIB);word(CHILD+192,GRAND)
            put(QUEUE,bytes(164));word(QUEUE+16,BASE+0x3c00);word(QUEUE+20,16);put(QUEUE+160,b"\xff\xff");put(RECT,rect(input_rect));put(RECT2,rect((2,3,15,17)))
            for caret in [CARET,ALT]:
                put(caret,b''.join(w(x)for x in [2,3,PIXBUF,XORBUF,0,0,0,16,4,4,1,1,WIN]))
            put(BITMAP,bytes(32));word(BITMAP+20,PIXBUF+128)
            put(PIXBUF,bytes(range(64))+bytes(64)+bytes((0xa5+i)&255 for i in range(64)));put(XORBUF,b'\xcc'*256)
            word(GALPTR,GAL);put(GAL,b''.join(w(x)for x in [GC,bytes_per_pixel,bits,160,240,4,0])+bytes(28))
            put(GC,bytes(128))
            for i in range(17):word(PIXELS+4*i,0xdeaf0000+i)
            put(DESKTOP,rect((0,0,159,239)));word(INSTANT,0)
            for dc in [SCREEN,*[CACHE+i*212 for i in range(5)],DC]:
                word(dc,8);word(dc+4,0x83 if dc==DC else 0x81 if dc==SCREEN else 0x82);word(dc+8,0);word(dc+12,WIN if dc!=SCREEN else 0);word(dc+16,GC)
                word(dc+60,1);put(dc+64,rect((4,5,104,85)));word(dc+84,FONT)
                for off,value in [(112,0),(116,0),(120,0),(124,1),(128,1),(132,0),(136,0),(140,1),(144,1)]:word(dc+off,value)
                region(dc+148,logical if dc==DC else());region(dc+176,effective if dc==DC else())
                word(dc+204,STATE);word(dc+208,0)
            region(STATE,state_rects);word(STATE+28,7);region(SCREENSTATE,state_rects);word(SCREENSTATE+28,9);word(SCREEN+204,SCREENSTATE)
            region(REGION,region_rects);put(HEAP,w(24)+w(64)+w(used)+w(NODES))
            for i,window in enumerate([WIN,CHILD,SIB,GRAND,PARENT]):
                region(STATES+i*32,state_rects);word(STATES+i*32+28,version);word(window+96,STATES+i*32)
            put(HEAP,w(24)+w(64)+w(used)+w(NODES));put(SCREEN_NODES,bytes(32*24))
            put(VHEAP,w(24)+w(32)+w(0)+w(SCREEN_NODES));put(WHEAP,w(24)+w(64)+w(used)+w(NODES))
            put(VISIBLE,rect((0,0,160,240)));word(MENU,MENUS if menus else 0)
            for i,coords in enumerate(menus):
                put(MENUS+i*64,rect(coords)+bytes(48));word(MENUS+i*64+48,MENUS+(i+1)*64 if i+1<len(menus)else 0);word(MENUS+i*64+44,MENUS+(i-1)*64 if i else 0);word(MENUS+i*64+32,WIN)
            for header,sequence,base in [(Z_NORMAL,normal,ZNODES),(Z_TOPMOST,topmost,ZNODES+128)]:
                put(header,w(len(sequence))+w(0)+w(base if sequence else 0))
                for i,window in enumerate(sequence):
                    put(base+i*8,w(window)+w(base+(i+1)*8 if i+1<len(sequence)else 0));word(window+100,base+i*8)
            put(0x2293138,bytes(164));word(0x2293138+16,BASE+0x3d00);word(0x2293138+20,16);put(0x2293138+160,b"\xff\xff")
            for address in [0x22931dc,0x22931e0,0x22931e4,0x22931e8,0x2293248,0x229324c,0x2293718]:word(address,0)
            put(0x22932f0,bytes(80));put(0x2293708,w(36)+w(64)+w(0)+w(BASE+0x5000));put(BASE+0x5000,bytes(64*36));put(0x229371c,bytes(64));word(K+0x18c,0xffffffff);put(0x2380664,b"\xff")
            put(DEVICE,w(0)+w(FAKE+0x100)+w(FAKE+0x110));put(TEXT,b"Alpha\0"+bytes(10))
            put(CLASS,w(TEXT)+w(0)+w(0)+w(0x11223344)+w(FAKE)+w(0x22334455))
            put(CREATE,bytes(60));word(CREATE,0);word(CREATE+4,0);word(CREATE+8,TEXT);word(CREATE+12,0);word(CREATE+16,0);word(CREATE+20,0);word(CREATE+24,FAKE)
            put(CREATE+28,rect((10,20,110,120)));word(CREATE+44,0x42);word(CREATE+48,0);word(CREATE+52,0)
            word(0x23806d4,160);word(0x23806d8,240);put(0x2292520,bytes(104))
            word(DESKHOOK,FAKE+0xf0 if prehook else 0);word(GAL+36,FAKE+0x90);word(GAL+40,FAKE+0xa0);word(GAL+28,FAKE+0x130);word(GAL+32,FAKE+0x140);word(GAL+44,FAKE+0x150);word(GAL+48,FAKE+0x180);word(GAL+52,FAKE+0x190);put(BASE+0x1c00,bytes(128))
            put(0x2292590,bytes(12));put(FONTIN,bytes((i*3)&255 for i in range(72)))
            put(CLASS,(b'BUTTON'if widget=='button'else b'STATIC')+bytes(10));word(CLASS+16,0);word(CLASS+20,0x12345678);word(CLASS+28,0);word(CLASS+32,1);word(CLASS+36,0)
            put(ICON,w(12)+w(10)+bytes(120));put(TEXT,b'Alpha\0'+bytes(10))
            for i,window in enumerate([WIN,CHILD,SIB,GRAND]):
                word(window,0x120001);word(window+36,style);word(window+40,0);word(window+108,0);word(window+112,DATA+i*80)
                word(window+120,TEXT);word(window+124,12+i);word(window+184,PARENT);word(window+188,PARENT);word(window+208,0);word(window+212,0);word(window+216,CLASS)
                put(DATA+i*80,bytes(80));word(DATA+i*80,status);word(DATA+i*80+4,image)
            put(WIN+4,rect((1,2,51,22)));put(WIN+20,rect((1,2,51,22)))
            word(PARENT,0x110001);word(PARENT+36,0x08000000);word(PARENT+40,0);word(PARENT+184,PARENT);word(PARENT+188,0);word(PARENT+120,TEXT);word(PARENT+192,0)
            if widget=='static'and (style&15)not in [0,1,2,11,12]:word(WIN+112,image)
            word(0x22931dc,PARENT)
            for i in range(6):word(0x22933d0+i*4,BASE+0x7000+i*512)
            put(0x22933bc,b''.join(w(i)for i in [0,1,3,7,15]));put(0x229339c,b'\xff'*31);put(BASE+0x7000,b'\xcc'*(6*512))
            for a,b in fix:
                if a!=DISPLAY:put(a,b)
            for g in guests:
                g.remote.write(BASE,arena);g.remote.write(G,glob);g.remote.write(K,kernel);g.remote.write(0x2380248,bytes(16));g.remote.write(0x226814c,w(DEVICE));g.remote.write(0,bytes(256));g.remote.write(DISPLAY,w(1))
                for a,b in fix:
                    if a==DISPLAY:g.remote.write(a,b)
        elif fix:
            for g in guests:
                for a,b in fix:g.remote.write(a,b)
        results=[]
        for implementation,g in enumerate(guests):
            r=g.remote;mutation_count=0;nested_count=0;put_count=0
            def alloc(kind,zero):
                def invoke(r,v):
                    a=list(v[6:8])if zero else[v[6]];size=a[0]*a[1]if zero else a[0]
                    bump,calls=struct.unpack('<2I',r.read(META,8));okay=not(calloc_fail if zero else malloc_fail)and (not fail_call or calls+1!=fail_call)and size<=4096 and bump+size<META
                    r.write(META+4,w(calls+1))
                    if okay:r.write(bump,bytes(size)if zero else b'\xcc'*size);r.write(META,w((bump+size+15)&~15))
                    return bump if okay else 0,{'kind':kind,'args':a,'result':bump if okay else 0}
                return invoke
            def free(r,v):return 0,{'kind':'runtime-free','args':[v[6]]}
            def nested_call(address,arguments,outer):
                v=list(outer);sp=outer[18]-512;v[6:10]=list(arguments)+[0]*(4-len(arguments));v[16]=address;v[18]=sp
                r.write(sp,w(STOP));r.setregs(v);events=[]
                while True:
                    response=r.command('c');assert response.startswith(('T05','S05')),response
                    got=r.regs()
                    if got[16]==STOP:break
                    assert got[16]in handlers,(label,hex(got[16]));value,event=handlers[got[16]](r,got);events.append(event)
                    got[4]=value&0xffffffff;got[16]=RET;r.setregs(got)
                assert got[:4]==v[:4] and got[18]==sp+4 and got[15]==0
                r.setregs(outer);return {'return':None if address in g.void_entries else got[4],'events':events}
            def callback(r,v):
                nonlocal mutation_count,nested_count
                a=list(v[6:10]);event={'kind':'window-callback','window':a[0],'message':a[1],'wp':a[2],
                    'lp':list(struct.unpack('<4i',r.read(a[3],16)))if a[3]and a[1]in(0xb0,0xb2)else a[3],
                    'paint_depth':u32(r,a[0]+92),'invalid_bound':list(struct.unpack('<4i',r.read(a[0]+64,16)))}
                if a[1]==0x26:
                    event['wp']=list(struct.unpack('<4i',r.read(a[2],16)));event['lp']=list(struct.unpack('<4i',r.read(a[3],16)));event['output_delta']=a[3]-a[2]
                if callback_mode=='desktop-reenter'and not nested_count and a[1]==0xb3:
                    nested_count+=1;event['nested_desktop']=nested_call(lookup[implementation]['native_gui_desktop_proc'],[0,0xf8,a[0],0],v)
                if callback_mode=='move' and not mutation_count and a[1]==0xb2:
                    mutation_count+=1;r.write(a[0]+20,rect((1,2,30,40)));r.write(RECT,rect((3,4,55,66)))
                if callback_mode=='unlink'and not mutation_count and a[1]==0xb0:
                    mutation_count+=1;r.write(CHILD+208,w(0));r.write(CHILD+192,w(0))
                if callback_mode=='nested'and not nested_count and a[1]==0xb0:
                    nested_count+=1;event['nested']=nested_call(lookup[implementation]['native_gui_InvalidateRect'],[WIN,RECT2,0],v)
                if a[1]==0x21 and callback_mode!='geometry':return hit,event
                if callback_mode=='geometry'and a[1]in(0x21,0x22,0x25):
                    result=nested_call(lookup[implementation]['native_gui_default_20_5f'],a,v);event['geometry']=result
                    return result['return'],event
                return 0,event
            def save(r,v):
                buffer=u32(r,v[18]+4);a=list(v[6:10])+[buffer]
                size=(v[8]*v[9]*u32(r,GAL+4))&0xffffffff;assert size<=4096,(label,size);r.write(buffer,bytes((0x30+i)&255 for i in range(size)))
                if backend_mode=='save-mutate':r.write(CARET+16,w(BITMAP));r.write(CARET+28,w(7))
                return 0,{'kind':'SaveScreenBox-backend','args':a,'paint_depth':u32(r,WIN+92),'instant':u32(r,INSTANT)}
            def put_saved(r,v):
                nonlocal put_count
                extra=list(struct.unpack('<2I',r.read(v[18]+4,8)));a=list(v[6:10])+extra;put_count+=1
                event={'kind':'PutSavedBoxOnDC-backend','args':a,'bytes':r.read(extra[1],16).hex(),'paint_depth':u32(r,WIN+92),'instant':u32(r,INSTANT)}
                if backend_mode=='put-mutate'and put_count==1:r.write(WIN+104,w(ALT));r.write(ALT+0,w(7))
                return 0,event
            def submit(r,v):return 0,{'kind':'MemToScreen-backend','args':list(v[6:10]),'instant':u32(r,INSTANT)}
            handlers={lookup[implementation]['native_runtime_malloc']:alloc('malloc-fixture',False),lookup[implementation]['native_runtime_calloc']:alloc('calloc-fixture',True),
                lookup[implementation]['native_runtime_free']:free,0x2026f1a:save,0x201dae4:put_saved,0x2007124:submit}
            def property_value(which):
                def invoke(r,v):
                    if backend_mode=='property-mutate':r.write(DESKTOP,w(23))
                    return dimensions[which]&0xffffffff,{'kind':'GAL-dimension','index':which,'GC':v[6],'return':dimensions[which]&0xffffffff}
                return invoke
            def desktop_hook(r,v):
                event={'kind':'factory-desktop-prehook','args':list(v[6:10]),'desktop':list(struct.unpack('<4i',r.read(VISIBLE,16))),
                    'screen_version':u32(r,SCREENSTATE+28)}
                if callback_mode=='nested':event['nested']=nested_call(lookup[implementation]['native_gui_internal_RebuildAllVisible'],[],v)
                return 0 if prehook==2 else 1,event
            def backend(r,v):
                actual_pc=v[16];pc=0x201ddfe if actual_pc==bitblt_target else actual_pc
                n={0x201ddfe:9,0x202d254:4,0x2037284:0,0x209716e:1}[pc]
                a=list(v[6:10])+list(struct.unpack('<'+'I'*(n-4),r.read(v[18]+4,(n-4)*4)))if n>4 else list(v[6:6+n])
                return 0,{'kind':'declared-final-backend','address':hex(pc),'args':a}
            def position(axis):
                def invoke(r,v):return (11,22)[axis],{'kind':'physical-position','axis':axis}
                return invoke
            def filter_callback(r,v):return filter_result,{'kind':'filter-callback','args':list(v[6:10]),'result':filter_result}
            from desktop_component_bitblt import component_BitBlt_endpoint,FACTORY_BITBLT
            bitblt_target=component_BitBlt_endpoint(lookup[implementation],implementation)
            handlers.update({bitblt_target:backend,0x202d254:backend,0x2037284:backend,0x209716e:backend})
            if bitblt_target!=FACTORY_BITBLT:
                def reject_old_copy(r,v):raise AssertionError('old BitBlt body bypassed its component receiver')
                handlers[FACTORY_BITBLT]=reject_old_copy
            def metric(r,v):return 5,{'kind':'resource-metric','index':v[6],'result':5}
            handlers[0x202fdec]=metric
            def bitmap_name(r,v):return TEXT,{'kind':'resource-desktop-bitmap-name','result':TEXT}
            handlers[0x2032ecc]=bitmap_name
            def gc_property(value):
                def invoke(r,v):return value,{'kind':'GAL-GC-property','args':[v[6]],'result':value}
                return invoke
            def gc_allocate(r,v):
                output=u32(r,v[18]+4);assert STACK-2048<=output<STACK,(label,'GC fifth parameter',hex(output))
                r.write(output,w(BASE+0x1c00));return 0,{'kind':'GAL-AllocateGC','args':list(v[6:10]),'fifth_pointer_written':BASE+0x1c00}
            def gc_release(r,v):return 0,{'kind':'GAL-FreeGC','args':[v[6]]}
            handlers.update({FAKE+0x130:gc_property(1),FAKE+0x140:gc_property(2),FAKE+0x150:gc_property(4),FAKE+0x180:gc_allocate,FAKE+0x190:gc_release})
            handlers.update({FAKE+0x100:position(0),FAKE+0x110:position(1),FAKE+0x120:filter_callback})
            handlers.update({FAKE+i*16:callback for i in range(5)})
            handlers.update({FAKE+0x90:property_value(0),FAKE+0xa0:property_value(1),FAKE+0xf0:desktop_hook})
            procedure='native_gui_button_proc'if widget=='button'else'native_gui_static_proc'
            for window in [WIN,CHILD,SIB,GRAND]:r.write(window+116,w(lookup[implementation][procedure]))
            r.write(CLASS+24,w(lookup[implementation][procedure]))
            if stack_zero:r.write(STACK-4096,bytes(4096))
            primitives={0x200cf54:('Draw3DControlFrame',7),0x20209c8:('Rectangle',5),0x2020bd0:('FocusRect',5),
                0x201d4dc:('FillBoxWithBitmap',6),0x202608a:('DrawIcon',6),0x202773a:('DrawTextEx',6),0x2027574:('TextOutLen',5),
                0x2022e50:('PutSubImageArea',8),0x2038a9c:('Draw3DDownFrame',6),0x2038d22:('Draw3DBorder',5),0x2038996:('Draw3DUpFrame',6),
                0x201d29a:('FillBox',5)}
            def primitive(r,v):
                nonlocal mutation_count
                kind,n=primitives[primitive_factory[v[16]]];a=list(v[6:10])+list(struct.unpack('<'+'I'*(n-4),r.read(v[18]+4,4*(n-4))))
                event={'kind':'final-'+kind,'args':a,'DC_state':r.read(a[0]or SCREEN,148).hex()}
                if kind=='DrawTextEx':
                    event['rectangle_before']=list(struct.unpack('<4i',r.read(a[3],16)));event['text']=r.read(a[1],16).hex()if a[1]else''
                    event['args']=a[:3]+['rectangle-pointer',*a[4:]]
                    if a[5]&0x400:
                        q=event['rectangle_before'];r.write(a[3],rect((q[0],q[1],q[0]+32,q[1]+12)))
                    return 12,event
                if kind=='TextOutLen':event['text']=r.read(a[3],16).hex()if a[3]else''
                if backend_mode=='mutate-status'and mutation_count==0:mutation_count+=1;r.write(DATA,w(status^4))
                if backend_mode=='nested-state'and mutation_count==0:
                    mutation_count+=1;event['nested']=nested_call(lookup[implementation]['native_gui_SendMessage'],[WIN,0xf0f3,1,0],v)
                return 0,event
            from basic_renderer_components import CONTRACTS,renderer_component_endpoint
            primitive_factory={}
            for factory in primitives:
                actual=renderer_component_endpoint(lookup[implementation],implementation,factory)if factory in CONTRACTS else factory
                assert actual not in primitive_factory,'ambiguous primitive identity'
                primitive_factory[actual]=factory
            handlers.update({actual:primitive for actual in primitive_factory})
            for actual,factory in primitive_factory.items():
                if actual!=factory:
                    def reject_old_renderer(r,v):raise AssertionError(('old renderer bypassed its component receiver',hex(v[16])))
                    handlers[factory]=reject_old_renderer
            def font_metric(which):
                def invoke(r,v):return (8,16)[which],{'kind':'font-metric-resource','axis':which,'return':(8,16)[which]}
                return invoke
            handlers.update({0x20330b6:font_metric(0),0x20330d2:font_metric(1)})
            def restore_screen(r,v):
                buffer=u32(r,v[18]+4);return 0,{'kind':'PutSavedBoxOnScreen-backend','args':list(v[6:10])+[buffer],'buffer_prefix':r.read(buffer,16).hex()}
            handlers[0x2026f8a]=restore_screen
            if real_heap:
                for malloc_name in ['native_runtime_malloc','native_runtime_calloc','native_runtime_free']:handlers.pop(lookup[implementation][malloc_name])
                if reset:
                    cb=0x2319ec4+4*12;r.write(cb,w(cb)+w(cb)+b'\x01\x01\0\0');r.write(0x2319e00,b'\0\0')
                    init_result,_=g.run(lookup[implementation]['native_heap_init'],[BASE+0x8000,BASE+0x8000+heap_bytes]);assert init_result==0
            try:value,events=g.run(lookup[implementation][name],[x&0xffffffff for x in args],handlers=handlers)
            except BaseException as error:
                (out/'CPU-exception.json').write_text(json.dumps({'function':name,'label':label,'implementation':implementation,'args':list(args),'error':repr(error)},indent=2)+'\n');raise
            # Normalize only proven callback fields, and first assert that C
            # registrations/constructors actually stored their own linked C proc.
            callback_fields=[];records_by_pointer={CLASS:widget}
            for bucket in range(26):
                node=u32(r,0x2292520+bucket*4);seen=set()
                while node:
                    assert node not in seen and len(seen)<64;seen.add(node)
                    title=r.read(node,16).split(b'\0')[0]
                    if title in [b'BUTTON',b'STATIC']:records_by_pointer[node]='button'if title==b'BUTTON'else'static'
                    node=u32(r,node+36)
            for record,control_kind in records_by_pointer.items():
                proc='native_gui_'+control_kind+'_proc';actual=u32(r,record+24);expected=lookup[implementation][proc]
                assert actual==expected,(label,'typed class callback',hex(record),hex(actual),hex(expected));callback_fields.append((record+24,lookup[0][proc]))
            if reset:created_windows[implementation].clear()
            if name=='native_gui_CreateWindowEx'and value not in [0,0xffffffff]:created_windows[implementation].add(value)
            windows=[WIN,CHILD,SIB,GRAND]+list(created_windows[implementation])+[e['result']for e in events if e.get('kind')=='calloc-fixture'and e['args']==[220,1]and e['result']]
            for window in windows:
                record=u32(r,window+216)
                if record not in records_by_pointer:continue
                proc='native_gui_'+records_by_pointer[record]+'_proc';actual=u32(r,window+116);expected=lookup[implementation][proc]
                assert actual==expected,(label,'typed control callback',hex(window),hex(actual),hex(expected));callback_fields.append((window+116,lookup[0][proc]))
            arena_after=bytearray(r.read(BASE,SIZE));glob_after=bytearray(r.read(G,GS))
            for field,original in callback_fields:
                target,start=(arena_after,BASE)if BASE<=field<BASE+SIZE else(glob_after,G);target[field-start:field-start+4]=w(original)
            results.append({'return':value,'events':events,'arena':arena_after.hex(),'globals':glob_after.hex(),'display':r.read(DISPLAY,4).hex(),'low':r.read(0,256).hex(),'kernel':r.read(K,KS).hex(),'forwarded':r.read(0x2380248,16).hex(),'heap':r.read(0x231a790,20).hex(),'errno':r.read(0x2268278,4).hex(),'sem4':r.read(0x2319ec4+48,12).hex()})
        if any(x!=results[0]for x in results[1:]):
            diffs=[]
            for i in [1,2]:
                for key,start in [('arena',BASE),('globals',G),('display',DISPLAY),('low',0),('kernel',K),('forwarded',0x2380248),('heap',0x231a790),('errno',0x2268278),('sem4',0x2319ec4+48)]:
                    a,b=map(bytes.fromhex,[results[0][key],results[i][key]])
                    diffs.extend({'implementation':i,'address':hex(start+j),'original':x,'C':b[j]}for j,x in enumerate(a)if x!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':list(args),'differences':diffs,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'return':results[0]['return'],'events':results[0]['events'],
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%50==0:print('basic controls three-way PASS',len(records),flush=True)
        return results[0]['return']
    # First pure geometry/state, then actual window message policy.
    for typ in range(16):
        for extra in [0,0x20,0x40,0x80,0x1000]:
            one('native_gui_button_CalcRects',[WIN,typ|extra,RECT,RECT2,REGION],style=0x48000000|typ|extra,label=f'calc-rects-{typ}-{extra}')
    for typ in range(12):
        for status_value in [0,1,2,4,8,15]:
            for message,wp,lp in [(0xf0f0,0,0),(0xf0f2,0,0),(0x122,0,0),(0x132,0,0),(0x21,3,4)]:
                one('native_gui_button_proc',[WIN,message,wp,lp],style=0x48000000|typ,status=status_value,label=f'button-query-{typ}-{status_value}-{message}')
            for checked in [0,1,2,3,0xffffffff]:
                one('native_gui_button_proc',[WIN,0xf0f1,checked,0],style=0x48000000|typ,status=status_value,label=f'button-setcheck-{typ}-{status_value}-{checked}')
    for message,wp,lp in [(0x60,0,0),(0x64,0,0),(0xf0f3,1,0),(0xf0f4,3,1),(0xf0f5,0,0),(0x11,43,0),(0x11,45,0)]:
        one('native_gui_button_proc',[WIN,message,wp,lp],label=f'button-state-{message}')
    for typ in range(16):
        for message in [0x21,0x122,0xf173,0xf172]:
            one('native_gui_static_proc',[WIN,message,ICON,0],widget='static',style=0x48000000|typ,label=f'static-query-{typ}-{message}')
    for typ in range(12):
        for extra in [0,0x1000,0x04000000,0x04001000]:
            for short in ['DrawFrame','DrawCheck','DrawThreeState','DrawPressed','DrawFocus']:
                one('native_gui_button_'+short,[WIN,DC,0x48000000|typ|extra,RECT,RECT2,REGION],style=0x48000000|typ|extra,status=1,label=f'button-render-{short}-{typ}-{extra}')
    for image_flags in [0,0x20,0x40,0x80,0x90]:
        for extra in [0,0x1000,0x04000000,0x2000]:
            one('native_gui_button_DrawContent',[WIN,DC,0x48000000|image_flags|extra,RECT],style=0x48000000|image_flags|extra,label=f'button-content-{image_flags}-{extra}')
    for alignment in [0,0x100,0x200,0x300,0x400,0x800,0xc00,0x500]:
        for target in [RECT2,RECT]:one('native_gui_button_CalcTextRect',[WIN,DC,2|alignment,RECT,target],label=f'button-text-geometry-{alignment}-{target}')
    for bytes_per_pixel in [1,2]:
        for bits in [0,1,2,4,8,9]:one('native_gui_button_InvertBox',[DC,1,2,5,7],bytes_per_pixel=bytes_per_pixel,bits=bits,label=f'button-invert-{bytes_per_pixel}-{bits}')
    for typ in range(12):
        for flags in [0,0x04000000]:
            for status_value in [0,1,2,4,8,15]:
                one('native_gui_button_proc',[WIN,0xb1,0,0],style=0x48000000|typ|flags,status=status_value,invalid=((0,0,50,20),),label=f'button-paint-{typ}-{flags}-{status_value}')
        for message,wp,lp in [(0x10,28,0),(0x30,0,1),(0x31,0,0),(1,0,0),(3,0,0)]:
            one('native_gui_button_proc',[WIN,message,wp,lp],style=0x48004000|typ,label=f'button-input-{typ}-{message}')
    for typ in range(16):
        for flags in [0,0x20,0x04000000,0x04000020]:
            one('native_gui_static_proc',[WIN,0xb1,0,0],widget='static',style=0x48000000|typ|flags,invalid=((0,0,50,20),),label=f'static-paint-{typ}-{flags}')
        for message,wp,lp in [(0x60,0,ICON),(0x64,0,0),(0x30,0,1),(0x31,0,0),(0x10,28,0),(1,0,0),(3,0,0),(0x131,0,FONTIN),(0x134,0,TEXT)]:
            one('native_gui_static_proc',[WIN,message,wp,lp],widget='static',style=0x48000100|typ,label=f'static-state-{typ}-{message}')
    for short,at in [('native_gui_SetBkColor',20),('native_gui_SetPenColor',48)]:
        for dc in [0,DC]:one(short,[dc,0x12345678],label=f'{short}-{dc}')
    one('native_gui_GetSystemFont',label='system-font-resource-address')
    one('native_gui_SetWindowBkColor',[WIN,0x11223344],label='set-window-color')
    for pointers in [(RECT,RECT+4),(RECT,RECT),(WIN+20,WIN+24)]:
        one('native_gui_ScreenToClient',[WIN,*pointers],label=f'screen-to-client-{pointers}')
    for mapping in [0,1]:one('native_gui_LPtoSP',[DC,RECT],[(DC+112,w(mapping))],label=f'LPtoSP-{mapping}')
    one('native_gui_SetWindowCaption',[WIN,TEXT],label='set-control-caption-real-pool')
    one('native_gui_static_CaptureBackground',[WIN],label='static-capture-buffer')
    one('native_gui_static_RestoreBackground',[WIN,PIXBUF],label='static-restore-buffer')
    for typ in [4,9]:
        fixes=[(WIN+36,w(0x48020000|typ)),(CHILD+36,w(0x48000000|typ)),(SIB+36,w(0x48000000|typ)),(WIN+208,w(CHILD)),(CHILD+212,w(WIN)),(CHILD+208,w(SIB)),(SIB+212,w(CHILD)),(DATA,w(1)),(DATA+80,w(1)),(DATA+160,w(1))]
        one('native_gui_button_ClearRadioGroup',[CHILD],fixes,label=f'radio-group-{typ}')
    one('native_gui_button_proc',[WIN,0x134,0,TEXT],label='button-set-caption-real-pool')
    one('native_gui_button_proc',[WIN,0xb1,0,0],backend_mode='nested-state',invalid=((0,0,50,20),),label='button-paint-backend-reenters-actual-state-proc')
    one('native_gui_button_register',stack_zero=True,label='register-button-real-class-chain')
    one('native_gui_button_unregister',reset=False,label='unregister-button-real-desktop-chain')
    one('native_gui_static_register',widget='static',stack_zero=True,label='register-static-real-class-chain')
    one('native_gui_static_unregister',widget='static',reset=False,label='static-unregister-native-noop')
    # Actual class callback construction and C419 constructor/destructor chain.
    for actual_heap in [False,True]:
        one('native_gui_button_register',stack_zero=True,real_heap=actual_heap,label=f'real-button-register-heap-{actual_heap}')
        one('native_gui_caption_pool_init',reset=False,real_heap=actual_heap,label=f'real-button-caption-pool-{actual_heap}')
        created=one('native_gui_CreateWindowEx',[0x2099330,TEXT,0x08000003,0,12,1,2,50,20,PARENT,0],reset=False,real_heap=actual_heap,label=f'real-button-create-{actual_heap}')
        assert created not in [0,0xffffffff]
        one('native_gui_SendMessage',[created,0xf0f1,1,0],reset=False,real_heap=actual_heap,label=f'real-button-dispatch-check-{actual_heap}')
        one('native_gui_SetFocus',[created],reset=False,real_heap=actual_heap,label=f'real-button-focus-{actual_heap}')
        one('native_gui_SendMessage',[created,1,0,0],reset=False,real_heap=actual_heap,label=f'real-button-mousedown-{actual_heap}')
        one('native_gui_SendMessage',[created,2,0,(25<<16)|20],reset=False,real_heap=actual_heap,label=f'real-button-mouseup-{actual_heap}')
        one('native_gui_SendMessage',[created,0x10,28,0],reset=False,real_heap=actual_heap,label=f'real-button-key-click-{actual_heap}')
        one('native_gui_DestroyControl',[created],reset=False,real_heap=actual_heap,label=f'real-button-destroy-{actual_heap}')
        one('native_gui_static_register',widget='static',stack_zero=True,real_heap=actual_heap,label=f'real-static-register-heap-{actual_heap}')
        one('native_gui_caption_pool_init',widget='static',reset=False,real_heap=actual_heap,label=f'real-static-caption-pool-{actual_heap}')
        created=one('native_gui_CreateWindowEx',[0x2099a64,TEXT,0x08000100,0,14,1,2,50,20,PARENT,0],widget='static',reset=False,real_heap=actual_heap,label=f'real-static-create-{actual_heap}')
        assert created not in [0,0xffffffff]
        one('native_gui_SetFocus',[created],widget='static',reset=False,real_heap=actual_heap,label=f'real-static-focus-{actual_heap}')
        one('native_gui_SendMessage',[created,0x134,0,TEXT],widget='static',reset=False,real_heap=actual_heap,label=f'real-static-settext-{actual_heap}')
        one('native_gui_SendMessage',[created,0x131,0,FONTIN],widget='static',reset=False,real_heap=actual_heap,label=f'real-static-setfont-{actual_heap}')
        one('native_gui_DestroyControl',[created],widget='static',reset=False,real_heap=actual_heap,label=f'real-static-destroy-{actual_heap}')
    # Allocation errors and original early-exit/leak ordering remain observable.
    for image_style in [0,0x40,0x80,0x90]:
        for value in [0,ICON]:
            result=one('native_gui_button_proc',[WIN,0x60,0,value],style=0x48000000|image_style,label=f'button-create-image-{image_style}-{value}')
            assert result==(0xffffffff if image_style and not value else 0)
    assert one('native_gui_button_proc',[WIN,0x60,0,0],calloc_fail=True,label='button-create-state-allocation-failure')==0xfffffffe
    assert one('native_gui_static_proc',[WIN,0x60,0,0],widget='static',malloc_fail=True,label='static-create-font-allocation-failure')==0xfffffffe
    assert one('native_gui_static_CaptureBackground',[WIN],malloc_fail=True,label='static-background-allocation-failure')==0
    one('native_gui_button_InvertBox',[DC,1,2,5,7],malloc_fail=True,label='button-invert-allocation-failure')
    assert one('native_gui_button_proc',[WIN,0x60,0,0],real_heap=True,heap_bytes=16,label='actual-C-heap-button-state-OOM')==0xfffffffe
    assert one('native_gui_static_proc',[WIN,0x60,0,0],widget='static',real_heap=True,heap_bytes=16,label='actual-C-heap-static-font-OOM')==0xfffffffe
    one('native_gui_button_register',stack_zero=True,real_heap=True,heap_bytes=128,label='actual-C-heap-constructor-OOM-register')
    assert one('native_gui_CreateWindowEx',[0x2099330,TEXT,0,0,12,1,2,50,20,PARENT,0],reset=False,real_heap=True,label='actual-C-heap-control-object-OOM')==0xffffffff
    for pointers in [(RECT,RECT,RECT),(RECT,RECT2,RECT),(WIN+20,RECT2,REGION),(RECT,WIN+20,REGION)]:
        for typ in [0,2,9]:one('native_gui_button_CalcRects',[WIN,typ,*pointers],label=f'button-rect-output-alias-{typ}-{pointers}')
    for icon_width,icon_height in [(12,10),(0x80000000,10),(12,0x80000000),(0x7fffffff,0x7fffffff)]:
        one('native_gui_button_DrawContent',[WIN,DC,0x48000090,RECT],[(WIN+20,rect((1,2,151,82))),(ICON,w(icon_width)+w(icon_height))],style=0x48000090,label=f'button-icon-text-layout-{icon_width}-{icon_height}')
    for typ in [0,3,9,11]:
        for coords in [(20,25),(159,239)]:
            for message in [2,4]:one('native_gui_button_proc',[WIN,message,0,(coords[1]<<16)|coords[0]],[(0x22931e0,w(WIN))],style=0x48000000|typ,status=12,label=f'button-captured-{typ}-{message}-{coords}')
    for typ in [0,1,2,11,12]:
        one('native_gui_static_proc',[WIN,0xb0,0,0],widget='static',style=0x48000020|typ,label=f'static-transparent-restore-{typ}')
        one('native_gui_static_proc',[WIN,0xb0,0,0],[(0x2292595,b'\x01')],widget='static',style=0x48000020|typ,label=f'static-transparent-capture-{typ}')
    return {'per_function':dict(counts),'cases':records}
def exercise(guests,lookup,out,only=None):
    result=_exercise_core(guests,lookup,out)
    assert len(result['cases'])==sum(result['per_function'].values())==1683
    result.update({'result':'PASS','case_count':1683,'function_calls':1683,'intentional_differences':[]})
    return result

def exercise_registration_correction(guests,lookup,out,only=None):
    record=0x2746800;records=[];intentional=[]
    for g in guests:g.remote.write(RET,bytes.fromhex('4006'))
    for widget in ['button','static']:
            for tail,oom in [(0,False),(0xa5a5a5a5,False),(0x13579bdf,False),(0xffffffff,False),(0xa5a5a5a5,True)]:
                results=[];raw_inputs=[]
                for i,g in enumerate(guests):
                    r=g.remote;r.write(0x2292500,bytes(0x2000));r.write(0x2292f68+33*4,w(0x11223344));r.write(record,b'\xcc'*40)
                    r.write(STACK-4096,b'\xa5'*4096);r.write(STACK-8,w(tail));r.write(STACK,w(STOP))
                    target=lookup[i]['native_gui_class_register'];malloc=lookup[i]['native_runtime_malloc'];entry=lookup[i]['native_gui_'+widget+'_register']
                    for pc in [target,malloc]:assert r.command(f'Z0,{pc:x},2')=='OK'
                    v=[0x13579bdf^k*0x01010101 for k in range(21)];v[15]=0;v[16]=entry;v[17]=0;v[18]=STACK;r.setregs(v)
                    inputs=[];events=[];active={target,malloc}
                    while True:
                        response=r.command('c');assert response.startswith(('T05','S05')),response
                        got=r.regs();pc=got[16]
                        if pc==STOP:break
                        if pc==target:
                            inputs.append({'entry':hex(pc),'class_info':list(struct.unpack('<6I',r.read(got[6],24)))})
                            assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc)
                            continue # execute actual native/C register body
                        assert pc==malloc and got[6]==40,(widget,hex(pc),got[6])
                        events.append({'kind':'allocation-boundary','bytes':40,'result':0 if oom else record})
                        got[4]=0 if oom else record;got[16]=RET;r.setregs(got)
                    for pc in active:assert r.command(f'z0,{pc:x},2')=='OK'
                    assert len(inputs)==1 and got[:4]==v[:4]and got[15]==0 and got[18]==STACK+4
                    info=inputs[0]['class_info'];proc=lookup[i]['native_gui_'+widget+'_proc']
                    assert info[2:5]==[0,0x11223344,proc]
                    assert info[5]==(tail if i==0 else 0)
                    memory=bytearray(r.read(record,40));bucket=ord(widget[0].upper())-65;root=r.read(0x2292520+bucket*4,4)
                    if not oom:
                        assert struct.unpack_from('<I',memory,24)[0]==proc
                        assert struct.unpack_from('<I',memory,28)[0]==info[5]
                        struct.pack_into('<I',memory,24,lookup[0]['native_gui_'+widget+'_proc'])
                    results.append({'return':got[4],'record':memory.hex(),'bucket':root.hex(),'events':events})
                    raw_inputs.append(inputs[0])
                row={'widget':widget,'factory_tail':hex(tail),'allocation_failure':oom,'inputs_per_implementation':raw_inputs,'results':results}
                assert results[1]==results[2]
                if tail and not oom:
                    x,y=bytes.fromhex(results[0]['record']),bytes.fromhex(results[1]['record']);diff=[k for k in range(40)if x[k]!=y[k]]
                    assert diff==[28,29,30,31] and {k:v for k,v in results[0].items()if k!='record'}=={k:v for k,v in results[1].items()if k!='record'}
                    row['exact_intentional_difference_offsets']=diff;intentional.append(row)
                else:assert results[0]==results[1];records.append(row)

    cases=[]
    for row in records:
        fn='native_gui_'+row['widget']+'_register';cases.append({**row,'function':fn,'label':fn+' old-tail '+row['factory_tail']+' allocation-failure '+str(row['allocation_failure']),
            'digest':hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()})
    return {'result':'NARROW_EQUALITY_PASSED_WITH_INTENTIONAL_DIFFERENCES','cases':cases,'case_count':4,'function_calls':10,
        'per_function':{'native_gui_button_register':5,'native_gui_static_register':5},'intentional_differences':intentional,
        'scope':'Real register body; allocation boundary only. Strict original additional tail0; nonzero-tail differences exactly record+28, mask4 unconsumed.'}
