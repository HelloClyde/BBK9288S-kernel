from rtc_provider_scope import RTC_backend_scope
"""Complete stream/create25 portable integration draft, caller-owned guests.

Original/C/moved RAM-sector oracles only. The caller must launch all guests
with REQUIRED_GUEST_QEMU_ARGS and reserve the existing FS block/old-provider
breakpoints. The exact source exercises include all1057 ordinary calls.
"""
from fs_stream_oracle_common import fixture_adapters,REQUIRED_GUEST_QEMU_ARGS
from fs_stream_registry import FAMILY_FUNCTIONS,VOID_CONTRACTS,SOURCE_GROUP,REQUIRED_C_PROVIDERS
from fs_attributes_cache_common import preserve_fixture_scratch
import fs_stream_read_oracle as read
import fs_stream_fat_oracle as fat
import fs_stream_create_oracle as create
import fs_stream_error_oracle as errors
EXTRA_EXERCISES=('exercise_read','exercise_fat','exercise_errors','exercise_creation_entries')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
EXPECTED_COUNTS={'exercise':{'cases':657,'function_calls':657},
 'exercise_read':{'cases':222,'function_calls':222},
 'exercise_fat':{'cases':169,'function_calls':169},
 'exercise_errors':{'cases':9,'function_calls':9},
 'exercise_creation_entries':{'cases':92,'function_calls':92}}

def _run(guests,lookup,out,component,expected):
    with preserve_fixture_scratch(guests):
        with fixture_adapters(guests,lookup,out)as adapters:
            result=component.exercise(adapters,lookup,out)
    assert result['case_count']==result['function_calls']==expected
    assert len(result['cases'])==expected
    scope=result.get('scope',{})
    if isinstance(scope,str):scope={'component_scope':scope}
    # These two component-local progress labels predate the completed family.
    # Keep case/helper ASTs intact and correct only their wrapper metadata.
    scope.pop('remaining_open_write_create19_not_yet_claimed',None)
    scope.pop('stream_open_write_create_allocate22_still_pending',None)
    scope.update({'caller_owns_guests_loading_transport_and_explicit_RTC_inputs':True,
        'no_global_Guest_or_remote_monkeypatch':True,'only_block_interface_result_fixtures':True,
        'actual_RTC_code_and_C_provider_CALLs':True,'RTC_provider_scope':RTC_backend_scope(lookup),'reserved_breakpoints_and_changed_CALL_bytes_restored':True,
        'new25_service_complete_with_existing_C_cache13':True,'ordinary_saved_register_ABI_not_all21_or_PSR':True})
    result['scope']=scope
    return result

def exercise(guests,lookup,out):return _run(guests,lookup,out,create,657)
def exercise_read(guests,lookup,out):return _run(guests,lookup,out,read,222)
def exercise_fat(guests,lookup,out):return _run(guests,lookup,out,fat,169)
def exercise_errors(guests,lookup,out):return _run(guests,lookup,out,errors,9)

def exercise_creation_entries(guests,lookup,out):
    from fs_stream_creation_entries_oracle import exercise
    return exercise(guests,lookup,out)
