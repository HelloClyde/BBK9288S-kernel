"""Complete soft FP31: 20498 strict full21 primitive equality cases.

Entry ABI is captured directly through remote registers, including PSR/ALR/AHR.
Caller supplies three stopped guests and per-guest symbol addresses. No NAND,
GUI, private profile, source snapshot or hidden module loader is used here.
"""
from soft_oracle_common import *
FAMILY_FUNCTIONS=tuple('native_soft_'+name for name,start,end in ROWS)
VOID_CONTRACTS=('native_soft_normalize64',)
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':20498,'function_calls':20498}}
def inputs(name,rng,random_cases):
    cases=[]
    def make(args=(),normal=None,label=''):
        v=[rng.getrandbits(32)for _ in range(21)];v[17]=rng.getrandbits(16)
        v[6:6+len(args)]=args
        if normal:v[12],v[13]=normal
        cases.append((v,label))
    if name=='normalize64':
        words=[0,1,2,3,0xff,0x100,0x10000,0xffffff,0x1000000,0x7fffffff,0x80000000,0xffffffff]
        for hi in words:
            for lo in words:
                if hi or lo:make(normal=(hi,lo),label='normalizer-extreme')
        for bit in range(64):make(normal=((1<<bit)>>32,(1<<bit)&0xffffffff),label='normalizer-every-bit')
        for i in range(random_cases):
            hi=rng.getrandbits(32)if i&1 else 0;lo=rng.getrandbits(32)or 1
            make(normal=(hi,lo),label='normalizer-random')
    elif name in ['double_to_int','double_to_float','double_neg']:
        for a in DOUBLES+[rng.getrandbits(64)for _ in range(random_cases)]:make(words64(a),label='double-unary')
    elif name.startswith('int_to_'):
        for a in [0,1,2,3,7,255,0x7fffffff,0x80000000,0xffffffff,0x1000001,0x1000003]+[rng.getrandbits(32)for _ in range(random_cases)]:
            make([a],label='int-conversion')
    elif name in ['float_to_int','float_to_double','float_neg']:
        for a in FLOATS+[rng.getrandbits(32)for _ in range(random_cases)]:make([a],label='float-unary')
    elif name.startswith('double_'):
        for a in DOUBLES:
            for b in DOUBLES:make(words64(a)+words64(b),label='double-boundary-cross')
        for _ in range(random_cases):make(words64(rng.getrandbits(64))+words64(rng.getrandbits(64)),label='double-random')
    else:
        for a in FLOATS:
            for b in FLOATS:make([a,b],label='float-boundary-cross')
        for _ in range(random_cases):make([rng.getrandbits(32),rng.getrandbits(32)],label='float-random')
    return cases

def words64(x):return [x&0xffffffff,x>>32]

def _exercise(guests,lookup,out,selection,random_cases=512,case_factory=inputs):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rng=random.Random(9288351);records=[];counts=collections.Counter();boundaries=[]
    for name,start,end in ROWS:
        if name not in selection:continue
        symbol='native_soft_'+name
        for index,(v,label)in enumerate(case_factory(name,rng,random_cases)):
            results=[]
            for i,g in enumerate(guests):
                result=invoke(g,lookup[i][symbol],v,guard_normalizer=i==0)
                if result['normalizer_zero_path_intercepted_not_claimed_returned']:
                    boundaries.append({'function':symbol,'label':label,'before':v,'native_boundary':result})
                    break
                active=g.remote.read(STACK+4,0xfc)
                assert active==b'\xa5'*0xfc,'active caller stack changed'
                results.append({'registers':result['after'],'active_caller_stack':active.hex()})
            if len(results)!=3:continue
            if not results[0]==results[1]==results[2]:
                differences=[{'implementation':i,'register':j,'factory':hex(results[0]['registers'][j]),'C':hex(results[i]['registers'][j])}
                    for i in [1,2]for j in range(21)if results[0]['registers'][j]!=results[i]['registers'][j]]
                (out/'first-difference.json').write_text(json.dumps({'name':name,'symbol':symbol,'index':index,'label':label,
                    'before':v,'before_hex':list(map(hex,v)),'differences':differences,'results':results},indent=2)+'\n')
                raise AssertionError(name+' '+str(index)+' '+label+' '+str(differences[:4]))
            counts[symbol]+=1;records.append({'function':symbol,'label':f'{label}-{index}',
                'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
            if len(records)%500==0:print('Soft full-21 three-way PASS',len(records),flush=True)
    return {'per_function':dict(counts),'cases':records,'uncompleted_zero_normalizer_boundaries':boundaries,
        'scope':{'full_21_registers_no_volatile_or_CCR_mask':True,'active_caller_stack_exact':True,
            'normalizer_all_zero_not_a_completed_equivalence_input':True,'original_soft_entry_fallback_guarded_in_C_guests':True,
            'dead_callee_stack_is_private_C_scratch_not_memory_equivalence':True,'NAND_opened':False,'GUI_run':False}}

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    with old_soft_entry_guards(guests):
        result=_exercise(guests,lookup,out,set(name for name,start,end in ROWS),512)
    from observe_runtime_soft_zero import complete_zero
    assert not result['uncompleted_zero_normalizer_boundaries']
    case=complete_zero(guests,lookup)
    result['cases'].append(case)
    result['per_function'][case['function']]+=1
    result['scope']['normalizer_all_zero_not_a_completed_equivalence_input']=False
    return finish(result,20498,{'caller_owns_guests_loading_and_transport':True,
        'all_21_registers_and_PSR_ALR_AHR_exact':True,'C_body_original_entry_fallback_rejected':True,
        'normalizer_zero_natural_return':True})
