"""Actual calibration pixel suppliers, exact initialized data/BlitRow/DMA.

This is a bounded pixel component domain with quiescent ICU inputs, not
physical touch sampling or the still-open full Settings calibration front.
"""
from contextlib import ExitStack
from pathlib import Path
import collections,gzip,hashlib,json,struct
from test_c_recovery import STOP,config
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,U,W
from native_flow import Image
from audit_c_stack import own_frame
from calibration_pixels_trace import CalibrationPixelsRemote,FILL,MONO,STATE,DMA
FAMILY_FUNCTIONS=('native_input_ClearCalibrationScreen',MONO,'native_input_FillCalibrationRect',FILL,'native_input_DrawAsciiGlyph')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data','native_heap_init','native_gui_hw_CopyBytes','native_gui_packed2_BlitRow','native_gui_packed2_CopyRow','native_runtime_memset')
VOID_CONTRACTS=tuple(x for x in FAMILY_FUNCTIONS if x!=MONO)
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':140,'function_calls':140}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
REQUIRE_NO_PHYSICAL_INTERRUPTS=True
GUEST_INPUT_CONTEXT='calibration_pixels_inputs'
LABEL='Input_calibration_pixels5'
ARENA=0x2740000;ARENA_BYTES=0xa000;A=ARENA+64;B=ARENA+0x4040;SOURCE=ARENA+0x8020
CONTRACTS=((FAMILY_FUNCTIONS[0],0x2005200,0x2005226,'void'),(MONO,0x2005e86,0x2005f2e,'int'),(FAMILY_FUNCTIONS[2],0x2006284,0x20062b0,'void'),(FILL,0x20062b0,0x2006324,'void'),(FAMILY_FUNCTIONS[4],0x2006826,0x2006900,'void'))
def frames(adapters,lookup,spec,contexts):
    rows=[]
    for i,(g,n,c)in enumerate(zip(adapters,lookup,contexts)):
        if i==0:
            raw=config.SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==spec['source_sha256']
            memory=Image(raw[64:],0x2000000,0x2000e54,0x2099016,g.lifecycle_opcodes)
        else:
            m=c['module'];base=int(m['address'],0);raw=g.remote.read(base,m['bytes']);assert hashlib.sha256(raw).hexdigest()==m['sha256']
            memory=Image(raw,base,base,base+len(raw),g.lifecycle_opcodes)
        owners={}
        for name in(FILL,MONO):
            start=n[name];flow=memory.trace(start);end=max(x.end for x in flow['instructions'].values());f=own_frame(memory,start,end);first=memory.decode(start)
            assert first.word&0xfff0==0x0200 and not first.ext,'normal automatic object saved-register prologue changed'
            f.update(entry=hex(start),end=hex(end),saved_register_bytes=4*(1+(first.word&15)));owners[name]=f
        rows.append(owners)
    return rows
def put_pixel(arena,base,width,x,y,color):
    at=base-ARENA+y*(width//4)+x//4;shift=6-2*(x&3)
    arena[at]=(arena[at]&~(3<<shift))|((color&3)<<shift)
def all_cases():
    cases=[]
    for mode in(0,1):
        for width,height in((160,240),(240,160)):cases.append((FAMILY_FUNCTIONS[0],f'clear-m{mode}-{width}',mode,width,height,[],('clear',)))
        for color in(0,1,2,3,0x105):
            for width in(8,16,24,160):cases.append((FAMILY_FUNCTIONS[2],f'fill-screen-m{mode}-c{color}-w{width}',mode,160,240,[0,3,width,2,color],('fill',B,0,3,width,2,color)))
        for width in(8,16,24):
            for x in(0,4):
                for color in(0,3):cases.append((FILL,f'fill-buffer-m{mode}-x{x}-c{color}-w{width}',mode,160,240,[A,x,5,width,3,color],('fill',A,x,5,width,3,color)))
        for font_size,source_bytes in((12,24),(16,32),(24,72)):
            for inversion in(0,255):
                for x in(0,4):cases.append((MONO,f'mono-m{mode}-font{font_size}-x{x}-invert{inversion}',mode,160,240,[B,x,10,SOURCE,font_size,font_size,source_bytes,inversion],('mono',B,x,10,inversion,font_size)))
        for width,height in((160,240),(240,160)):
            for character in(0,32,65,127,128,255):
                for x in(0,4):cases.append((FAMILY_FUNCTIONS[4],f'ascii-m{mode}-{width}-char{character}-x{x}',mode,width,height,[x,height-16,character],('ascii',A if mode else B,x,height-16,character)))
    assert len(cases)==140
    return cases
def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('three caller-owned pixel implementations required')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for c in contexts:
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('exact pixel context required')
        if c['fresh_hardware_family']!=LABEL or set(c['breakpoints'])!={STOP}:raise ValueError('pixel family/STOP differs')
    spec=contexts[0]['profile'];assert all(c['profile']is spec for c in contexts)
    table={f['name']:f for f in spec['functions']}
    for name,start,end,result in CONTRACTS:
        f=table[name]
        assert(int(f['start'],0),int(f['end'],0),f['source'],f['return'])==(start,end,'input_calibration_pixels.c',result)
    out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];extra=[];records=[];counts=collections.Counter();primary=None;traces=[]
    try:
        for g,c in zip(guests,contexts):
            assert not hasattr(g,'gui_lifecycle_inputs');saved.append((g,dict(vars(g))))
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
            extra.append((g,g.remote.read(ARENA,ARENA_BYTES)))
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup,gzip.open(out/'raw-three-way.jsonl.gz','wt',encoding='utf8')as rawlog:
            frame=frames(adapters,lookup,spec,contexts)
            for i,g in enumerate(adapters):
                trace=CalibrationPixelsRemote(g.remote,lookup[i],frame[i],FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS)
                trace.guards(({lookup[0][f['name']]for f in spec['functions']}if i else set())|{0x14,0x74,0x1584,0x200867c,0x200881e,0x2008950,0x20092ca})
                for vector in(42,64,70):
                    target=U(g.remote,0x2000000+vector*4);trace.negative.add(target);trace.add(target)
                g.remote=trace;traces.append(trace);cleanup.callback(trace.close)
            sprite=bytes((k*37+0x59)&255 for k in range(72));font=config.SOURCE.read_bytes()[64+0x9e1d4:64+0x9e1d4+4096];assert len(font)==4096
            for subject,label,mode,width,height,args,action in all_cases():
                values=[];rawrows=[]
                fixture=bytearray(bytes([0xa6])*ARENA_BYTES);fixture[A-ARENA:A-ARENA+9600]=bytes([0xaa])*9600;fixture[B-ARENA:B-ARENA+9600]=bytes([0x55])*9600;fixture[SOURCE-ARENA:SOURCE-ARENA+72]=sprite
                expected=bytearray(fixture)
                if action[0]=='clear':expected[B-ARENA:B-ARENA+9600]=b'\xff'*9600
                elif action[0]=='fill':
                    _,dest,x,y,w,h,color=action
                    for row in range(y,y+h):
                        for col in range(x,x+w):put_pixel(expected,dest,width,col,row,color)
                elif action[0]=='mono':
                    _,dest,x,y,inversion,font_size=action
                    for row in range(font_size):
                        for col in range(font_size):
                            bit=(sprite[row*((font_size+7)//8)+col//8]>>(7-col%8))&1;shade=(inversion>>(6-2*(col&3)))&3
                            put_pixel(expected,dest,width,x+col,y+row,shade if bit else shade^3)
                else:
                    _,dest,x,y,character=action
                    for row in range(16):
                        for col in range(8):put_pixel(expected,dest,width,(x//4)*4+col,y+row,0 if font[character*16+row]&(128>>col)else 3)
                for i,g in enumerate(adapters):
                    trace=traces[i];assert not trace.active and not trace.watches
                    trace.retired=[];trace.dmas=[];trace.rows=[];trace.current=None;trace.raw_normalizations=[];trace.standalone_DMA=[]
                    initialize(g,lookup[i],spec,i)
                    # Explicit stable quiescent physical input domain. Actual
                    # copy IE/MMIO logic still runs; no IRQ result is supplied.
                    g.remote.write(0x40270,bytes(8));g.remote.write(0x40280,b'\xff'*8);g.remote.write(0x402c8,b'\0')
                    assert not(U(g.remote,DMA+12)&1);g.remote.write(DMA,bytes(16));g.remote.write(0x4029a,b'\0')
                    g.remote.write(ARENA,fixture);g.remote.write(0x2268098,W(A,B));g.remote.write(0x23806d0,W(mode,width,height));g.remote.write(STATE,bytes(140))
                    before=len(trace.real_entries);result,calls=g.run(lookup[i][subject],args);assert not calls and result==(0 if subject==MONO else None)
                    arena=g.remote.read(ARENA,ARENA_BYTES);assert arena==expected,(label,i,'mathematical pixel or arena guard mismatch')
                    assert not trace.active and not trace.watches and all(o['retired_after_DMA_complete']for o in trace.retired)
                    state=g.remote.read(STATE,140);dma=g.remote.read(DMA,16)
                    value=dict(result=result,arena_sha256=hashlib.sha256(arena).hexdigest(),row_state=trace.normalize(STATE,state).hex(),DMA=trace.normalize(DMA,dma).hex(),display_globals=g.remote.read(0x23806d0,12).hex(),display_buffers=g.remote.read(0x2268098,8).hex(),DMA_trigger=g.remote.read(0x4029a,1).hex())
                    entry=trace.real_entries[before:];assert sum(e['function']==subject for e in entry)==1
                    rawrow=dict(label=label,implementation=i,args=args,value=value,actual_entries=entry,raw_row_state=state.hex(),raw_DMA=dma.hex(),actual_frames=trace.retired,DMA_lifetimes=trace.dmas,clear_DMA=trace.standalone_DMA,exact_pointer_identities=trace.raw_normalizations)
                    rawlog.write(json.dumps(rawrow)+'\n');rawlog.flush();rawrows.append(rawrow);values.append(value)
                if values[1:]!=values[:1]*2:
                    (out/'first-difference.json').write_text(json.dumps(dict(label=label,values=values),indent=2)+'\n');raise AssertionError(label+' state differs')
                records.append(dict(function=subject,label=label,digest=hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()));counts[subject]+=1
                print('CALIBRATION_PIXELS_PASS',len(records),label,flush=True)
            entrycounts=[dict(collections.Counter(e['function']for e in t.real_entries))for t in traces]
            assert entrycounts[1:]==entrycounts[:1]*2
            assert all(entrycounts[0].get(name,0)>0 for name in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS)
            (out/'actual-provider-entry-counts.json').write_text(json.dumps(entrycounts,indent=2)+'\n')
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for g,data in reversed(extra):
            try:g.remote.write(ARENA,data);assert g.remote.read(ARENA,ARENA_BYTES)==data
            except BaseException as e:errors.append(repr(e))
        for g,namespace in reversed(saved):
            try:
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        (out/'caller-extra-lease.json').write_text(json.dumps(dict(primary_error=primary,errors=errors,restored=not errors),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return dict(result='PASS',cases=records,case_count=len(records),function_calls=sum(counts.values()),per_function=dict(counts),intentional_differences=[],actual_provider_entry_counts=entrycounts,mathematical_pixel_reference=True,actual_row_and_DMA_providers=True,source_object_bytes=[62,144],hardware_touch_or_full_calibration_accepted=False,physical_device=False,NAND_opened=False)
