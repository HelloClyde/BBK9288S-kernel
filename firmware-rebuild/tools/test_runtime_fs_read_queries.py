from rtc_provider_scope import RTC_backend_scope
"""Complete mutation12, actual original/C/moved RAM-sector state chains."""
from pathlib import Path
from collections import Counter
import json
from fs_stream_oracle_common import fixture_adapters,REQUIRED_GUEST_QEMU_ARGS
from fs_stream_registry import REQUIRED_C_PROVIDERS as SHARED_PROVIDERS
from fs_attributes_cache_common import preserve_fixture_scratch,require_explicit_RTC
FAMILY_FUNCTIONS=('native_fs_read_cluster','native_fs_abs_read','native_fs_get_free','native_fs_getfn')
VOID_CONTRACTS=()
SOURCE_GROUP='FS positioning reads and volume/directory queries'
import fs_read_query_oracle as oracle
REQUIRED_C_PROVIDERS=tuple(sorted(set(SHARED_PROVIDERS)|set(FAMILY_FUNCTIONS)))
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':206,'function_calls':206}}

def exercise(guests,lookup,out):
    require_explicit_RTC(guests)
    for index in [1,2]:
        assert all(name in lookup[index]and name in lookup[0]
            and lookup[index][name]!=lookup[0][name]for name in REQUIRED_C_PROVIDERS)
    with preserve_fixture_scratch(guests):
        with fixture_adapters(guests,lookup,out)as adapters:
            for index,adapter in enumerate(adapters):
                adapter.void_entries|={lookup[index][name]for name in VOID_CONTRACTS}
            result=oracle.exercise(adapters,lookup,out)
    records=result['cases'];assert len(records)==result['case_count']==result['function_calls']==206
    assert all(row.get('function')and row.get('label')for row in records)
    assert dict(Counter(row['function']for row in records))==result['per_function']
    result['input_domain_observations']=[]
    result['counting']={'ordinary_equal_records':len(records),'actual_subject_calls_per_guest':len(records),
        'independent_input_domain_observations':0,'missing_function_or_label':0,'metadata_repairs':0}
    result['scope'].update({'caller_owns_guests_loading_transport':True,'explicit_RTC_icount_args_verified':True,
        'shared_explicit_block_adapter_and_actual_RTC_C_CALL_bridge':not ('native_rtc_GetCurrDateTime'in lookup[0]),
        'RTC_provider_scope':RTC_backend_scope(lookup),
        'caller_void_sets_and_reserved_RET_scratch_preserved':True,'component_breakpoints_and_changed_RTC_CALLs_unwound':True,
        'no_native_directory_algorithm_or_file_result_stub':True})
    Path(out).mkdir(parents=True,exist_ok=True)
    (Path(out)/'record-accounting.json').write_text(json.dumps(result['counting'],indent=2)+'\n')
    return result
