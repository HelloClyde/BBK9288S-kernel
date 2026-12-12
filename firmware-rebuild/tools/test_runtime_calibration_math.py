"""Three-point solver and raw double absolute in caller-owned fresh guests.

Only bounded valid u16 sample arrays/data sentinels are inputs. The product
executes its actual soft arithmetic. No sampling, low IRAM code, power path,
callback, result register or post-call calibration word is modeled.
"""
from contextlib import ExitStack
from pathlib import Path
from fractions import Fraction
import collections,gzip,hashlib,json,struct
from test_c_recovery import STACK,STOP
from test_system_c import RET
from gui_combo_edit_scope import _Guest,_Remote
from test_runtime_bitmap_expand import Entries
from oracle_module_ownership import _require,validate_live_module_pair
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from link_c_module import validate_provider_imports
FAMILY_FUNCTIONS=('native_input_ComputeCalibration','native_runtime_DoubleAbsolute')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='calibration_math_inputs'
LABEL='Input_calibration_math2'
DEPENDENCIES=('native_soft_int_to_float','native_soft_float_to_double','native_soft_double_mul','native_soft_double_to_float','native_soft_double_compare_wrapper_2','native_soft_float_add','native_soft_float_sub','native_soft_float_mul','native_soft_float_div','native_soft_float_compare_wrapper_4')
REQUIRED_C_PROVIDERS=DEPENDENCIES
INPUT=0x2740100
RAM=((INPUT-32,128),(0x2292300,64),(0x3fc0,32),(STACK-4096,4608),(RET,2))
SENTINEL=bytes((k*53+0x79)&255 for k in range(32))
ABS_WORDS=(0,1,0x8000000000000000,0x8000000000000001,0x3ff0000000000000,0xbff0000000000000,0x4080000000000000,0xc080000000000000,0x7ff0000000000000,0xfff0000000000000,0x7ff8000012345678,0xfff8000012345678,0x7ff0000000000001,0xfff0000000000001,0x000fffffffffffff,0x800fffffffffffff,0x0010000000000000,0x8010000000000000,0x7fefffffffffffff,0xffefffffffffffff)
def point_cases():
    rows=[]
    for base in(0,17,32760,50000):
        for sx in(2047,2048,2049,2304):
            for sy in(2111,2112,2113,2400):
                rows.append((f'threshold-base{base}-dx{sx}-dy{sy}',((base,base),(base+sx,base+sy),(base+sx*2,base+sy*2))))
    for rx in(0,1):
        for ry in(0,1):
            for shift in(0,-511,-512,-513,511,512,513):
                xs=[1000,5000+shift,9000];ys=[2000,6000,10000]
                if rx:xs.reverse()
                if ry:ys.reverse()
                rows.append((f'residual-x-{shift}-reverse{rx}{ry}',tuple(zip(xs,ys))))
    for shift in(-511,-512,-513,511,512,513):
        rows.append((f'residual-y-{shift}',((1000,2000),(5000,6000+shift),(9000,10000))))
    rows += [
        ('u16-full-range',((0,0),(32767,32767),(65535,65535))),
        ('u16-sign-cross',((30000,30000),(34096,34096),(38192,38192))),
        ('u16-descending',((65535,65535),(32767,32767),(0,0))),
        ('nonmonotonic-x',((1000,1000),(7000,5000),(3000,9000))),
        ('nonmonotonic-y',((1000,1000),(5000,7000),(9000,3000))),
        ('all-equal-nonzero',((3000,3000),(3000,3000),(3000,3000))),
        ('short-x',((1000,2000),(1100,6000),(1200,10000))),
        ('short-y',((1000,2000),(5000,2100),(9000,2200)))]
    assert len(rows)==106
    return rows
CASE_COUNT=len(ABS_WORDS)+len(point_cases())
EXPECTED_COUNTS={'exercise':{'cases':CASE_COUNT,'function_calls':CASE_COUNT}}
def f32(value):return struct.unpack('<f',struct.pack('<f',value))[0]
def word(value):return struct.unpack('<I',struct.pack('<f',value))[0]
def truncate32(value):
    """Finite bounded factory arithmetic discards low mantissa bits.

    In particular DIV1's 25 quotient bits and final shifts do not implement
    IEEE nearest-even rounding. This is an independent rational reference,
    not a copied original/C result or a tolerance/normalization rule.
    """
    exact=Fraction(value);nearest=f32(float(exact));bits=word(nearest)
    if abs(Fraction(nearest))>abs(exact):bits-=1
    return struct.unpack('<f',struct.pack('<I',bits))[0]
def reference(points):
    xs=[p[0]for p in points];ys=[p[1]for p in points]
    if abs(f32(f32(xs[0]+xs[2]-2*xs[1])*0.5))>512:return None
    if abs(f32(f32(ys[0]+ys[2]-2*ys[1])*0.5))>512:return None
    x01=truncate32(Fraction(abs(xs[0]-xs[1]),64));x12=truncate32(Fraction(abs(xs[1]-xs[2]),64))
    y01=truncate32(Fraction(abs(ys[0]-ys[1]),96));y12=truncate32(Fraction(abs(ys[1]-ys[2]),96))
    sx=truncate32(Fraction(truncate32(Fraction(x01)+Fraction(x12)))/2)
    sy=truncate32(Fraction(truncate32(Fraction(y01)+Fraction(y12)))/2)
    return None if sx<32 or sy<22 else(word(sx),word(sy),xs[1],ys[1])
def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('three caller-owned implementations required')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise calibration context required')
        if c['fresh_hardware_family']!=LABEL or set(c['breakpoints'])!={STOP}:raise ValueError('calibration family/STOP differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('calibration owner order differs')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('calibration profile identity differs')
    for i,c in enumerate(contexts):
        table=original_provider_symbols(spec)if c['module']is None else selected_C_provider_symbols(spec,{**c['module']['symbols'],**c['module'].get('CPU_labels',{}),**c['module'].get('C_support',{})})
        if lookup[i]!=expand_provider_aliases(spec,table):raise ValueError('foreign calibration namespace')
        if c['module']:
            base=int(c['module']['address'],0);end=base+c['module']['bytes']
            if any(base<a+n and a<end for a,n in RAM):raise ValueError('calibration input overlaps live module')
    table={f['name']:f for f in spec['functions']}
    for name,start,end,source,result in((FAMILY_FUNCTIONS[0],0x2008bb4,0x2008f86,'input_calibration_math.c','unsigned'),(FAMILY_FUNCTIONS[1],0x20954b0,0x20954ba,'runtime_double_absolute.c','unsigned long long')):
        row=table.get(name)
        if row is None or(int(row['start'],0),int(row['end'],0),row['source'],row['return'])!=(start,end,source,result):raise ValueError('calibration exact body/ABI differs')
        if name in spec['imports']:raise ValueError('subject left as native numeric import')
    validate_provider_imports(spec)
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    return spec,contexts
def exercise(guests,lookup,out):
    spec,contexts=validate(guests,lookup);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    saved=[];records=[];counts=collections.Counter();traces=[];primary=None
    try:
        with ExitStack()as cleanup,gzip.open(out/'raw-three-way.jsonl.gz','wt',encoding='utf8')as raw:
            active=[]
            for i,g in enumerate(guests):
                namespace=dict(vars(g));regs=list(g.remote.regs());memory=[(a,g.remote.read(a,n))for a,n in RAM]
                remote=_Remote(g.remote,contexts[i]['breakpoints']);saved.append((g,remote,namespace,regs,memory))
                negative=({lookup[0][f['name']]for f in spec['functions']}if i else set())|{0x14,0x74,0x1584,0x200867c,0x200881e,0x2008950,0x20092ca}
                names={lookup[i][name]:name for name in FAMILY_FUNCTIONS+DEPENDENCIES}
                trace=Entries(remote,names,negative);traces.append(trace);cleanup.callback(trace.close);active.append(_Guest(g,trace))
            def compare(subject,label,args,expected,points=None):
                values=[]
                for i,g in enumerate(active):
                    input_bytes=bytearray(bytes([0xa6])*128)
                    if points is not None:struct.pack_into('<6H',input_bytes,32,*(v for p in points for v in p))
                    g.remote.write(INPUT-32,input_bytes)
                    g.remote.write(0x2292300,bytes([0x39])*64);g.remote.write(0x3fc0,SENTINEL)
                    before=len(traces[i].events);value,events=g.run(lookup[i][subject],args);assert not events
                    result=(g.remote.regs()[5]<<32)|value if subject==FAMILY_FUNCTIONS[1]else value
                    calibration=g.remote.read(0x2292300,64);boot=g.remote.read(0x3fc0,32)
                    observation=dict(result=result,calibration=calibration.hex(),boot=boot.hex(),sample_and_guards=g.remote.read(INPUT-32,128).hex())
                    entries=traces[i].events[before:]
                    raw.write(json.dumps(dict(label=label,implementation=i,args=args,value=observation,actual_entries=entries,mathematical_reference=expected))+'\n');raw.flush()
                    # The original 6-byte SUB footprint flips R7's sign and
                    # falls straight into ADD. The recovered SUB inlines that
                    # shared policy, so its internal ADD is not a public entry.
                    # Prove that precise original edge for every invocation;
                    # keep raw events and compare all public results exactly.
                    if i==0:
                        for j,e in enumerate(entries):
                            if e['function']=='native_soft_float_sub':
                                following=entries[j+1]
                                assert following['function']=='native_soft_float_add'and following['SP']==e['SP']
                                assert following['args'][0]==e['args'][0]and following['args'][1]==e['args'][1]^0x80000000
                    want_cal=bytearray(bytes([0x39])*64);want_boot=bytearray(SENTINEL)
                    if subject==FAMILY_FUNCTIONS[0]and expected is not None:
                        sx,sy,x,y=expected;struct.pack_into('<II',want_cal,24,sx,sy);struct.pack_into('<HHII',want_boot,12,x,y,sx,sy)
                    assert result==(expected if subject==FAMILY_FUNCTIONS[1]else int(expected is not None)),(label,i,'return',hex(result),expected)
                    assert calibration==want_cal and boot==want_boot,(label,i,'calibration commit/guard mismatch')
                    assert g.remote.read(INPUT-32,128)==input_bytes,(label,i,'sample or surrounding bytes changed')
                    assert sum(e['function']==subject for e in entries)==1
                    values.append(observation)
                if values[1:]!=values[:1]*2:
                    (out/'first-difference.json').write_text(json.dumps(dict(label=label,values=values),indent=2)+'\n');raise AssertionError(label+' differs')
                records.append(dict(function=subject,label=label,digest=hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()));counts[subject]+=1
                print('CALIBRATION_MATH_PASS',len(records),label,flush=True)
            for value in ABS_WORDS:compare(FAMILY_FUNCTIONS[1],f'absolute-{value:016x}',[value&0xffffffff,value>>32],value&0x7fffffffffffffff)
            for label,points in point_cases():compare(FAMILY_FUNCTIONS[0],label,[INPUT],reference(points),points)
            actual=[dict(collections.Counter(e['function']for e in t.events))for t in traces]
            assert actual[1]==actual[2]
            for name in FAMILY_FUNCTIONS+DEPENDENCIES:
                expected_count=actual[1].get(name,0)
                if name=='native_soft_float_add':expected_count+=actual[0].get('native_soft_float_sub',0)
                assert actual[0].get(name,0)==expected_count,(name,'entry edge accounting differs')
            assert all(actual[0].get(name,0)>0 for name in FAMILY_FUNCTIONS+DEPENDENCIES)
            (out/'actual-provider-entry-counts.json').write_text(json.dumps(actual,indent=2)+'\n')
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for g,r,namespace,regs,memory in reversed(saved):
            try:
                r.cleanup()
                for a,data in reversed(memory):g.remote.write(a,data)
                g.remote.setregs(regs);assert list(g.remote.regs())==regs
                for a,data in memory:assert g.remote.read(a,len(data))==data
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        (out/'caller-lease.json').write_text(json.dumps(dict(primary_error=primary,errors=errors,restored=not errors),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return dict(result='PASS',cases=records,case_count=len(records),function_calls=sum(counts.values()),per_function=dict(counts),intentional_differences=[],actual_provider_entry_counts=actual,mathematical_reference_checked=True,sampling_or_low_IRAM_executed=False,physical_device=False,NAND_opened=False)
