"""Caller-owned remaining physical2bpp/GAL transfer oracle. No guest creation."""
from pathlib import Path
from contextlib import contextmanager
import collections,gzip,hashlib,json,struct
from test_c_recovery import ROOT,config,STOP,STACK
from test_system_c import RET
from native_flow import Image
from oracle_module_ownership import validate_live_module_pair
from typed_rom_callbacks import validated_callback_slots
from gui_gal_remaining_trace import TraceRemote,TaskGuest,read_frame,READ,HW,U,W
FAMILY_FUNCTIONS=('native_gui_packed2_ReadPackedRow','native_gui_packed2_PutImageArea','native_gui_fb2_PutImageArea','native_gui_fb2_PutHLine','native_gui_fb2_GetHLine','native_gui_fb2_PutVLine','native_gui_fb2_GetVLine','native_gui_fb2_GetBox','native_gui_gal_GetPalette','native_gui_gal_SetPalette','native_gui_gal_GetBox','native_gui_gal_PutHLine','native_gui_gal_GetHLine','native_gui_gal_PutVLine','native_gui_gal_GetVLine','native_gui_gal_PutImageArea','native_gui_gal_PutSubImageArea')
FAMILY_FUNCTIONS+=('native_gui_packed2_ReadBits','native_gui_packed2_WritePackedRow')
VOID_CONTRACTS=(READ,'native_gui_packed2_PutImageArea','native_gui_packed2_WritePackedRow','native_gui_fb2_PutHLine','native_gui_fb2_GetHLine','native_gui_fb2_PutVLine','native_gui_fb2_GetVLine','native_gui_fb2_GetBox')
SOURCE_GROUP=('gui_fb2_remaining.c','gui_gal_transfer.c')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={} # Frozen only after the terminal full normal-domain run.
BASE=0x2740000;HEAP=0x2750000;BUF=BASE;IMAGE=BASE+0x1000;OUT=BASE+0x4000;GC=0x238019c
FRONT=0x3c2580;SHADOW=0x3c0000;SDK_ADDRESS=0x26d0000
RANGES=((BASE,0x30000),(0x2380000,0x15978),(0x2268000,0x300),(0x2292500,0x2000),(0x2319e00,0x9d0),(0x3c0000,0x4b20),(0x48230,16),(0x4029a,1),(SDK_ADDRESS,0x1200),(STACK-0x2000,0x3100),(STOP,2),(RET,2))

def _metadata(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('three actual caller-owned guests required')
    with gzip.open(ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    inputs=[g.gal_remaining_inputs for g in guests];spec=inputs[0]['profile'];functions={f['name']:f for f in spec['functions']}
    sdk_pins=json.loads((ROOT/'firmware-rebuild/tests/fixtures/gui-gal-remaining-sdk.json').read_text())
    if not set(FAMILY_FUNCTIONS)<=functions.keys():raise ValueError('incomplete remaining transfer provider family')
    body=config.SOURCE.read_bytes()[64:];native=Image(body,0x2000000,0x2000e54,0x2099016,op)
    slots=validated_callback_slots(body,0x2000000,spec,native)
    fields={a:r for a,r in slots.items()if r['table_kind']=='GAL_GC_framebuffer_initialization'}
    frames=[]
    for i,(g,row)in enumerate(zip(guests,inputs)):
        if set(row)!={'profile','module','existing_breakpoints','SDK'}or row['profile']!=spec:raise ValueError('exact read-only transfer inputs required')
        if STOP not in row['existing_breakpoints']:raise ValueError('caller must own STOP')
        if hashlib.sha256(row['SDK']['binary']).hexdigest()!=sdk_pins['binary_sha256']or row['SDK']['symbols']!=sdk_pins['symbols']:raise ValueError('actual pinned SDK callback caller bytes/symbols differ')
        module=row['module']
        for name,f in functions.items():
            expected=int(module['symbols'][name]if module else f['start'],16)
            if lookup[i][name]!=expected:raise ValueError('actual provider namespace differs: '+name)
        if i==0:
            if module is not None:raise ValueError('factory module must be None')
            memory=native
        else:
            start=int(module['address'],16);end=start+module['bytes']
            if any(start<a+n and a<end for a,n in RANGES):raise ValueError('module collides with owned transfer fixture')
            raw=g.remote.read(start,module['bytes']);assert hashlib.sha256(raw).hexdigest()==module['sha256']
            memory=Image(raw,start,start,end,op)
        frames.append(read_frame(memory,lookup[i][READ]))
    validate_live_module_pair(guests[1:],[r['module']for r in inputs[1:]],lookup[1:])
    return spec,fields,frames

@contextmanager
def owned(guests,lookup,out):
    spec,fields,frames=_metadata(guests,lookup);saved=[];adapters=[];receipts=[];primary=None
    roles=(*FAMILY_FUNCTIONS,HW,'native_gui_gal_InitOutput','native_gui_gc_Open','native_gui_fb2_SetPalette','native_gui_fb2_GetPalette')
    native={f['name']:int(f['start'],16)for f in spec['functions']}
    try:
        for i,g in enumerate(guests):
            assert U(g.remote,0x4823c)&1==0,'caller DMA must be inactive'
            snapshot=(g,g.remote.regs(),[(a,g.remote.read(a,n))for a,n in RANGES]+[(a,g.remote.read(a,4))for a in fields],dict(vars(g)))
            saved.append(snapshot)
            for at,row in fields.items():
                before=U(g.remote,at);expected=lookup[i][row['provider']]
                if i==2:
                    assert before==int(row['original_target'],16),'moved Data1 input requires the factory ROM source'
                else:assert before==expected,'actual factory/linked ROM field differs; linked backfill forbidden'
                receipts.append({'guest':i,'ROM':hex(at),'RAM':row['native_consumer_proof']['initialized_RAM_address'],'provider':row['provider'],'before':hex(before),'actual':hex(U(g.remote,at)),'moved_Data1_typed_source_only':i==2})
            sdk=g.gal_remaining_inputs['SDK'];g.remote.write(SDK_ADDRESS,sdk['binary'])
            trace=TraceRemote(g.remote,lookup[i],native.values()if i else(),frames[i],g.gal_remaining_inputs['existing_breakpoints'],roles)
            void={lookup[i][f['name']]for f in spec['functions']if f['return']=='void'}
            adapters.append(TaskGuest(g,trace,void))
        yield adapters,spec,fields
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for a in adapters:
            try:a.remote.close()
            except BaseException as e:errors.append(repr(e))
        for g,regs,regions,namespace in reversed(saved):
            try:
                for a,b in reversed(regions):g.remote.write(a,b)
                g.remote.setregs(regs)
                assert g.remote.regs()==regs
                for a,b in regions:assert g.remote.read(a,len(b))==b,('scope restore',hex(a))
                assert vars(g).keys()==namespace.keys()and all(vars(g)[n]is v for n,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        Path(out).mkdir(parents=True,exist_ok=True)
        (Path(out)/'ownership-and-ROM-inputs.json').write_text(json.dumps({'result':'PASS_RESTORED'if not errors else'RESTORATION_FAILURE','primary_error':primary,'cleanup_errors':errors,'ROM_inputs':receipts,'frames':frames,'caller_namespace_and_21regs_and_all_RAM_restored':not errors},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)

def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter();raw=[]
    with owned(guests,lookup,out)as(gs,spec,fields):
        functions={f['name']:f for f in spec['functions']};original={int(f['start'],16):f['name']for f in spec['functions']}
        sdk=guests[0].gal_remaining_inputs['SDK'];symbols=sdk['symbols']
        def initialize(shadow=0,clip=(0,0,159,239)):
            for i,g in enumerate(gs):
                assert not g.remote.active and not g.remote.watch
                g.remote.entries=[];g.remote.dmas=[];g.remote.retired=[];g.remote.normalizations=[]
                g.remote.write(BASE,b'\xa5'*0x30000)
                from initialized_data_state import run_initialized_data
                run_initialized_data(g,lookup[i],spec,guests[i].gal_remaining_inputs['module'],i)
                for at,row in fields.items():assert U(g.remote,int(row['native_consumer_proof']['initialized_RAM_address'],16))==lookup[i][row['provider']]
                g.remote.write(0x23806d4,W(160)+W(240));cb=0x2319ef4;g.remote.write(cb,W(cb)+W(cb)+W(0x101));g.remote.write(0x2319e00,bytes(2))
                assert g.run(lookup[i]['native_heap_init'],[HEAP,HEAP+0xf000])[0]==0
                assert g.run(lookup[i]['native_gui_gal_InitOutput'],[])[0]==1
                assert U(g.remote,0x22925c0)==GC and U(g.remote,GC+68)==FRONT
                g.remote.write(0x22932ec,W(shadow));g.run(lookup[i]['native_gui_gal_SetClipping'],[GC,*clip])
                g.remote.write(SHADOW,bytes((n*37+(n>>5))&255 for n in range(0x4b20)))
                g.remote.write(BUF,bytes((n*13+7)&255 for n in range(1024)))
                g.remote.write(OUT,b'\xa5'*0xc000)
                header=bytearray(16);struct.pack_into('<2H',header,8,32,32)
                g.remote.write(IMAGE,header+bytes((n*19+3)&255 for n in range(32*8+64)))
                g.remote.write(0x48230,bytes(16));g.remote.entries=[];g.remote.dmas=[];g.remote.retired=[]
        def case(name,args,label,*,SDK=None,shadow=0,clip=(0,0,159,239),setup=(),reset=True,clip_enabled=True):
            if reset:initialize(shadow,clip)
            values=[];traces=[]
            for i,g in enumerate(gs):
                (out/'active-case.json').write_text(json.dumps({'function':name,'label':label,'guest':i,'completed':len(records)})+'\n')
                for at,data in setup:g.remote.write(at,data)
                if not clip_enabled:g.run(lookup[i]['native_gui_gal_DisableClipping'],[GC])
                address=int(symbols[SDK],16)if SDK else lookup[i][name]
                before_entries=len(g.remote.entries)
                v,e=g.run(address,[n&0xffffffff for n in args]);assert not e
                trace=g.remote.serializable();traces.append(trace)
                assert any(r['function']==name for r in trace['entries'][before_entries:]),'declared subject body was not entered'
                if name in ('native_gui_gal_GetPalette','native_gui_gal_SetPalette'):
                    method='native_gui_fb2_'+name.rsplit('_',1)[1]
                    rows=[r for r in trace['entries']if r['function']==method]
                    assert rows and rows[-1]['registers'][6:10]==[n&0xffffffff for n in args]
                gc=bytearray(g.remote.read(GC,168))
                for off in range(72,168,4):
                    word=int.from_bytes(gc[off:off+4],'little');expected_original=U(gs[0].remote,GC+off)
                    if expected_original in original:
                        provider=original[expected_original];assert word==lookup[i][provider],('GC method identity',off,provider)
                        gc[off:off+4]=W(expected_original)
                    else:assert word==expected_original,('unclassified GC field',off)
                mem=[g.remote.normalize(a,g.remote.read(a,n)).hex()for a,n in ((SHADOW,0x4b20),(OUT,0xc000),(BUF,1024),(IMAGE,512),(0x48230,16),(0x231a790,20))]
                values.append({'return':v,'GC':gc.hex(),'memory':mem,'DMA':g.remote.dma_events(0)})
            if values[1:]!=values[:1]*2:
                (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'values':values},indent=2)+'\n');raise AssertionError((name,label))
            record={'function':name,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()};records.append(record);counts[name]+=1;raw.append({'record':record,'guests':traces})
            (out/'progress.json').write_text(json.dumps(records,indent=2)+'\n')
            if len(records)%25==0:print('remaining GAL2bpp strict PASS',len(records),flush=True)
        # Finite valid physical rows, with explicit readable source padding.
        for x in range(4):
            for width in (1,2,3,4,7,16,31,64,160):
                if x+width>160:continue
                for y in (0,8,239):case(READ,[FRONT,x,y,width,OUT],f'packed-read-{x}-{y}-{width}')
        for name in ('native_gui_fb2_PutHLine','native_gui_fb2_GetHLine'):
            for x in range(4):
                for width in (1,4,7,31,80):
                    for shadow in (0,1):case(name,[GC,x,10,width,OUT if 'Get'in name else BUF],f'H-{x}-{width}-{shadow}',SDK='sdk_gc_'+name.rsplit('_',1)[1],shadow=shadow)
        for phase in range(8):
            for bits in range(1,9):case('native_gui_packed2_ReadBits',[BUF,BUF+900,BUF+902,bits],f'bits-{phase}-{bits}',setup=((BUF+900,bytes([phase])),(BUF+902,bytes([3,0]))))
        for x in range(4):
            for width in (1,4,7,31):
                for phase in (0,1,7):case('native_gui_packed2_WritePackedRow',[FRONT,x,12,width,BUF,phase],f'packed-write-{x}-{width}-{phase}')
        for name in ('native_gui_fb2_PutVLine','native_gui_fb2_GetVLine'):
            for x in (0,1,3,4,79,159):
                for y in (0,13):
                    for height in (1,3,16,80):case(name,[GC,x,y,height,OUT if 'Get'in name else BUF],f'V-{x}-{y}-{height}',SDK='sdk_gc_'+name.rsplit('_',1)[1],shadow=int('Put'in name))
        for x in range(4):
            for width in (1,3,7,31,160):
                if x+width>160:continue
                for height in (1,3,20):case('native_gui_fb2_GetBox',[GC,x,4,width,height,OUT,width+3],f'physical-box-{x}-{width}-{height}',SDK='sdk_gc_GetBox')
        for x in (8,9,11,12,18):
            for width in (1,4,9,24):
                for height in (1,4):case('native_gui_packed2_PutImageArea',[FRONT,x,10,width,height,IMAGE+16,8,10,32],f'packed-image-{x}-{width}-{height}')
        for x in range(4):
            for shadow in (0,1):case('native_gui_fb2_PutImageArea',[GC,8+x,10,9,4,IMAGE+16,8,10,32],f'physical-image-{x}-{shadow}',SDK='sdk_gc_PutImageArea',shadow=shadow)
        for name in ('native_gui_gal_GetPalette','native_gui_gal_SetPalette'):
            for count in (0,1,4,16,256):case(name,[GC,0,count,OUT],f'palette-{count}',SDK='sdk_gal_'+name.rsplit('_',1)[1])
        for name in ('native_gui_gal_GetHLine','native_gui_gal_GetVLine'):
            for width in (-1,0,1,4):case(name,[GC,5,7,width,OUT],f'original-status-stub-{width}',SDK='sdk_gal_'+name.rsplit('_',1)[1])
        for name in ('native_gui_gal_PutHLine','native_gui_gal_PutVLine'):
            for x,y,length in ((0,10,16),(4,7,1),(29,15,8),(31,15,4),(8,41,4),(5,10,25),(0,8,80)):
                for shadow in (0,1):case(name,[GC,x,y,length,BUF],f'GAL-clipped-line-{x}-{y}-{length}-{shadow}',SDK='sdk_gal_'+name.rsplit('_',1)[1],shadow=shadow,clip=(4,7,30,40))
        for x,y,w,h in ((0,0,1,1),(3,4,31,3),(-2,4,8,3),(4,-1,8,3),(152,4,16,3),(4,235,8,8)):
            case('native_gui_gal_GetBox',[GC,x,y,w,h,OUT],f'GAL-getbox-{x}-{y}-{w}-{h}',SDK='sdk_gal_GetBox')
        for name in ('native_gui_gal_PutImageArea','native_gui_gal_PutSubImageArea'):
            for x,y,w,h in ((8,10,16,8),(3,4,12,6),(-2,10,12,4),(8,-1,16,5),(29,15,8,4),(31,15,4,4)):
                for shadow in (0,1):
                    args=[GC,x,y,w,h,IMAGE]+([1,1]if 'Sub'in name else [])
                    case(name,args,f'GAL-image-{x}-{y}-{w}-{h}-{shadow}',SDK='sdk_gal_'+name.rsplit('_',1)[1],shadow=shadow,clip=(4,7,30,40))
        for name in ('native_gui_gal_PutHLine','native_gui_gal_PutVLine'):
            case(name,[GC,8,10,8,BUF],'GAL-clipping-disabled',SDK='sdk_gal_'+name.rsplit('_',1)[1],clip_enabled=False)
        for name in ('native_gui_gal_PutImageArea','native_gui_gal_PutSubImageArea'):
            case(name,[GC,8,10,8,4,IMAGE]+([1,1]if 'Sub'in name else []),'GAL-image-clipping-disabled',SDK='sdk_gal_'+name.rsplit('_',1)[1],clip_enabled=False)
        case(READ,[FRONT,1,21,31,OUT],'consecutive-packed-read-first')
        case(READ,[FRONT,3,22,64,OUT+64],'consecutive-packed-read-next',reset=False)
    result={'result':'PASS','case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'input_domain_observations':[],'scope':'normal physical2bpp and actual SDK indirect callers; original unsupported GAL read-line stubs retained; every selected pixel/buffer/MMIO byte strict except qualified64B retired DMA source identity'}
    with gzip.open(out/'cases.json.gz','wt')as f:json.dump(records,f)
    with gzip.open(out/'actual-entry-and-DMA-ledger.json.gz','wt')as f:json.dump(raw,f)
    (out/'validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n')
    return result
