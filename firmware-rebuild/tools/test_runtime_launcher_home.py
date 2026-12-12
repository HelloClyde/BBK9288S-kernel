"""Factory launcher14 portable frontdoor.
Caller owns exactly3 guests, original/actual candidate/moved module loading,
per-guest lookup and transport. No new guest, rebuild, NAND or GUI is started.
1310 valid frozen ordinary records and29 separate safe resource observations
retain original scenarios/strict checks/digests; raw safety RAM is preserved.
Eleven historical injected return256 rows are explicitly excluded because the
now-recovered permission provider returns an unsigned char. They are not run
or counted as new observations; their original records remain in the asset.
Native C-provider boundaries resolve by factory address to actual lookup;
no numeric old-body fixture is used after a provider is recovered.
Explicit baseline-zero pixel/ROS fixture inputs are restored on exit.
"""
from pathlib import Path
import collections,json
from launcher_home_oracle_common import FAMILY_FUNCTIONS,VOID_CONTRACTS,fixture_adapters,original_records,TypedBuiltinAppIdentities,isolated_phase_input
import launcher_home_policy_oracle as policy
import launcher_home_scan_oracle as scan
SOURCE_GROUP=('launcher_policy.c','launcher_downloads.c','launcher_home.c')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=('native_runtime_memcpy','native_runtime_memset','native_runtime_strcpy','native_runtime_strcmp','native_runtime_strcat','native_runtime_map_divide','native_runtime_signed_remainder','native_gui_GetDlgItem','native_gui_SendMessage','native_gui_PostMessage','native_gui_InvalidateRect','native_gui_internal_MainWindow','native_gui_internal_MessageQueue','native_fs_read_cluster','native_fs_cluster_to_sector','native_ros_twai_sem','native_ros_sig_sem')
REQUIRED_C_PROVIDERS+=('native_resource_HasPermission','native_resource_SetStandbyEnabled')
from launcher_formatter_abi_oracle import exercise_formatter_abi
EXTRA_EXERCISES=('exercise_formatter_abi',)
EXPECTED_COUNTS={'exercise':{'cases':1310,'function_calls':1310,'intentional_differences':29},'exercise_formatter_abi':{'cases':10,'function_calls':10,'intentional_differences':4}}
PHASES=((policy,'basic',824),(policy,'lists-home',340),(policy,'real-gui',37),(scan,'scan-final',94),(scan,'read-chain',12),(scan,'extra-safety-final',3))

def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    assert all(set(REQUIRED_C_PROVIDERS)<=table.keys()for table in lookup)
    records=[];counts=collections.Counter();observations=[];details={};excluded=[]
    identity=TypedBuiltinAppIdentities(guests,lookup,out)
    try:
        identity.prepare()
        with fixture_adapters(guests,lookup)as adapters:
            for component,phase,expected in PHASES:
                with isolated_phase_input(adapters):
                    if component is policy:result=component.run_phase(adapters,lookup,out/phase,phase,identity)
                    else:result=component.run_phase(adapters,lookup,out/phase,phase)
                assert result['case_count']==len(result['cases'])==expected,(phase,'case count')
                omissions=result.get('excluded_invalid_mock_returns',[])
                historical=original_records(phase,result['cases'],[row['label']for row in omissions])
                assert not omissions or len(omissions)==len(historical)==11
                excluded.extend({**row,'historical_factory_record':old}for row,old in zip(omissions,historical))
                records.extend(result['cases']);counts.update(result['per_function'])
                phase_observations=[]
                for raw in result.get('intentional_differences',[]):
                    row=dict(raw);row['function']='native_launcher_scan_downloaded';row['evidence_phase']=phase
                    row['raw_RAM_snapshots']=[{**snapshot,'file':phase+'/'+snapshot['file']}for snapshot in row.get('raw_RAM_snapshots',[])]
                    observations.append(row);phase_observations.append(row)
                if phase_observations:
                    (out/phase/'safety-observations.json').write_text(json.dumps(phase_observations,indent=2)+'\n',encoding='utf-8')
                details[phase]={'ordinary_records':expected,'scope':result['scope']}
            assert len(records)==sum(counts.values())==1310
            assert len(excluded)==11 and all(not row['executed_in_this_run']for row in excluded)
            assert len(observations)==29
            assert set(counts)==set(FAMILY_FUNCTIONS)and all(v>0 for v in counts.values())
            identity.verify_lineage(adapters)
            identity.completed=True
    finally:identity.close()
    return {'result':'PASS','cases':records,'per_function':dict(counts),'case_count':len(records),'function_calls':sum(counts.values()),
        'intentional_differences':observations,'excluded_invalid_mock_returns':excluded,
        'scope':{'ordinary_records':1310,'explicit_safety_observations':29,'observations_may_include_native_equals_C_for_already_rejected_malformed_fields':True,
        'safety_not_added_to_ordinary_record_totals':True,'top_level_subject_invocations_per_guest':1339,
        'caller_owns_three_guests_loading_lookup_transport':True,'no_global_monkeypatch':True,'explicit_baseline_zero_pixel_and_compared_ROS_inputs_restored':True,'per_phase_zero_list_handle22A42A4_input_restored':True,
        'valid_native_records_labels_order_and_digests_exactly_match_frozen_asset':True,
        'excluded11_ABI_invalid_mock_returns_are_historical_not_executed':True,
        'typed_AppEntry_identity_receipts':[f'typed-AppEntry{i.INDEX}-copy-identity.json'for i in identity.identities],
        'auxiliary_typed_copy_calls_per_guest':2*len(identity.identities),'component_scopes':details}}
