from rtc_provider_scope import RTC_backend_scope
"""Shared service lifetime/accounting; reuse frozen streams fixture code."""
from contextlib import contextmanager
from collections import Counter
from pathlib import Path
import json
from fs_stream_oracle_common import fixture_adapters,REQUIRED_GUEST_QEMU_ARGS
FIXTURE_RETURN=0x27ff020

@contextmanager
def preserve_fixture_scratch(guests):
    """Also restore the explicit two-byte fixture RET scratch instruction.

    The block adapter's entry/old-provider breakpoints and RTC native CALLs
    are unwound by the existing streams common context. Caller void sets are
    copied by adapters and never changed here.
    """
    saved=[g.remote.read(FIXTURE_RETURN,2)for g in guests]
    voids=[(getattr(g,'void_entries',None),set(getattr(g,'void_entries',set())))for g in guests]
    try:yield
    finally:
        for guest,raw,(identity,values)in zip(guests,saved,voids):
            guest.remote.write(FIXTURE_RETURN,raw)
            assert guest.remote.read(FIXTURE_RETURN,2)==raw
            assert getattr(guest,'void_entries',None)is identity
            assert set(getattr(guest,'void_entries',set()))==values

def require_explicit_RTC(guests):
    for guest in guests:
        args=getattr(getattr(guest,'process',None),'args',())
        for flag,value in zip(REQUIRED_GUEST_QEMU_ARGS[::2],REQUIRED_GUEST_QEMU_ARGS[1::2]):
            assert flag in args and args[args.index(flag)+1]==value,('explicit shared RTC/icount fixture required',flag)

def run_component(guests,lookup,out,exercise,expected,void_contracts=()):
    require_explicit_RTC(guests)
    with preserve_fixture_scratch(guests):
        with fixture_adapters(guests,lookup,out)as adapters:
            for index,adapter in enumerate(adapters):
                adapter.void_entries|={lookup[index][name]for name in void_contracts}
            result=exercise(adapters,lookup,out)
    records=result['cases']
    assert len(records)==result['case_count']==result['function_calls']==expected
    assert all(isinstance(row.get('function'),str)and row['function']
        and isinstance(row.get('label'),str)and row['label']for row in records)
    counts=Counter(row['function']for row in records)
    assert dict(counts)==result['per_function']
    assert len({(row['function'],row['label'],row.get('ordinal'))for row in records})==expected
    observations=result.get('input_domain_observations',[])
    assert not observations,'this family has no separately counted input-domain observations'
    result['input_domain_observations']=[]
    result['counting']={'ordinary_case_records':len(records),'actual_subject_calls_per_guest':sum(counts.values()),
        'independent_input_domain_observations':0,'metadata_added_to_original_records':0,
        'all_original_function_label_metadata_already_present':True}
    result['scope'].update({'caller_owns_three_guests_loading_transport':True,
        'shared_frozen_streams_CacheGuestAdapter_and_actual_RTC_bridge':not ('native_rtc_GetCurrDateTime'in lookup[0]),
        'RTC_provider_scope':RTC_backend_scope(lookup),
        'own_breakpoints_RTC_CALL_bytes_and_RET_scratch_unwound':True,
        'caller_void_set_identity_and_values_unchanged':True,'all_raw_records_and_digests_preserved':True})
    Path(out).mkdir(parents=True,exist_ok=True)
    (Path(out)/'record-accounting.json').write_text(json.dumps(result['counting'],indent=2)+'\n')
    return result
