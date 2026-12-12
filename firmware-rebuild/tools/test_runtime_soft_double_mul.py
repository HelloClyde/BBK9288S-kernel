"""Optional 3309-case strict21 double multiplication component oracle."""
from soft_component_oracle_common import *
FAMILY_FUNCTIONS=('native_soft_double_mul',)
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':3309,'function_calls':3309}}
REG_NAMES=[*[f'R{i}'for i in range(16)],'PC','PSR','SP','ALR','AHR']
def cases():
    rng=random.Random(9288361)
    rows=native_survey_rows()
    result=[{'label':'native-survey-'+str(row['case']),
             'before':row['before'],'expected_survey':row['after']}
            for row in rows if row['name']=='double_mul']
    def add(a,b,label):
        v=[rng.getrandbits(32)for _ in range(21)]
        v[6:10]=[a&0xffffffff,a>>32,b&0xffffffff,b>>32]
        v[17]=rng.choice([0,1,2,4,8,15,0x40,0x71f,0xffff])
        result.append({'label':label,'before':v})
    special=[0,0x8000000000000000,1,0x000fffffffffffff,
             0x0010000000000000,0x3ff0000000000000,0xbff0000000000000,
             0x3ff0000000000001,0x3fffffffffffffff,0x7fefffffffffffff,
             0xffefffffffffffff,0x7ff0000000000000,0xfff0000000000000,
             0x7ff0000000000001,0x7ff8123456789abc,0xfff8123456789abc]
    for a in special:
        for b in special:add(a,b,f'special-order-{a:x}-{b:x}')
    # Exponent cutoffs are checked before product formation. Mantissa choices
    # then force low*low zero/nonzero, normalization and cross-word carries.
    mantissas=[0,1,0xffffffff,0x100000000,0x8000000000000,0xfffffffffffff]
    for ea in [0,1,2,51,972,1022,1023,1024,1074,2045,2046]:
        for target in [-52,-51,-41,-32,-12,-11,-1,0,1,2046,2047]:
            eb=target+1023-ea-(ea==0)
            if eb==0:eb-=1
            if not 0<=eb<=2046:continue
            for ma,mb in zip(mantissas,mantissas[::-1]):
                for signs in [0,1,2,3]:
                    a=(ea<<52)|ma|((signs&1)<<63)
                    b=(eb<<52)|mb|((signs>>1)<<63)
                    add(a,b,f'exponent-cutoff-{ea}-{eb}-{target}-{ma:x}-{mb:x}-{signs}')
    # Every subnormal bit against normal powers exercises the complete leading
    # zero selection and shift-0/word-boundary cases without a huge product grid.
    for bit in range(52):
        for eb in [972,973,1022,1023,1074,2046]:
            a=1<<bit;b=eb<<52
            add(a,b,f'subnormal-bit-{bit}-exponent-{eb}')
            add(b,a,f'swapped-subnormal-bit-{bit}-exponent-{eb}')
    for i in range(768):
        a=rng.getrandbits(64);b=rng.getrandbits(64)
        add(a,b,f'raw-random-{i}')
    for i in range(512):
        ea=rng.randrange(2047);target=rng.choice([-51,-40,-11,-1,0,1,1023,2046])
        eb=target+1023-ea-(ea==0)
        if not 1<=eb<=2046:continue
        a=(rng.getrandbits(1)<<63)|(ea<<52)|rng.getrandbits(52)
        b=(rng.getrandbits(1)<<63)|(eb<<52)|rng.getrandbits(52)
        add(a,b,f'cutoff-random-{i}-{target}')
    return result

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    records=[];labels=collections.Counter()
    with old_soft_entry_guards(guests):
        for case in cases():
            results=[raw_frame(g,lookup[i]['native_soft_double_mul'],case['before'],0x600)for i,g in enumerate(guests)]
            if results[1:]!=[results[0]]*2 or ('expected_survey'in case and results[0]!=case['expected_survey']):
                failure={'case':case,'results':results,'differences':[{'implementation':i,'register':REG_NAMES[j],
                    'factory':hex(results[0][j]),'C':hex(results[i][j])}for i in [1,2]for j in range(21)if results[0][j]!=results[i][j]]}
                (out/'first-difference.json').write_text(json.dumps(failure,indent=2)+'\n')
                raise AssertionError(str(len(records))+' '+case['label']+' '+str(failure['differences'][:6]))
            records.append({**case,'function':'native_soft_double_mul','after':results[0]})
            labels[case['label'].split('-')[0]]+=1
    return finish({'per_function':{'native_soft_double_mul':len(records)},'cases':records,'categories':dict(labels)},3309,
        {'caller_owns_guests_loading_and_transport':True,'all_21_registers_and_PSR_ALR_AHR_exact':True,
         'native_survey_rows_rechecked':56,'live_caller_stack_exact':True,'stack_extent_guarded':True,
         'C_old_soft_and_integer_entries_guarded':35,'optional_component_matrix_not_added_to_main_20497':True,
         'NAND':False,'GUI':False})
