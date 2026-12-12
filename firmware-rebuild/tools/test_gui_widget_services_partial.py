"""Partial Tree24 + Toolbar3 + GAL property3; no full Widget claim."""
from pathlib import Path
import collections,hashlib,json,struct
from contextlib import contextmanager
from test_c_recovery import STACK,STOP
from test_system_c import RET
from test_gui_gc_lifecycle import EntryRemote
import time_settings_gui_fixture as F
from time_settings_gui_runtime import run_actual
from gui_actual_font_input import input_scope,initialize as initialize_font,normalize,state as font_state
A=0x2740000;AS=0x10000;HEAP=0x2760000;HS=0x20000;STATE=A+0x100;TEXT=A+0x400
NODE=tuple(A+0x1000+j*0x100 for j in range(5));COUNT=A+0x80
NAMES=('Init','FindParentNode','FindParent','FindPrevious','CountVisibleNode','CountVisible','DepthNode','Depth',
       'MeasureNode','Measure','FreeNode','DeleteItem','Destroy','FindTextNode','FindText','FindID','CountBranch','PreviousSpan','FollowingSpan','InsertNode','FindByOrdinalNode','FindByOrdinal','ItemOrdinalNode','ItemOrdinal')
FAMILY_FUNCTIONS=tuple('native_gui_tree_'+n for n in NAMES)+tuple('native_gui_toolbar_'+n for n in ('HitTest','FindPressed','SetEnabled'))+tuple('native_gui_gal_'+n for n in ('Width','Height','Colors'))+('native_gui_GetGDCapability',)
EXTRA=('native_heap_init','native_runtime_calloc','native_runtime_free','native_gui_caption_pool_init','native_gui_caption_alloc','native_gui_caption_free','native_gui_GetSysCharWidth','native_gui_GetSysCharHeight')
W=lambda *x:struct.pack('<'+'I'*len(x),*(v&0xffffffff for v in x))
U=lambda r,a:int.from_bytes(r.read(a,4),'little')
RANGES=((A,AS),(HEAP,HS),(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2319e00,0x9b0),(0x231a790,20),(STACK-0x4000,0x4100),(RET,2),(0,256))

def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);counts=collections.Counter();records=[];saved=[];traces=[]
    spec=guests[0].text_rendering_inputs['profile'];functions={f['name']:f for f in spec['functions']}
    original={f['name']:int(f['start'],16)for f in spec['functions']}
    def setup():
        F.make_fixture(guests,lookup)
        for i,g in enumerate(guests):
            r=g.remote;r.write(A,b'\xa5'*AS);r.write(HEAP,b'\x6a'*HS)
            # A normal GUI component owns these two allocator semaphores.
            r.write(0x2319e00,b'\0\0')
            for sem in (0x2319ed0,0x2319ef4):r.write(sem,W(sem,sem)+b'\x01\x01\0\0')
            value,events=g.run(lookup[i]['native_heap_init'],[HEAP+0x100,HEAP+HS-0x100]);assert value==0 and not events
            initialize_font(g,lookup[i],F,run_actual)
            value,events=g.run(lookup[i]['native_gui_caption_pool_init'],[]);assert not events
            r.write(TEXT,b'Root\0'+bytes(251));r.write(STATE,bytes(44));r.write(COUNT,W(0))
    def compare(name,label,args,regions=((A,AS),(HEAP,HS),(F.G,F.GS),(0x231a790,20))):
        values=[]
        for i,g in enumerate(guests):
            given=args(i,g)if callable(args)else args
            result,events=g.run(lookup[i][name],[x&0xffffffff for x in given]);assert not events
            memory=[normalize(g,lookup[i],lookup[0],at,g.remote.read(at,size)).hex()for at,size in regions]
            values.append({'return':result,'memory':memory,'font':font_state(g,lookup[i],lookup[0])})
        if values[1:]!=values[:1]*2:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':str(args),'values':values,'regions':regions},indent=2))
            raise AssertionError((name,label,[v['return']for v in values]))
        counts[name]+=1;records.append({'function':name,'label':label,'return':values[0]['return'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        (out/'progress.json').write_text(json.dumps(records,indent=2))
        print('Tree item PASS',len(records),name,label,flush=True)
        return values[0]['return']
    def call(short,label,args,**kw):return compare('native_gui_tree_'+short,label,args,**kw)
    def graph(folded=False):
        setup()
        for g in guests:
            r=g.remote
            for j,node in enumerate(NODE):
                text=TEXT+32*(j+1);r.write(text,('Node'+str(j)).encode()+b'\0')
                flags=9 if j==0 else 4 if folded and j==1 else 0
                next_node=NODE[2]if j==1 else NODE[4]if j==3 else 0
                child=NODE[1]if j==0 else NODE[3]if j==1 else 0
                r.write(node,W(text,j+10,flags,0,0,next_node,child))
            r.write(STATE,W(0,8,12,5,3 if folded else 5,0,0,100,160,NODE[0],NODE[0]))
    def create_root(style=0):
        setup()
        owned=[]
        for i,g in enumerate(guests):
            address,events=g.run(lookup[i]['native_runtime_calloc'],[44,1]);assert address and not events;owned.append(address)
            g.remote.write(A+0x300,W(TEXT,7,0,0,0))
        assert len(set(owned))==1
        assert call('Init','actual-owned-root-style-'+hex(style),[owned[0],style,A+0x300])==1
        return owned[0]
    def new_owned(i,g,number):
        r=g.remote;node,events=g.run(lookup[i]['native_runtime_calloc'],[28,1]);assert node and not events
        text,events=g.run(lookup[i]['native_gui_caption_alloc'],[5]);assert text and not events
        r.write(text,('Item'+str(number)).encode()+b'\0');r.write(node,W(text,number,0,0,0,0,0));return node
    with input_scope(guests,lookup,out):
        try:
            for i,g in enumerate(guests):
                before=(g.remote,g.remote.regs(),[(at,g.remote.read(at,size))for at,size in RANGES],dict(vars(g)))
                trace=EntryRemote(g.remote,FAMILY_FUNCTIONS+EXTRA,lookup[i],set(original.values())if i else(),{STOP});saved.append((g,before,trace));g.remote=trace;traces.append(trace)
            for folded in (False,True):
                graph(folded)
                label='folded'if folded else 'expanded'
                for short,args in (
                    ('FindParentNode',[NODE[0],NODE[4]]),('FindParent',[STATE,NODE[3]]),('FindParent',[STATE,NODE[0]]),
                    ('FindParent',[STATE,0]),('FindPrevious',[STATE,NODE[2]]),('FindPrevious',[STATE,NODE[1]]),
                    ('CountVisibleNode',[NODE[0],4]),('CountVisible',[STATE]),('DepthNode',[NODE[0],NODE[4],0]),('Depth',[STATE,NODE[3]]),
                    ('Depth',[STATE,NODE[0]]),('MeasureNode',[STATE,NODE[0],3]),('Measure',[STATE]),
                    ('FindTextNode',[NODE[0],TEXT+32*5]),('FindText',[STATE,TEXT+32*3]),
                    ('CountBranch',[STATE,NODE[1],3]),('PreviousSpan',[STATE,NODE[2]]),('FollowingSpan',[STATE,NODE[1]])):
                    call(short,label,args)
                for wanted in (10,14,99):
                    for g in guests:g.remote.write(COUNT,W(0))
                    call('FindID',label+'-id-'+str(wanted),[NODE[0],0,wanted,COUNT])
                for g in guests:g.remote.write(NODE[4]+4,W(11));g.remote.write(COUNT,W(0))
                assert call('FindID',label+'-duplicate-id',[NODE[0],0,11,COUNT])==0
            for folded in (False,True):
                graph(folded)
                label='folded'if folded else'expanded'
                for wanted in range(8):
                    call('FindByOrdinalNode',label+'-'+str(wanted),[NODE[0],wanted,0])
                    call('FindByOrdinal',label+'-'+str(wanted),[STATE,wanted])
                for node in (*NODE,0,NODE[-1]+28):
                    call('ItemOrdinalNode',label+'-'+hex(node),[NODE[0],node,0])
                    call('ItemOrdinal',label+'-'+hex(node),[STATE,node])
            setup()
            for g in guests:g.remote.write(STATE+40,W(0))
            call('FindByOrdinal','null-root',[STATE,1])
            call('ItemOrdinal','null-item',[STATE,0])
            # Three non-GUI Toolbar services: complete owned input records and
            # every list word remain compared. Layout/painting are separate.
            setup();tb=A+0x4800;items=[A+0x5000+j*128 for j in range(3)]
            for g in guests:
                r=g.remote;r.write(tb,W(3,20,14,0,items[0],items[-1],0,1,0,0,0,0))
                for j,at in enumerate(items):
                    r.write(at,bytes([0x6a])*116)
                    r.write(at,W(8+j*20,2,28+j*20,16,8+j*20,16,100+j,j,(0,1,3)[j],j&1,0))
                    r.write(at+112,W(items[j+1]if j<2 else 0))
            for x,y in ((0,0),(8,2),(27,15),(28,2),(48,2),(68,16),(60,8),(100,8)):
                compare('native_gui_toolbar_HitTest',f'xy-{x}-{y}',[x,y,tb])
            for pressed in (0,1,2,-1,99):
                for g in guests:g.remote.write(tb+28,W(pressed))
                compare('native_gui_toolbar_FindPressed','position-'+str(pressed),[tb])
            for ident,enabled in ((100,0),(101,1),(102,0),(999,1),(102,7)):
                compare('native_gui_toolbar_SetEnabled',f'id-{ident}-value-{enabled}',[tb,ident,enabled])
            for n,off in (('Width',0),('Height',4),('Colors',60)):
                for value in (0,1,160,0x7fffffff,0x80000000,0xffffffff):
                    for g in guests:g.remote.write(F.GC+off,W(value))
                    observed=compare('native_gui_gal_'+n,f'signed-value-{value:x}',[F.GC])
                    assert observed==value
            setup()
            for i,g in enumerate(guests):
                fields=[]
                for off,name in ((36,'Width'),(40,'Height'),(44,'Colors')):
                    provider='native_gui_gal_'+name;at=F.GAL+off;g.remote.write(at,W(lookup[i][provider]));fields.append((at,provider))
                g.actual_font_fields+=fields
            for dc in (0,F.DC):
                for index in range(8):compare('native_gui_GetGDCapability',f'old-DC-capability-{dc:x}-{index}',[dc,index])
            for style in (0,2,0x10000,0x10012,0x400000,0x400012):
                owned_state=create_root(style)
                for j in range(3):
                    nodes=[new_owned(i,g,j)for i,g in enumerate(guests)];assert len(set(nodes))==1
                    call('InsertNode','owned-style-'+hex(style)+'-'+str(j),[owned_state,0,nodes[0]])
                call('Measure','owned-style-'+hex(style),[owned_state]);call('CountVisible','owned-style-'+hex(style),[owned_state])
                target=U(guests[0].remote,U(guests[0].remote,owned_state+40)+24)
                call('DeleteItem','owned-first-child-style-'+hex(style),[owned_state,target])
                call('Destroy','owned-destroy-style-'+hex(style),[owned_state])
            # FreeNode is a direct recursive owned release independent of the
            # state's root pointer, as used by DeleteItem after unlinking.
            owned_state=create_root()
            nodes=[new_owned(i,g,9)for i,g in enumerate(guests)];assert len(set(nodes))==1
            for g in guests:g.remote.write(owned_state+12,W(2))
            call('FreeNode','owned-detached-leaf',[owned_state,nodes[0]])
            call('Destroy','remaining-root-after-detached-free',[owned_state])
            observed=[dict(collections.Counter(r['function']for r in t.trace if r['function']in FAMILY_FUNCTIONS))for t in traces]
            assert observed[0]==observed[1]==observed[2]and all(observed[0].get(n,0)for n in FAMILY_FUNCTIONS)
            assert set(counts)==set(FAMILY_FUNCTIONS)
            result={'result':'PASS','case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,
                    'actual_entry_counts':observed,'partial_only':True,'whole_system_C_complete':False,
                    'scope':'24 Tree item/ordinal +3 Toolbar list +3 signed SDK GAL properties. Actual original/linked/moved bodies, heap, caption allocator and Font metrics, no handlers. Complete owned RAM/heap/global/Font pixels compared. Full WndProc/layout/paint/BMP/Icon remain outside this partial run.'}
            (out/'actual-entries.json').write_text(json.dumps([t.trace for t in traces]));return result
        finally:
            for g,(remote,registers,regions,namespace),trace in reversed(saved):
                trace.close();g.remote=remote
                for at,data in reversed(regions):remote.write(at,data)
                remote.setregs(registers)
                for at,data in regions:assert remote.read(at,len(data))==data
                for name in tuple(vars(g)):
                    if name not in namespace:delattr(g,name)
                for name,value in namespace.items():setattr(g,name,value)
