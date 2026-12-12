"""Desktop/window-manager family: real C dispatch, queues, z-order, hosted
chains, geometry/regions/DC, timers and class services. Allocation/application
callbacks/GAL/final rendering, menu receiver, metrics/name/quit are explicit
fixtures. Class names <=14 bytes are the deterministic factory equality domain.
No physical device, NAND or GUI. The desktop prehook never substitutes its body.
"""
import collections,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
FAMILY_FUNCTIONS=('native_gui_desk_SetCapture', 'native_gui_desk_ScreenRectToClient', 'native_gui_desk_ScreenRectToOuter', 'native_gui_desk_ClientRectToScreen', 'native_gui_desk_ClientBoundsToScreen', 'native_gui_desk_InitZList', 'native_gui_desk_OccludeNormal', 'native_gui_desk_OccludeTopmost', 'native_gui_desk_InsertNormal', 'native_gui_desk_InsertTopmost', 'native_gui_desk_NormalAbove', 'native_gui_desk_IsFront', 'native_gui_desk_Activate', 'native_gui_desk_Show', 'native_gui_desk_HostedAppend', 'native_gui_desk_HostedRemove', 'native_gui_desk_InitVisible', 'native_gui_desk_InitInvalid', 'native_gui_desk_ListPush', 'native_gui_desk_ListRemove', 'native_gui_desk_RootHostedAppend', 'native_gui_desk_AttachMain', 'native_gui_desk_InvalidateCovered', 'native_gui_desk_InvalidateNormalCovered', 'native_gui_desk_InvalidateTopmostCovered', 'native_gui_desk_MoveToFront', 'native_gui_desk_SetAncestorFocus', 'native_gui_desk_Raise', 'native_gui_desk_RebuildLower', 'native_gui_desk_RebuildNormal', 'native_gui_desk_HideNormal', 'native_gui_desk_HideTopmost', 'native_gui_desk_FallbackActive', 'native_gui_desk_NextEnabledMain', 'native_gui_desk_Hide', 'native_gui_desk_RootHostedRemove', 'native_gui_desk_DetachMain', 'native_gui_desk_OccludeMenu', 'native_gui_desk_PushMenu', 'native_gui_desk_PopMenu', 'native_gui_desk_CloseMenu', 'native_gui_desk_RedrawRects', 'native_gui_desk_RedrawWindow', 'native_gui_desk_ScrollClient', 'native_gui_desk_MoveMain', 'native_gui_desk_InitFilters', 'native_gui_desk_FindInputFilter', 'native_gui_desk_SetPreprocessor', 'native_gui_desk_RegisterFilter', 'native_gui_desk_RegisterInputFilter', 'native_gui_desk_UnregisterFilter', 'native_gui_desk_NotifyFilters', 'native_gui_desk_InputFilter', 'native_gui_desk_WindowAt', 'native_gui_desk_CheckQuit', 'native_gui_desk_Keyboard', 'native_gui_desk_Mouse', 'native_gui_desk_Manager', 'native_gui_desk_PostBroadcast', 'native_gui_desk_AttachChild', 'native_gui_desk_DetachChild', 'native_gui_desk_Pin', 'native_gui_desk_Unpin', 'native_gui_desk_PinnedDialog', 'native_gui_desk_PinnedAction', 'native_gui_desktop_proc', 'native_gui_desk_FirstVisible', 'native_gui_desk_AdvanceTimers', 'native_gui_desk_SetTimer', 'native_gui_desk_KillTimer', 'native_gui_desk_IsTimerInstalled', 'native_gui_desk_ResetTimer', 'native_gui_GetTickCount', 'native_gui_desk_IsExcluded', 'native_gui_UnloadBitmap', 'native_gui_desk_OffsetSiblings', 'native_gui_desk_InitBackground')
VOID_CONTRACTS=('native_gui_desk_ScreenRectToClient', 'native_gui_desk_ScreenRectToOuter', 'native_gui_desk_ClientRectToScreen', 'native_gui_desk_ClientBoundsToScreen', 'native_gui_desk_InitZList', 'native_gui_desk_OccludeNormal', 'native_gui_desk_OccludeTopmost', 'native_gui_desk_InsertNormal', 'native_gui_desk_InsertTopmost', 'native_gui_desk_HostedAppend', 'native_gui_desk_HostedRemove', 'native_gui_desk_InitVisible', 'native_gui_desk_InitInvalid', 'native_gui_desk_ListPush', 'native_gui_desk_ListRemove', 'native_gui_desk_RootHostedAppend', 'native_gui_desk_InvalidateNormalCovered', 'native_gui_desk_InvalidateTopmostCovered', 'native_gui_desk_MoveToFront', 'native_gui_desk_SetAncestorFocus', 'native_gui_desk_RebuildLower', 'native_gui_desk_RebuildNormal', 'native_gui_desk_RootHostedRemove', 'native_gui_desk_OccludeMenu', 'native_gui_desk_MoveMain', 'native_gui_desk_InitFilters', 'native_gui_desk_NotifyFilters', 'native_gui_desk_AdvanceTimers', 'native_gui_UnloadBitmap', 'native_gui_desk_OffsetSiblings', 'native_gui_desk_InitBackground')
EXPECTED_COUNTS={'exercise':{'cases':388,'function_calls':388}}
EXTRA_EXERCISES=()
BASE=0x2740000;SIZE=0x10000;G=0x2292500;GS=0x2000
DC=BASE+0x100;WIN=BASE+0x400;CHILD=BASE+0x600;SIB=BASE+0x800;GRAND=BASE+0xa00;PARENT=BASE+0xc00;STATE=BASE+0xe00
CARET=BASE+0x1000;ALT=BASE+0x1080;BITMAP=BASE+0x1100;GC=BASE+0x1200;GAL=BASE+0x1400;QUEUE=BASE+0x1600
RECT=BASE+0x1800;RECT2=BASE+0x1820;REGION=BASE+0x1900;PIXBUF=BASE+0x1a00;XORBUF=BASE+0x1b00;NODES=BASE+0x2000;META=BASE+0xff00
SCREEN=0x2292a08;CACHE=0x2292adc;HEAP=0x2292f00;SCREENSTATE=0x2293228;GALPTR=0x22925bc
PIXELS=0x22929c4;FONT=0x22930a0;DESKTOP=0x2293118;INSTANT=0x22932ec;DISPLAY=0x23806d0;FAKE=0x27b1000
VISIBLE=0x2293128;Z_NORMAL=0x2293210;Z_TOPMOST=0x229321c;MENU=0x22931ec;VHEAP=0x2293200;WHEAP=0x22931f0
STATES=BASE+0x3000;ZNODES=BASE+0x3400;MENUS=BASE+0x3600;SCREEN_NODES=BASE+0x4000;DESKHOOK=0x22932e4
K=0x2380500;KS=0x400;DEVICE=BASE+0x3700;CLASS=BASE+0x3900;CREATE=BASE+0x3a00;TEXT=BASE+0x3b00
def w(x):return struct.pack('<I',x&0xffffffff)

def rect(v):return b''.join(w(x)for x in v)

def u32(r,a):return struct.unpack('<I',r.read(a,4))[0]

def _exercise_core(guests,lookup,out):
    from desktop_component_bitblt import component_BitBlt_endpoint,FACTORY_BITBLT,SIGNATURE
    bitblt_targets=[component_BitBlt_endpoint(table,i)for i,table in enumerate(lookup)]
    (out/'BitBlt-component-boundaries.json').write_text(json.dumps({
        'factory_interface':hex(FACTORY_BITBLT),'actual_fixture_endpoints':[hex(a)for a in bitblt_targets],
        'source_signature':SIGNATURE,'receiver_scope':'Explicit component result fixture, not actual BitBlt execution',
        'actual_BitBlt_pixels_are_verified_in_separate_GUI_move_bitblt_family':True,
        'fixture_event_address_is_exact_factory_interface_identity':True},indent=2)+'\n')
    counts=collections.Counter();records=[];rng=random.Random(928831)
    def one(short,args=(),fix=(),label='',reset=True,tree=False,kind=0x11,depth=0,invalid=(),logical=(),effective=(),
            state_rects=((0,0,159,239),),input_rect=(1,2,40,50),region_rects=((0,0,40,40),),
            normal=(WIN,CHILD),topmost=(SIB,),menus=(),version=7,dimensions=(160,240),
            hit=12,prehook=0,filter_result=1,fail_call=0,
            malloc_fail=False,calloc_fail=False,callback_mode='',backend_mode='',bits=2,bytes_per_pixel=1):
        name=short if short.startswith('native_')else'native_gui_desk_'+short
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
            put(DESKTOP,rect((0,0,159,239)));word(INSTANT,3)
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
                r.write(buffer,bytes((0x30+i)&255 for i in range(32)))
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
                actual_pc=v[16]
                pc=FACTORY_BITBLT if actual_pc==bitblt_targets[implementation]else actual_pc
                n={FACTORY_BITBLT:9,0x202d254:4,0x2037284:0,0x209716e:1}[pc]
                a=list(v[6:10])+list(struct.unpack('<'+'I'*(n-4),r.read(v[18]+4,(n-4)*4)))if n>4 else list(v[6:6+n])
                return 0,{'kind':'declared-final-backend','address':hex(pc),'args':a}
            def position(axis):
                def invoke(r,v):return (11,22)[axis],{'kind':'physical-position','axis':axis}
                return invoke
            def filter_callback(r,v):return filter_result,{'kind':'filter-callback','args':list(v[6:10]),'result':filter_result}
            handlers.update({bitblt_targets[implementation]:backend,0x202d254:backend,0x2037284:backend,0x209716e:backend})
            if bitblt_targets[implementation]!=FACTORY_BITBLT:
                def reject_old_BitBlt(r,v):
                    raise AssertionError(('retained original BitBlt bypassed typed component dependency',hex(v[16])))
                handlers[FACTORY_BITBLT]=reject_old_BitBlt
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
            try:value,events=g.run(lookup[implementation][name],[x&0xffffffff for x in args],handlers=handlers)
            except BaseException as error:
                (out/'CPU-exception.json').write_text(json.dumps({'function':name,'label':label,'implementation':implementation,'args':list(args),'error':repr(error)},indent=2)+'\n');raise
            results.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex(),'display':r.read(DISPLAY,4).hex(),'low':r.read(0,256).hex(),'kernel':r.read(K,KS).hex(),'forwarded':r.read(0x2380248,16).hex()})
        if any(x!=results[0]for x in results[1:]):
            diffs=[]
            for i in [1,2]:
                for key,start in [('arena',BASE),('globals',G),('display',DISPLAY),('low',0),('kernel',K),('forwarded',0x2380248)]:
                    a,b=map(bytes.fromhex,[results[0][key],results[i][key]])
                    diffs.extend({'implementation':i,'address':hex(start+j),'original':x,'C':b[j]}for j,x in enumerate(a)if x!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':list(args),'differences':diffs,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'return':results[0]['return'],'events':results[0]['events'],
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%50==0:print('desktop three-way PASS',len(records),flush=True)
        return results[0]['return']
    cases=[]
    # Raw coordinate conversion includes output/input alias and hosted parents.
    for short in ['ScreenRectToClient','ScreenRectToOuter','ClientRectToScreen']:
        for target in [RECT2,RECT,WIN+4,WIN+20]:
            for parent in [0,PARENT]:one(short,[WIN,RECT,target],[(WIN+188,w(parent))],label=f'{short}-alias-{target}-{parent}')
    for short,args in [('SetCapture',[WIN]),('SetCapture',[0]),('IsFront',[WIN]),('NormalAbove',[WIN,CHILD]),('FirstVisible',[]),('FallbackActive',[]),('IsExcluded',[WIN])]:
        one(short,args,label=short)
    one('InitZList',[Z_NORMAL,WHEAP],label='z-list-count-heap-root-initializer')
    one('InitFilters',[],[(0x22932f0,b'\xaa'*80)],label='init-both-filter-tables')
    one('SetPreprocessor',[FAKE+0xf0],[(DESKHOOK,w(FAKE))],label='set-preprocessor-return-old')
    for target in [0,WIN,CHILD]:
        one('NextEnabledMain',[target],normal=(WIN,CHILD,SIB),topmost=(),label=f'next-enabled-main-{target}')
    for target in [0,WIN,CHILD]:
        for old in [0,WIN,SIB]:
            for pinned in [0,WIN]:one('Activate',[target],[(0x22931dc,w(old)),(0x22931e8,w(pinned))],label=f'activate-{target}-{old}-{pinned}')
    for sequence in [(),(WIN,),(CHILD,WIN),(CHILD,SIB,WIN)]:
        one('ListPush',[Z_NORMAL,ZNODES+64],[(ZNODES+64,w(PARENT)+w(0))],normal=sequence,label='push-'+str(sequence))
        if sequence:
            for target in sequence:one('ListRemove',[Z_NORMAL,target],normal=sequence,label='remove-'+str(sequence)+'-'+str(target))
    for short in ['HostedAppend','RootHostedAppend','HostedRemove','RootHostedRemove']:
        for existing in [0,CHILD]:
            fix=[(WIN+212,w(existing)),(CHILD+216,w(SIB if existing else 0)),(SIB+216,w(0))]
            one(short,[WIN,PARENT],fix,label=f'hosted-{short}-{existing}')
    for target in [WIN,CHILD,SIB]:
        for top in [0,8]:
            for visible in [0,0x8000000]:
                fixes=[(target+40,w(top)),(target+36,w(visible))]
                for short in ['Show','Hide']:
                    one(short,[target,1]if short=='Show'else[target],fixes,normal=(WIN,CHILD,SIB)if not top else(),topmost=(WIN,CHILD,SIB)if top else(),label=f'{short}-{target}-{top}-{visible}')
    for top in [0,8]:
        for visible in [0,0x8000000]:
            for op in [1,3,4]:one('Raise',[CHILD,op,123],[(CHILD+40,w(top)),(CHILD+36,w(visible))],normal=(WIN,CHILD,SIB)if not top else(),topmost=(WIN,CHILD,SIB)if top else(),label=f'raise-{top}-{visible}-{op}')
    for short in ['InsertNormal','InsertTopmost','OccludeNormal','OccludeTopmost','InitVisible','InitInvalid']:
        one(short,[WIN],normal=(CHILD,)if 'Topmost'in short else(WIN,CHILD),topmost=(WIN,SIB)if 'Topmost'in short else(SIB,),label=short)
    for top in [0,8]:
        for visible in [0,0x8000000]:
            one('AttachMain',[PARENT,ZNODES+80],[(PARENT+208,w(0xffffffff)),(PARENT+40,w(top)),(PARENT+36,w(visible)),(PARENT+96,w(PARENT+224))],label=f'attach-main-{top}-{visible}')
            one('DetachMain',[WIN],[(WIN+208,w(0xffffffff)),(WIN+40,w(top)),(WIN+36,w(visible))],normal=(WIN,CHILD,SIB)if not top else(),topmost=(WIN,CHILD,SIB)if top else(),label=f'detach-main-{top}-{visible}')
    for floating in [0,0x40000000]:
        for existing in [0,SIB]:
            fixes=[(CHILD,w(0x120001)),(CHILD+40,w(floating)),(CHILD+216,w(CLASS)),(CLASS+32,w(7)),(WIN+192,w(existing)),(SIB+208,w(0)),(CHILD+100,w(ZNODES+80))]
            one('AttachChild',[WIN,CHILD],fixes,label=f'attach-child-{floating}-{existing}')
            one('DetachChild',[WIN,CHILD],fixes+[(WIN+192,w(CHILD)),(CHILD+208,w(existing)),(CHILD+212,w(0))],normal=(CHILD,WIN)if floating else(WIN,),topmost=(),label=f'detach-child-{floating}-{existing}')
    for index in [0,4,5,9,10,0xffffffff]:one('UnregisterFilter',[index],[(0x22932f0,w(WIN)+w(FAKE+0x120)),(0x2293318,w(WIN)+w(FAKE+0x120))],label=f'unregister-filter-{index}')
    one('RegisterFilter',[WIN,FAKE+0x120],label='register-filter')
    one('RegisterInputFilter',[WIN,FAKE+0x120],label='register-input-filter')
    for result in [0,1,2,0xffffffff]:one('InputFilter',[WIN,1,2,3],[(0x2293318,w(WIN)+w(FAKE+0x120)),(0x2380664,b'\0')],filter_result=result,label=f'filter-result-{result}')
    one('NotifyFilters',[WIN,1,2,3],[(0x22932f0,w(WIN)+w(FAKE+0x120))],label='notify-filters')
    for message in range(1,8):
        for point in [(30,40),(1,1),(80,40)]:
            for hitcode in [12,17,0x81]:
                one('Mouse',[message,7,*point],hit=hitcode,label=f'mouse-{message}-{point}-{hitcode}')
        one('Mouse',[message,7,30,40],[(0x22931e0,w(WIN))],label=f'mouse-capture-{message}')
        one('Mouse',[message,7,30,40],[(0x238068c,w(WIN))],label=f'mouse-drag-{message}')
    one('Mouse',[0x165,0,1,2],label='mouse-context-cancel')
    for short,args in [('Keyboard',[0x10,2,0]),('PostBroadcast',[RECT]),('Pin',[WIN]),('Unpin',[WIN]),('PinnedDialog',[WIN,2]),('PinnedAction',[WIN])]:
        one(short,args,label=short)
    # Exercise the real desktop procedure rather than intercepting its body.
    for message in [0,0x120,0x7fe,0xe0,0xf3,0xf4,0xf8,0xf9,0xff,0x101,0x151,0x152,0x156,0x157,0x16d,0x16e,0x16f]:
        one('native_gui_desktop_proc',[0,message,WIN,0],label=f'desktop-body-{message}')
    one('native_gui_desktop_proc',[0,0xf4,0,0],prehook=2,label='prehook-consumes')
    one('native_gui_desktop_proc',[0,0xf4,0,0],prehook=1,label='prehook-allows-body')
    one('Activate',[WIN],callback_mode='desktop-reenter',label='activation-callback-reenters-real-desktop-setcapture')
    one('PostBroadcast',[BASE+0x3c04],[(BASE+0x3c04,w(0)+w(0x345)+w(4)+w(5))],label='broadcast-input-aliases-output-ring')
    for style in [0,0x40000,0x80000,0xc0000]:
        for point in [(30,40),(113,70),(70,123)]:
            one('Mouse',[4,0,*point],[(WIN+36,w(style|0x8000000)),(WIN+152,b'\0'),(WIN+180,b'\0')],normal=(WIN,),topmost=(),callback_mode='geometry',label=f'real-hit-style-{style}-{point}')
    # Timer records: signed elapsed arithmetic, queue bitmap and NULL-table quirk.
    timer=BASE+0x3e00
    for id in [0,9,10,0xffffffff]:
        one('SetTimer',[WIN,id,20],label=f'set-timer-{id}')
        one('IsTimerInstalled',[WIN,id],reset=False,label=f'installed-{id}')
        one('ResetTimer',[WIN,id,-1],reset=False,label=f'reset-timer-{id}')
        one('KillTimer',[WIN,id],reset=False,label=f'kill-timer-{id}')
    one('SetTimer',[WIN,1,20],malloc_fail=True,label='timer-allocation-failure')
    one('SetTimer',[WIN,1,20],[(QUEUE+160,b'\0\0')],label='timer-queue-full')
    one('ResetTimer',[0,0,-7],label='reset-null-table-low-RAM-quirk')
    for elapsed in [0,19,20,0x7fffffff,0xffffffff]:
        for delta in [0,1,20,0x80000000]:
            for gate in [0,1]:one('AdvanceTimers',[delta],[(0x229371c,w(timer)),(timer,w(WIN)+w(9)+w(20)+w(elapsed)),(QUEUE+32,w(WIN)),(QUEUE+96,w(9)),(0x2380678,bytes([gate]))],label=f'advance-{elapsed}-{delta}-{gate}')
    for kind in [0x11,0x12,0x13]:
        one('AdvanceTimers',[20],[(WIN,w(1|(kind<<16))),(0x229371c,w(timer)),(timer,w(WIN)+w(10)+w(1)+w(0)),(QUEUE+32,w(WIN)),(QUEUE+96,w(10))],label=f'advance-kind-{kind}')
    for depth in [0,1,2]:
        menus=((15,25,60,70),(40,45,90,95))[:depth]
        one('PushMenu',[MENUS+128],[(MENUS+128,rect((20,30,50,60))+bytes(48))],menus=menus,label=f'menu-push-depth-{depth}')
        one('CloseMenu',menus=menus,label=f'menu-close-depth-{depth}')
        if menus:one('PopMenu',[MENUS+(depth-1)*64],menus=menus,label=f'menu-pop-depth-{depth}')
    for message in [0xb1,0x100,0x101,0x10a,0x10b,0xf2,0xf5,0xf6]:
        one('native_gui_desktop_proc',[0,message,WIN,0],label=f'desktop-manager-real-{message}')
    # Class messages use strict deterministic factory name domain <=14 bytes.
    one('native_gui_desktop_proc',[0,0x167,0,CLASS],label='desktop-class-register')
    one('native_gui_desktop_proc',[0,0x16b,0,TEXT],reset=False,label='desktop-class-lookup')
    one('native_gui_desktop_proc',[0,0x16c,1,CLASS],reset=False,label='desktop-class-info')
    one('native_gui_desktop_proc',[0,0x168,0,TEXT],reset=False,label='desktop-class-unregister-native-quirk')
    # Real constructor produces malloc(8) znode and sends F0 through desktop C.
    one('native_gui_caption_pool_init',normal=(),topmost=(),label='caption-pool-for-real-constructor')
    created=one('native_gui_CreateMainWindow',[CREATE],reset=False,callback_mode='geometry',label='real-main-constructor-node8')
    assert created not in [0,0xffffffff]
    one('native_gui_DestroyMainWindow',[created],reset=False,label='real-main-destroy-manager-detach')
    one('native_gui_MainWindowCleanup',[created],reset=False,label='real-main-cleanup-region-and-caption')
    one('native_gui_caption_pool_init',normal=(),topmost=(),label='caption-pool-for-failing-constructor')
    one('native_gui_CreateMainWindow',[CREATE],reset=False,callback_mode='geometry',fail_call=3,label='real-main-constructor-node-allocation-failure')
    one('native_gui_CreateMainWindow',[CREATE],calloc_fail=True,label='real-main-constructor-calloc-failure')
    for delta in [(0,0),(3,5),(-3,-5),(40,-30)]:
        one('ScrollClient',[WIN,RECT2],[(RECT2,w(delta[0])+w(delta[1]))],label=f'scroll-client-{delta}')
    for coords in [(15,25,125,135),(10,20,110,120),(200,220,300,320)]:
        one('MoveMain',[WIN,RECT],input_rect=coords,normal=(WIN,CHILD),topmost=(SIB,),callback_mode='geometry',label=f'move-main-{coords}')
    for target in [RECT,WIN+20]:one('ClientBoundsToScreen',[WIN,target],label=f'client-bounds-output-alias-{target}')
    one('FindInputFilter',[( )][0],[(0x2293318,w(SIB)+w(FAKE+0x120))],label='find-topmost-filter')
    one('WindowAt',[30,40],[(WIN+36,w(0)),(CHILD+36,w(0))],topmost=(),label='window-at-hidden')
    one('CheckQuit',[14],label='quit-final-backend-boundary')
    one('native_gui_GetTickCount',label='tick-value-getter')
    one('native_gui_UnloadBitmap',[BITMAP],label='bitmap-data-release-boundary')
    one('InitBackground',label='desktop-bitmap-resource-sequence')
    one('OffsetSiblings',[CHILD,0x7fffffff,0x80000000],[(CHILD+208,w(SIB)),(SIB+208,w(0))],label='child-offset-wrap-and-sibling-chain')
    one('InvalidateCovered',[Z_NORMAL,CHILD,RECT],label='damage-existing-lower-window')
    one('InvalidateNormalCovered',[CHILD],label='normal-covered-posts-paint')
    one('InvalidateTopmostCovered',[SIB],label='topmost-covered-no-predecessor')
    one('MoveToFront',[Z_NORMAL,CHILD],label='move-existing-tail-to-front')
    one('SetAncestorFocus',[CHILD,1],tree=True,label='ancestor-focus-chain')
    one('RebuildLower',[Z_NORMAL,WIN,RECT],label='rebuild-lower-normal-list')
    one('RebuildNormal',[Z_NORMAL,RECT],label='rebuild-normal-damage')
    one('HideNormal',[WIN],label='hide-normal-helper')
    one('HideTopmost',[SIB],label='hide-topmost-helper')
    one('OccludeMenu',[RECT],label='menu-occludes-real-regions')
    one('RedrawRects',[WIN,RECT,WIN+4,WIN+20],label='redraw-captured-rects')
    one('RedrawWindow',[WIN,RECT,WIN+4,WIN+20],label='redraw-live-window-coordinates')
    one('Manager',[0xfe,WIN,0],[(WIN+104,w(CARET)),(CARET+52,w(20))],label='manager-help-timeout-registration')
    for now in [0,9,10,20,0xffffffff]:
        one('native_gui_desktop_proc',[0,0x144,0,0],[(0x2293718,w(now)),(0x2380679,b'\x01'),(0x2293248,w(WIN)),(0x229324c,w(10)),(0x22931dc,w(WIN))],label=f'desktop-timer-help-{now}')
    one('native_gui_desktop_proc',[0,0x143,3,0],label='desktop-broadcast-through-real-post-queues')
    one('native_gui_desktop_proc',[0,0xd0,0,0],normal=(),topmost=(),label='desktop-initial-background-private-DC')
    one('native_gui_desktop_proc',[0,0xd2,0,0],normal=(),topmost=(),label='desktop-close-zero-DC-native-screen-free-quirk')
    one('native_gui_desktop_proc',[0,0xd2,0,0],[(0x2293108,w(PIXBUF))],normal=(),topmost=(),label='desktop-close-bitmap-data-release')
    return {'per_function':dict(counts),'cases':records}

def exercise(guests,lookup,out,only=None):
    value=_exercise_core(guests,lookup,out)
    assert len(value['cases'])==sum(value['per_function'].values())==388
    value['BitBlt_dependency_scope']='Explicit result fixture at actual typed endpoint; the separate BitBlt family executes its real pixel body.'
    value.update({'result':'PASS','case_count':len(value['cases']),
        'function_calls':sum(value['per_function'].values()),'intentional_differences':[]})
    return value
