"""8117 targeted arithmetic cutoff/rounding/subnormal cases, full21 exact."""
from soft_oracle_common import *
from test_runtime_soft_float import _exercise,words64
FAMILY_FUNCTIONS=tuple(prefix+'_'+operation for prefix in ['native_soft_float','native_soft_double']for operation in ['add','sub','mul','div'])
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':8117,'function_calls':8117}}
def inputs(name,rng,random_cases):
    bits=23 if name.startswith('float_')else 52
    bias=127 if bits==23 else 1023
    maximum=bias*2+1;mask=(1<<bits)-1
    cases=[];seen=set()
    def raw(exponent,fraction=0,sign=0):
        return (sign<<(bits+(8 if bits==23 else 11)))|(exponent<<bits)|(fraction&mask)
    def pair(a,b,label):
        if (a,b)in seen:return
        seen.add((a,b));v=[rng.getrandbits(32)for _ in range(21)]
        v[17]=rng.getrandbits(16)
        v[6:8 if bits==23 else 10]=[a,b]if bits==23 else words64(a)+words64(b)
        cases.append((v,label))
    operation=name.split('_')[1]
    if operation in ['add','sub']:
        for exponent in [1,2,bias-1,bias,bias+1,maximum-2,maximum-1]:
            for delta in [-bits-2,-bits-1,-bits,-1,0,1,bits,bits+1,bits+2]:
                other=exponent+delta
                if not 0<=other<=maximum:continue
                for j,(fa,fb)in enumerate([(0,0),(1,mask),(mask,1),(mask,mask)]):
                    for sign in [0,1]:
                        pair(raw(exponent,fa,sign),raw(other,fb,sign^(j&1)),'alignment-cutoff')
        for fa in [0,1,2,mask]:
            for delta in [-1,0,1]:
                for fb in [0,1,mask]:
                    for sa in [0,1]:
                        for sb in [0,1]:
                            pair(raw(bias,fa,sa),raw(bias-bits-1+delta,fb,sb),'guard-bit-rounding')
    else:
        # Construct exponent sums/differences around truncation and overflow.
        for ea in [1,2,bias-1,bias,bias+1,maximum-2,maximum-1]:
            for target in [-bits-2,-bits-1,-bits,-bits+1,-1,0,1,maximum-1,maximum,maximum+1]:
                eb=(bias+target-ea)if operation=='mul'else(ea+bias-target)
                if not 0<=eb<=maximum:continue
                for j,(fa,fb)in enumerate([(0,0),(1,mask),(mask,1),(mask,mask)]):
                    for sign in [0,1]:
                        pair(raw(ea,fa,sign),raw(eb,fb,sign^(j&1)),'exponent-cutoff')
        if operation=='div'and bits==52:
            for underflow in range(29,56):
                for fa,fb in [(1,0),(mask,1),(0x123456789abcd,mask)]:
                    pair(raw(1,fa),raw(bias+underflow,fb),'legacy-wide-underflow-rotate')
    for bit in range(bits):
        for other in [raw(1,1),raw(bias,mask)]:
            for sign in [0,1]:
                value=raw(0,1<<bit,sign)
                pair(value,other,'subnormal-every-bit');pair(other,value,'subnormal-swapped')
    for payload in [0,1,1<<(bits-1),mask]:
        for sign in [0,1]:
            special=raw(maximum,payload,sign)
            for other in [0,raw(bias),raw(maximum),raw(maximum,1)]:
                pair(special,other,'nonfinite-order');pair(other,special,'nonfinite-swapped')
    for index in range(random_cases):
        # Close exponents exercise the arithmetic core rather than a far-gap exit.
        ea=rng.randrange(1,maximum);eb=max(0,min(maximum,ea+rng.randrange(-3,4)))
        if operation=='mul':eb=max(0,min(maximum,bias+rng.randrange(-3,4)))
        pair(raw(ea,rng.getrandbits(bits),rng.randrange(2)),
             raw(eb,rng.getrandbits(bits),rng.randrange(2)),'close-exponent-random')
    return cases

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    selection={name[len('native_soft_'):]for name in FAMILY_FUNCTIONS}
    with old_soft_entry_guards(guests):result=_exercise(guests,lookup,out,selection,256,inputs)
    return finish(result,8117,{'targeted_arithmetic_boundaries':True,'caller_owns_guests_loading_and_transport':True,
        'all_21_registers_and_PSR_ALR_AHR_exact':True,'normalizer_zero_not_a_completed_equivalence_case':True})
