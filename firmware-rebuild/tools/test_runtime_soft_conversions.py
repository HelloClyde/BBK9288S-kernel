"""Optional 8736-case strict21 conversion/comparison component matrix."""
from soft_component_oracle_common import *
FAMILY_FUNCTIONS = ('native_soft_float_to_double', 'native_soft_double_to_int', 'native_soft_float_to_int', 'native_soft_int_to_double', 'native_soft_int_to_float', 'native_soft_double_to_float', 'native_soft_double_compare_wrapper_0', 'native_soft_double_compare_wrapper_1', 'native_soft_double_compare_wrapper_2', 'native_soft_double_compare_wrapper_3', 'native_soft_double_compare_wrapper_4', 'native_soft_double_compare_wrapper_5', 'native_soft_double_compare_flags', 'native_soft_float_compare_wrapper_0', 'native_soft_float_compare_wrapper_1', 'native_soft_float_compare_wrapper_2', 'native_soft_float_compare_wrapper_3', 'native_soft_float_compare_wrapper_4', 'native_soft_float_compare_wrapper_5', 'native_soft_float_compare_flags')
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':8736,'function_calls':8736}}
def extra_cases(lookup):
 rng=random.Random(9288356);cases=[];psrs=[0,1,2,4,8,15,0x40,0x71f,0xffff]
 def add(name,args,label):
  before=[rng.getrandbits(32)for _ in range(21)];before[6:6+len(args)]=args;before[15]=0;before[16]=lookup['native_soft_'+name];before[17]=rng.choice(psrs);before[18]=STACK
  cases.append({'name':name,'case':label,'before':before})
 def split(x):return[x&0xffffffff,x>>32]
 for name in ['int_to_float','int_to_double']:
  for bit in range(32):
   for x in [1<<bit,(1<<bit)-1,(1<<bit)+1,-(1<<bit),-(1<<bit)-1]:add(name,[x&0xffffffff],f'int-bit-{bit}-{x}')
  for i in range(128):add(name,[rng.getrandbits(32)],f'int-random-{i}')
 for name in ['float_to_double','float_to_int']:
  for sign in [0,0x80000000]:
   for exponent in [0,1,2,126,127,128,149,150,151,158,159,160,254,255]:
    for frac in [0,1,2,3,0x3fffff,0x400000,0x7ffffe,0x7fffff]:add(name,[sign|(exponent<<23)|frac],f'f-edge-{sign}-{exponent}-{frac}')
   for bit in range(23):
    for frac in [(1<<bit)-1,1<<bit,(1<<bit)+1]:add(name,[sign|frac],f'f-subnormal-{sign}-{bit}-{frac}')
  for i in range(128):add(name,[rng.getrandbits(32)],f'f-random-{i}')
 for name in ['double_to_float','double_to_int']:
  for sign in [0,0x80000000]:
   for exponent in [0,1,872,873,894,895,896,897,1022,1023,1024,1042,1043,1044,1054,1055,1056,1150,1151,2046,2047]:
    for frac in [0,1,0x7ffff,0x80000,0xffffe,0xfffff]:
     for low in [0,1,0x80000000,0xffffffff]:add(name,[low,sign|(exponent<<20)|frac],f'd-edge-{sign}-{exponent}-{frac}-{low}')
  for i in range(128):add(name,[rng.getrandbits(32),rng.getrandbits(32)],f'd-random-{i}')
 floats=[0,0x80000000,1,0x007fffff,0x00800000,0x3f800000,0xbf800000,0x3fffffff,0x7f7fffff,0xff7fffff,0x7f800000,0xff800000,0x7fc00001,0x7fffffff,0xffc00001]
 doubles=[0,0x8000000000000000,1,0xfffffffffffff,0x10000000000000,0x3ff0000000000000,0xbff0000000000000,0x3fffffffffffffff,0x7fefffffffffffff,0xffefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000001,0x7fffffffffffffff,0xfff8000000000001]
 for kind,values in [('float',floats),('double',doubles)]:
  for suffix in ['flags',*[f'wrapper_{i}'for i in range(6)]]:
   name=kind+'_compare_'+suffix
   for a in values:
    for b in values:add(name,([a,b]if kind=='float'else split(a)+split(b)),f'compare-edge-{a:x}-{b:x}')
   for i in range(64):add(name,[rng.getrandbits(32)for _ in range(2 if kind=='float'else 4)],f'compare-random-{i}')
 return cases

def component_cases(lookup):
    selected=set(FAMILY_FUNCTIONS)
    return [x for x in native_survey_rows()if 'native_soft_'+x['name']in selected]+extra_cases(lookup)

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    records=[];counts=collections.Counter()
    with old_soft_entry_guards(guests):
        for case in component_cases(lookup[0]):
            name='native_soft_'+case['name']
            results=[raw_frame(g,lookup[i][name],case['before'],0x500)for i,g in enumerate(guests)]
            if ('after'in case and results[0]!=case['after'])or results[1:]!=[results[0]]*2:
                failure={'name':name,'case':case,'results':results,'diffs':[[j,hex(results[0][j]),hex(results[i][j])]for i in [1,2]for j in range(21)if results[0][j]!=results[i][j]]}
                (out/'first-difference.json').write_text(json.dumps(failure,indent=2)+'\n')
                raise AssertionError(name+' case '+str(case['case']))
            counts[name]+=1;records.append({'function':name,'label':str(case['case']),
                'name':name,'case':case['case'],'before':case['before'],'after':results[0]})
    return finish({'per_function':dict(counts),'cases':records},8736,
        {'caller_owns_guests_loading_and_transport':True,'all_21_registers_and_PSR_ALR_AHR_exact':True,
         'original_survey_rows_rechecked':862,'active_stack_exact_and_inactive_extent_bounded':True,
         'C_old_soft_and_integer_entries_guarded':35,'optional_component_matrix_not_added_to_main_20497':True,
         'NAND':False,'GUI':False})
