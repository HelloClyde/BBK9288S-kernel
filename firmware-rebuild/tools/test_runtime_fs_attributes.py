"""Complete attributes12, unchanged257+16 cases and actual real RTC.

The old273-case fixture's nested natural chain compares native failures;
successful corrected-sector coverage remains in streams exercise_read222.
That distinction is retained without changing or double-counting old cases.
"""
from fs_attributes_cache_common import run_component,REQUIRED_GUEST_QEMU_ARGS
from fs_stream_registry import REQUIRED_C_PROVIDERS
import fs_attributes_oracle as oracle
FAMILY_FUNCTIONS=oracle.FAMILY
VOID_CONTRACTS=('native_fs_clearerr',)
SOURCE_GROUP=('fs_attributes.c',)
EXTRA_EXERCISES=('exercise_extra',)
EXPECTED_COUNTS={'exercise':{'cases':257,'function_calls':257},
 'exercise_extra':{'cases':16,'function_calls':16}}

def exercise(guests,lookup,out):
    result=run_component(guests,lookup,out,oracle._exercise,257,VOID_CONTRACTS)
    result['scope'].update({'legacy_nested_fixture_is_failure_equality_not_positive_chain':True,
        'corrected_positive_chain_already_in_streams_read222_not_counted_again':True})
    return result

def exercise_extra(guests,lookup,out):
    return run_component(guests,lookup,out,oracle._exercise_extra,16,VOID_CONTRACTS)
