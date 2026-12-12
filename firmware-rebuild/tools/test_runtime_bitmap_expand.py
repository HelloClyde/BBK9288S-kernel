"""Caller-owned bitmap8 tests; actual initialized GAL/color/heap/console bodies.

The only constructed inputs are RAM buffers and valid physical-GC depths.
No result, PC, output pixel, module or post-call RAM is synthesized.
"""
from contextlib import ExitStack
from pathlib import Path
import collections,gzip,hashlib,json,struct
from test_c_recovery import STOP
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,snapshot,INPUT,OUTPUT,W,U
from oracle_module_ownership import _require,validate_live_module_pair

FAMILY_FUNCTIONS=('native_gui_bitmap_PixelStorageCompatible','native_gui_bitmap_Pitch',
 'native_gui_ExpandMonoBitmap','native_gui_Expand4CBitmap','native_gui_Expand16CBitmap',
 'native_gui_Expand256CBitmap','native_gui_CompileRGBBitmap','native_gui_ExpandMyBitmap')
VOID_CONTRACTS=FAMILY_FUNCTIONS[2:7]
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':916,'function_calls':916}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='bitmap_expand_inputs'
BPP=(1,2,4,8,15,16,24,32)
PALETTE=INPUT+0x800;BITS=INPUT+0x400;MY=INPUT+0x100;BM=INPUT+0x180

class Entries:
    """Execute every instruction; stop only to record actual entry addresses."""
    def __init__(self,remote,names,negative):
        self.remote=remote;self.names=names;self.negative=set(negative);self.events=[];self.added=set()
        prior=set(getattr(remote,'owned',()))
        for at in set(names)|self.negative:
            if at not in prior:
                assert remote.command(f'Z0,{at:x},2')=='OK';self.added.add(at)
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,text):
        reply=self.remote.command(text)
        if text!='c':return reply
        for _ in range(100000):
            assert reply.startswith(('T05','S05')),reply
            v=self.remote.regs();pc=v[16]
            assert pc not in self.negative,('old recovered provider reached',hex(pc),v)
            if pc not in self.names:return reply
            self.events.append({'function':self.names[pc],'PC':pc,'SP':v[18],'args':v[6:10]})
            assert self.remote.command(f'z0,{pc:x},2')=='OK'
            stepped=self.remote.command('s');assert stepped.startswith(('T05','S05')),stepped
            assert self.remote.command(f'Z0,{pc:x},2')=='OK'
            reply=self.remote.command('c')
        raise AssertionError('bounded bitmap entry observation exhausted')
    def close(self):
        for at in sorted(self.added):assert self.remote.command(f'z0,{at:x},2')=='OK'

def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('bitmap8 requires three owned implementations')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('exact bitmap8 context required')
        if c['fresh_hardware_family']!='Bitmap_expansion8'or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated bitmap8 disposal/STOP differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('bitmap8 implementation identity differs')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('bitmap8 profile identity differs')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];records=[];counts=collections.Counter()
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing existing GUI component alias')
            saved.append((g,dict(vars(g))));g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup,gzip.open(out/'raw-three-way.jsonl.gz','wt',encoding='utf8')as raw:
            traces=[]
            observed=FAMILY_FUNCTIONS+('native_gui_gal_BytesPerPixel','native_gui_gal_MapColor','native_gui_fb_MapColor','native_runtime_malloc','native_runtime_free','native_runtime_printf')
            for i,g in enumerate(adapters):
                trace=Entries(g.remote,{lookup[i][name]:name for name in observed},{lookup[0][f['name']]for f in spec['functions']}if i else set())
                g.remote=trace;traces.append(trace);cleanup.callback(trace.close)
            def compare(subject,label,action,bpp=2):
                values=[]
                for i,g in enumerate(adapters):
                    n=lookup[i];initialize(g,n,spec,i)
                    assert g.run(n['native_gui_gal_InitOutput'],[])[0]==1
                    gc=U(g.remote,0x22925c0);assert gc==0x238019c
                    assert U(g.remote,gc+160)==n['native_gui_fb_MapColor']
                    g.remote.write(gc+20,W(bpp))
                    g.remote.write(PALETTE,bytes(x for j in range(256)for x in ((37*j)&255,(83*j)&255,(19*j)&255)))
                    g.remote.write(OUTPUT,b'\xa5'*1024)
                    start=len(traces[i].events);result=action(g,n,i)
                    entries=traces[i].events[start:]
                    assert any(e['function']==subject for e in entries),'subject did not execute'
                    value={'result':result,'output_guard_and_payload':g.remote.read(OUTPUT,1024).hex(),'memory':snapshot(g,n,spec)}
                    raw.write(json.dumps({'label':label,'implementation':i,'value':value,'actual_entries':entries})+'\n');values.append(value)
                if values[1:]!=[values[0],values[0]]:
                    (out/'first-difference.json').write_text(json.dumps({'subject':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(label+' differs')
                records.append({'function':subject,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()});counts[subject]+=1
                with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf8')as stream:json.dump(records,stream)
                print('BITMAP_EXPAND_PASS',len(records),label,flush=True)
            methods=((1,FAMILY_FUNCTIONS[2]),(2,FAMILY_FUNCTIONS[3]),(4,FAMILY_FUNCTIONS[4]),(8,FAMILY_FUNCTIONS[5]),(24,FAMILY_FUNCTIONS[6]))
            def expand_case(subject,depth,width,height,flow,offset=0,palette=True):
                def action(g,n,i):
                    pitch=((width*depth+7)//8+3)&~3
                    data=bytes((j*29+0x69)&255 for j in range(max(1,pitch*height)))
                    g.remote.write(BITS,data)
                    extra=[0x12345678,0x9abcdef0]if depth==1 else([flow&1]if depth==24 else[PALETTE if palette else 0])
                    hdc=0 if flow==1 else 0x2292a08
                    value,events=g.run(n[subject],[hdc,width,height,BITS,flow,pitch,OUTPUT+offset,*extra]);assert not events
                    return value
                return action
            for depth,subject in methods:
                for bpp in BPP:
                    for flow in(1,2):
                        for width in(1,9):compare(subject,f'expand-{depth}-{bpp}-{flow}-{width}',expand_case(subject,depth,width,3,flow),bpp)
                compare(subject,f'empty-{depth}',expand_case(subject,depth,0,0,1))
                for bpp in(16,32):compare(subject,f'misaligned-{depth}-{bpp}',expand_case(subject,depth,9,3,1,offset=1),bpp)
            for depth,subject in methods[1:4]:
                for bpp in(2,16,24,32):compare(subject,f'ROM-palette-{depth}-{bpp}',expand_case(subject,depth,1,1,1,palette=False),bpp)
            def my_case(depth,flow,transparent,width=9,height=3):
                def action(g,n,i):
                    pitch=((width*max(depth,1)+7)//8+3)&~3
                    g.remote.write(BITS,bytes((j*23+0x34)&255 for j in range(min(1024,max(1,pitch*height)))))
                    g.remote.write(MY,W(depth,width,height,pitch*height,pitch,1,flow,flow&1,transparent,BITS)+struct.pack('<q',0x1122334455667788))
                    g.remote.write(BM,b'\x5a'*28)
                    value,events=g.run(n[FAMILY_FUNCTIONS[7]],[0,MY,PALETTE,BM]);assert not events
                    ptr=U(g.remote,BM+20);block=g.remote.read(ptr,abs(width)*height*((bpp+7)//8)).hex()if ptr and width<1000 else None
                    record={'return':value,'bitmap':g.remote.read(BM,28).hex(),'my_input':g.remote.read(MY,48).hex(),'allocated_pixels':block}
                    if ptr:g.run(n['native_runtime_free'],[ptr])
                    return record
                return action
            for depth in(1,2,4,8,24):
                for bpp in BPP:
                    for flow in(1,2):
                        for transparent in(-1,3):compare(FAMILY_FUNCTIONS[7],f'my-{depth}-{bpp}-{flow}-{transparent}',my_case(depth,flow,transparent),bpp)
            for depth in(0,3,16,32):
                for bpp in BPP:compare(FAMILY_FUNCTIONS[7],f'unsupported-{depth}-{bpp}',my_case(depth,1,-1),bpp)
            for depth in(1,2,4,8,24):compare(FAMILY_FUNCTIONS[7],f'allocate-failure-{depth}',my_case(depth,1,-1,width=0x100000,height=1))
            for depth in(-1,0,1,2,3,4,5,8,15,16,17,24,25,32):
                for width in(-0x80000000,-17,-9,-8,-1,0,1,7,8,9,159,160,16383,0x1fffffff,0x3fffffff,0x7ffffff8,0x7ffffff9,0x7fffffff):
                    for align in(0,1):
                        def action(g,n,i,depth=depth,width=width,align=align):
                            value,events=g.run(n[FAMILY_FUNCTIONS[1]],[depth&0xffffffff,width&0xffffffff,OUTPUT,align]);assert not events
                            return {'return':value,'pitch':U(g.remote,OUTPUT)}
                        compare(FAMILY_FUNCTIONS[1],f'pitch-{depth}-{width}-{align}',action)
            for bytes_ in(-1,0,1,2,3,4,5):
                for offset in range(4):
                    def action(g,n,i,bytes_=bytes_,offset=offset):return g.run(n[FAMILY_FUNCTIONS[0]],[OUTPUT+offset,bytes_&0xffffffff])
                    compare(FAMILY_FUNCTIONS[0],f'alignment-{bytes_}-{offset}',action)
            assert len(records)==916
            (out/'actual-entry-counts.json').write_text(json.dumps([dict(collections.Counter(e['function']for e in t.events))for t in traces],indent=2)+'\n')
    finally:
        for g,namespace in reversed(saved):
            del g.gui_lifecycle_inputs
            assert vars(g).keys()==namespace.keys()and all(vars(g)[key]is value for key,value in namespace.items()),'bitmap8 guest namespace lease changed'
    return {'result':'PASS','cases':records,'case_count':916,'function_calls':916,'per_function':dict(counts),'intentional_differences':[],
            'actual_GAL_heap_console_and_color_providers':True,'output_or_return_fixtures':False,'NAND_opened':False,'physical_device':False}
