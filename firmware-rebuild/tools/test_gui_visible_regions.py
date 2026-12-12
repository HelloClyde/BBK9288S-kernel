'Private desktop and z-order occlusion 3-way execution. Real C region,\nnode/DC/message algorithms; explicit allocation/GAL property fixtures and a\nfactory desktop prehook observer. No NAND, GUI or whole-system suite.'
import collections,hashlib,json,random,struct
from pathlib import Path
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
FAMILY_FUNCTIONS=('native_gui_SetDesktopRect', 'native_gui_internal_OuterRectToScreen', 'native_gui_internal_SetWindowVisible', 'native_gui_internal_SubtractAllWindows', 'native_gui_internal_SubtractFromList', 'native_gui_internal_SubtractFromScreen', 'native_gui_internal_SubtractLowerWindows', 'native_gui_internal_SubtractHigherWindows', 'native_gui_internal_RebuildScreenVisible', 'native_gui_internal_RebuildAllVisible')
VOID_CONTRACTS=('native_gui_internal_OuterRectToScreen', 'native_gui_internal_SetWindowVisible', 'native_gui_internal_SubtractAllWindows', 'native_gui_internal_SubtractFromList', 'native_gui_internal_SubtractFromScreen', 'native_gui_internal_SubtractLowerWindows', 'native_gui_internal_SubtractHigherWindows', 'native_gui_internal_RebuildScreenVisible', 'native_gui_internal_RebuildAllVisible')
EXPECTED_COUNTS={'exercise': {'cases': 307, 'function_calls': 307}}
EXTRA_EXERCISES=()

BASE=0x2740000

SIZE=0x10000

G=0x2292500

GS=0x1100

DC=BASE+0x100

WIN=BASE+0x400

CHILD=BASE+0x600

SIB=BASE+0x800

GRAND=BASE+0xa00

PARENT=BASE+0xc00

STATE=BASE+0xe00

CARET=BASE+0x1000

ALT=BASE+0x1080

BITMAP=BASE+0x1100

GC=BASE+0x1200

GAL=BASE+0x1400

QUEUE=BASE+0x1600

RECT=BASE+0x1800

RECT2=BASE+0x1820

REGION=BASE+0x1900

PIXBUF=BASE+0x1a00

XORBUF=BASE+0x1b00

NODES=BASE+0x2000

META=BASE+0xff00

SCREEN=0x2292a08

CACHE=0x2292adc

HEAP=0x2292f00

SCREENSTATE=0x2293228

GALPTR=0x22925bc

PIXELS=0x22929c4

FONT=0x22930a0

DESKTOP=0x2293118

INSTANT=0x22932ec

DISPLAY=0x23806d0

FAKE=0x27b1000

VISIBLE=0x2293128

Z_NORMAL=0x2293210

Z_TOPMOST=0x229321c

MENU=0x22931ec

VHEAP=0x2293200

WHEAP=0x22931f0

STATES=BASE+0x3000

ZNODES=BASE+0x3400

MENUS=BASE+0x3600

SCREEN_NODES=BASE+0x4000

DESKHOOK=0x22932e4

ROWS=[('SetDesktopRect',0x2033be4,0x2033cf6,'unsigned'),
 ('internal_OuterRectToScreen',0x20340f4,0x203414e,'void'),('internal_SetWindowVisible',0x20341b6,0x20341dc,'void'),
 ('internal_SubtractAllWindows',0x20341dc,0x203421a,'void'),('internal_SubtractFromList',0x203421a,0x2034258,'void'),
 ('internal_SubtractFromScreen',0x2034258,0x2034276,'void'),('internal_SubtractLowerWindows',0x2034276,0x20342be,'void'),
 ('internal_SubtractHigherWindows',0x20342be,0x2034302,'void'),('internal_RebuildScreenVisible',0x2034c5c,0x2034d0c,'void'),
 ('internal_RebuildAllVisible',0x2034fd0,0x20350d0,'void')]

def w(x):return struct.pack('<I',x&0xffffffff)

def rect(v):return b''.join(w(x)for x in v)

def u32(r,a):return struct.unpack('<I',r.read(a,4))[0]

def _exercise_core(guests,lookup,out):
    counts=collections.Counter();records=[];rng=random.Random(928831)
    def one(short,args=(),fix=(),label='',reset=True,tree=False,kind=0x11,depth=0,invalid=(),logical=(),effective=(),
            state_rects=((0,0,159,239),),input_rect=(1,2,40,50),region_rects=((0,0,40,40),),
            normal=(WIN,CHILD),topmost=(SIB,),menus=(),version=7,dimensions=(160,240),
            malloc_fail=False,calloc_fail=False,callback_mode='',backend_mode='',bits=2,bytes_per_pixel=1):
        name='native_gui_'+short
        if reset:
            arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS));used=0
            def put(a,b):
                target,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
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
                word(window,1|((kind if window==WIN else 0x12)<<16));put(window+4,rect((5,15,115,125)));put(window+20,rect((10,20,110,120)))
                word(window+36,0x08000000);word(window+40,0x40000000);word(window+60,0)
                region(window+64,invalid if window==WIN else());word(window+92,depth if window==WIN else 0)
                word(window+96,STATE);word(window+104,0);word(window+116,FAKE+i*16);word(window+184,WIN);word(window+188,0)
                word(window+192,0);word(window+208,0);word(window+220,QUEUE)
            word(WIN+184,WIN);word(WIN+188,PARENT);put(PARENT+20,rect((3,4,160,240)))
            for window,coords in [(CHILD,(20,30,50,60)),(SIB,(65,35,95,65)),(GRAND,(4,5,14,15))]:
                put(window+20,rect(coords));put(window+4,rect((coords[0]-2,coords[1]-2,coords[2]+2,coords[3]+2)))
                word(window+188,CHILD if window==GRAND else WIN)
            if tree:word(WIN+192,CHILD);word(CHILD+208,SIB);word(CHILD+192,GRAND)
            put(QUEUE,bytes(192));put(RECT,rect(input_rect));put(RECT2,rect((2,3,15,17)))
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
                put(MENUS+i*64,rect(coords)+bytes(48));word(MENUS+i*64+48,MENUS+(i+1)*64 if i+1<len(menus)else 0)
            for header,sequence,base in [(Z_NORMAL,normal,ZNODES),(Z_TOPMOST,topmost,ZNODES+128)]:
                put(header,w(0x11111111)+w(0x22222222)+w(base if sequence else 0))
                for i,window in enumerate(sequence):put(base+i*12,w(window)+w(base+(i+1)*12 if i+1<len(sequence)else 0)+w(base+(i-1)*12 if i else 0))
            put(0x2293138,bytes(192));word(0x2293138+16,BASE+0x3800);word(0x2293138+20,8)
            word(DESKHOOK,FAKE+0xf0);word(GAL+36,FAKE+0x90);word(GAL+40,FAKE+0xa0)
            for a,b in fix:
                if a!=DISPLAY:put(a,b)
            for g in guests:
                g.remote.write(BASE,arena);g.remote.write(G,glob);g.remote.write(0,bytes(256));g.remote.write(DISPLAY,w(1))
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
                    bump,calls=struct.unpack('<2I',r.read(META,8));okay=not(calloc_fail if zero else malloc_fail)and size<=4096 and bump+size<META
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
                if callback_mode=='move'and not mutation_count and a[1]==0xb2:
                    mutation_count+=1;r.write(a[0]+20,rect((1,2,30,40)));r.write(RECT,rect((3,4,55,66)))
                if callback_mode=='unlink'and not mutation_count and a[1]==0xb0:
                    mutation_count+=1;r.write(CHILD+208,w(0));r.write(CHILD+192,w(0))
                if callback_mode=='nested'and not nested_count and a[1]==0xb0:
                    nested_count+=1;event['nested']=nested_call(lookup[implementation]['native_gui_InvalidateRect'],[WIN,RECT2,0],v)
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
                return 0,event
            handlers.update({FAKE+i*16:callback for i in range(5)})
            handlers.update({FAKE+0x90:property_value(0),FAKE+0xa0:property_value(1),FAKE+0xf0:desktop_hook})
            try:value,events=g.run(lookup[implementation][name],[x&0xffffffff for x in args],handlers=handlers)
            except BaseException as error:
                (out/'CPU-exception.json').write_text(json.dumps({'function':name,'label':label,'implementation':implementation,'args':list(args),'error':repr(error)},indent=2)+'\n');raise
            results.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex(),'display':r.read(DISPLAY,4).hex(),'low':r.read(0,256).hex()})
        if any(x!=results[0]for x in results[1:]):
            diffs=[]
            for i in [1,2]:
                for key,start in [('arena',BASE),('globals',G),('display',DISPLAY),('low',0)]:
                    a,b=map(bytes.fromhex,[results[0][key],results[i][key]])
                    diffs.extend({'implementation':i,'address':hex(start+j),'original':x,'C':b[j]}for j,x in enumerate(a)if x!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':list(args),'differences':diffs,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'return':results[0]['return'],'events':results[0]['events'],
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%50==0:print('visible three-way PASS',len(records),flush=True)
        return results[0]['return']
    samples=[(0,0,160,240),(10,20,110,120),(100,90,-10,-20),(200,200,210,210),(0,0,0,3),(-5,-8,105,109),(-2147483648,0,2147483647,1)]
    for coords in samples:
        for dims in [(160,240),(0,0),(-1,2147483647)]:
            for failed in [False,True]:
                one('SetDesktopRect',coords,[(VHEAP+8,w(32))],dimensions=dims,calloc_fail=failed,label=f'desktop-{coords}-{dims}-{failed}')
    one('SetDesktopRect',[0,0,160,240],callback_mode='nested',label='desktop-notification-real-C-occlusion')
    one('SetDesktopRect',[0,0,160,240],backend_mode='property-mutate',label='desktop-property-callback-write-order')
    for pointers in [(RECT,RECT+4,RECT+8,RECT+12),(RECT,RECT,RECT,RECT),(VISIBLE+4,VISIBLE+8,VISIBLE+12,VISIBLE)]:
        one('GetDesktopRect',pointers,label='existing-desktop-getter-output-alias-'+str(pointers))
    for output in [RECT,WIN+4,WIN+20]:
        for parent in [0,PARENT]:one('internal_OuterRectToScreen',[WIN,output],[(WIN+188,w(parent))],label=f'outer-coordinates-{output}-{parent}')
    for coords in samples:
        for failed in [False,True]:
            one('internal_SetWindowVisible',[WIN,RECT],[(HEAP+8,w(64))],input_rect=coords,calloc_fail=failed,label=f'visible-window-init-{coords}-{failed}')
    orders=[((),()),((WIN,),()),((WIN,CHILD),(SIB,)),((CHILD,WIN),(SIB,GRAND)),((WIN,CHILD,SIB),(PARENT,))]
    for normal,topmost in orders:
        for hidden in [0,WIN,CHILD,SIB]:
            for menus in [(),((30,40,70,80),),((0,0,10,20),(30,40,60,70))]:
                fix=[(hidden+36,w(0))]if hidden else[]
                one('internal_RebuildAllVisible',fix=fix,normal=normal,topmost=topmost,menus=menus,
                    label=f'rebuild-all-{normal}-{topmost}-{hidden}-{menus}')
                one('internal_RebuildScreenVisible',[MENUS if menus else 0],fix,normal=normal,topmost=topmost,menus=menus,
                    label=f'rebuild-screen-{normal}-{topmost}-{hidden}-{menus}')
    for short,args in [('internal_SubtractAllWindows',[Z_NORMAL,SIB]),('internal_SubtractHigherWindows',[Z_NORMAL,CHILD]),
            ('internal_SubtractLowerWindows',[Z_NORMAL,CHILD,RECT]),('internal_SubtractFromList',[Z_NORMAL,RECT]),('internal_SubtractFromScreen',[RECT])]:
        for coords in samples:
            for version in [0,0x7fffffff,0xffffffff]:
                one(short,args,[(SCREENSTATE+28,w(version))]if short=='internal_SubtractFromScreen'else[],input_rect=coords,version=version,normal=(WIN,CHILD,SIB),label=f'incremental-{short}-{coords}-{version}')
    for target in [WIN,CHILD,SIB]:
        one('internal_SubtractHigherWindows',[Z_NORMAL,target],normal=(WIN,CHILD,SIB),label='higher-target-position-'+str(target))
        one('internal_SubtractLowerWindows',[Z_NORMAL,target,RECT],normal=(WIN,CHILD,SIB),label='lower-target-position-'+str(target))
    for failed in [False,True]:
        one('internal_RebuildAllVisible',fix=[(HEAP+8,w(64))],calloc_fail=failed,menus=((0,0,60,80),),label='rebuild-node-failure-'+str(failed))
    for pointer in [STATES,STATES+28,SCREENSTATE]:
        one('internal_SubtractFromList',[Z_NORMAL,pointer],normal=(WIN,CHILD,SIB),label='incremental-input-region-alias-'+str(pointer))
    one('internal_RebuildAllVisible',fix=[(CHILD+96,w(STATES)),(SIB+96,w(STATES))],label='rebuild-shared-state-alias')
    one('internal_RebuildAllVisible',normal=(WIN,CHILD),topmost=(WIN,SIB),label='rebuild-same-window-in-both-lists')
    one('SetDesktopRect',[0,0,160,240],[(NODES+24,w(1))],label='desktop-old-dynamic-node-free')
    one('SetDesktopRect',[0,0,160,240],[(NODES+48,w(1))],state_rects=((0,0,40,40),(50,50,80,80)),label='desktop-old-mixed-node-chain-free')
    return {'per_function':dict(counts),'cases':records}

def exercise(guests,lookup,out,only=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    assert len(guests)==len(lookup)==3
    for index,g in enumerate(guests):
        g.void_entries=set(getattr(g,'void_entries',set()))|{lookup[index][name]for name in VOID_CONTRACTS}
    result=_exercise_core(guests,lookup,out)
    result['case_count']=len(result['cases']);result['function_calls']=sum(result['per_function'].values())
    result['scope']={'description':__doc__,'whole_stateful_family':True,
        'transport':'caller-provided standard transport','NAND_opened':False,'GUI_run':False,'physical_device':False,
        'reused_C_algorithms_execute':True,'boundary_fixtures':'original allocator/drawing backends or native desktop prehook as documented; not algorithms'}
    return result

