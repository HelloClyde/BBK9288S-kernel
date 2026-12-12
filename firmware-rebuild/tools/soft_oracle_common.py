"""Raw architectural soft-runtime oracle, with caller-owned guests/transport.

Only fixed original entry metadata is embedded. Source image/profile/module
loading belongs to the driver; this module reads no private build files.
"""
from pathlib import Path
import collections,contextlib,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
ROWS=[('double_sub', 34177198, 34177204), ('double_add', 34177204, 34177724), ('float_sub', 34177724, 34177730), ('float_add', 34177730, 34178086), ('double_div', 34178086, 34178628), ('float_div', 34178628, 34178994), ('float_to_double', 34178994, 34179212), ('double_compare_wrapper_0', 34179212, 34179224), ('double_compare_wrapper_1', 34179224, 34179236), ('double_compare_wrapper_2', 34179236, 34179248), ('double_compare_wrapper_3', 34179248, 34179260), ('double_compare_wrapper_4', 34179260, 34179272), ('double_compare_wrapper_5', 34179272, 34179284), ('double_compare_flags', 34179284, 34179354), ('float_compare_wrapper_0', 34179354, 34179366), ('float_compare_wrapper_1', 34179366, 34179378), ('float_compare_wrapper_2', 34179378, 34179390), ('float_compare_wrapper_3', 34179390, 34179402), ('float_compare_wrapper_4', 34179402, 34179414), ('float_compare_wrapper_5', 34179414, 34179426), ('float_compare_flags', 34179426, 34179508), ('double_to_int', 34179508, 34179632), ('float_to_int', 34179632, 34179728), ('int_to_double', 34179728, 34179852), ('int_to_float', 34179852, 34179966), ('double_mul', 34179966, 34180478), ('float_mul', 34180478, 34180806), ('double_neg', 34180806, 34180818), ('float_neg', 34180818, 34180828), ('normalize64', 34180828, 34180864), ('double_to_float', 34180864, 34181006)]
FLOATS=[0,0x80000000,0x3f800000,0xbf800000,0x40000000,0x3f000000,1,0x007fffff,0x00800000,0x7f7fffff,0x7f800000,0xff800000,0x7fc12345,0xffc12345]
DOUBLES=[0,0x8000000000000000,0x3ff0000000000000,0xbff0000000000000,0x4000000000000000,0x3fe0000000000000,1,0xfffffffffffff,
 0x10000000000000,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8123456789abc,0xfff8123456789abc]

def invoke(g,start,values,guard_normalizer=True):
    r=g.remote;before=list(values);before[15]=0;before[16]=start;before[18]=STACK
    r.write(STACK-0x400,b'\xa5'*0x500);r.write(STACK,struct.pack('<I',STOP));r.setregs(before)
    normalizer=0x2098edc
    if guard_normalizer:assert r.command(f'Z0,{normalizer:x},2')=='OK'
    events=[];bounded=False
    try:
        for _ in range(10):
            response=r.command('c');assert response.startswith(('T05','S05')),response
            after=r.regs()
            if after[16]==STOP:break
            if not guard_normalizer:raise AssertionError('C helper reached original guarded entry: '+hex(after[16]))
            assert after[16]==normalizer,hex(after[16])
            events.append({'normalizer_input':[after[12],after[13]]})
            if not(after[12]or after[13]):bounded=True;break
            assert r.command(f'z0,{normalizer:x},2')=='OK'
            assert r.command('s').startswith(('T05','S05'));assert r.regs()[16]==normalizer+2
            assert r.command(f'Z0,{normalizer:x},2')=='OK'
        else:raise AssertionError('normalizer event budget')
    finally:
        if guard_normalizer:assert r.command(f'z0,{normalizer:x},2')=='OK'
    if not bounded:assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4
    return {'before':before,'after':after,'changed_registers':[i for i in range(21)if i not in (16,18)and before[i]!=after[i]],
        'normalizer_calls':events,'normalizer_zero_path_intercepted_not_claimed_returned':bounded}

OLD_SOFT=tuple(start for name,start,end in ROWS)
OLD_INTEGER=(0x2098f8e,0x2098fb4,0x2098fd2,0x2098ff8)

@contextlib.contextmanager
def old_soft_entry_guards(guests):
    """Reserve/remove old FP+integer entry breakpoints for the two C guests.

    No guest method/class is monkeypatched. The caller must not independently
    own breakpoints at these reserved old helper addresses during exercise.
    An unexpected stop in invoke raises immediately rather than running ROM.
    """
    installed=[]
    try:
        for guest in guests[1:]:
            for at in OLD_SOFT+OLD_INTEGER:
                assert guest.remote.command(f'Z0,{at:x},2')=='OK'
                installed.append((guest,at))
        yield
    finally:
        for guest,at in reversed(installed):
            assert guest.remote.command(f'z0,{at:x},2')=='OK'

def finish(result,expected,scope):
    result['case_count']=len(result['cases']);result['function_calls']=sum(result['per_function'].values())
    assert result['case_count']==result['function_calls']==expected
    result.setdefault('scope',{}).update(scope)
    return result
