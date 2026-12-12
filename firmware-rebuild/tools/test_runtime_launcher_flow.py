"""Loader15 portable frontdoor; caller owns actual three guests and images.
2223 frozen family cases +4 existing Home fixture chains, realFS5 and real
Home/modal2. Three safety and12 constructor-address observations are separate.
"""
from pathlib import Path
import collections,json
from launcher_flow_oracle_common import fixture_adapters,compiled_app,original_records,migrated_heap_records,REQUIRED_GUEST_QEMU_ARGS
import launcher_flow_geometry_oracle as geometry
import launcher_flow_policy_oracle as policy
import launcher_program_oracle as program
import launcher_real_FS_oracle as real
FAMILY={'native_launcher_gui_gate_open': {'start': '0x2036b22', 'end': '0x2036b2c', 'return': 'void'}, 'native_launcher_gui_gate_close': {'start': '0x2036b2c', 'end': '0x2036b36', 'return': 'void'}, 'native_launcher_restore_input': {'start': '0x203f400', 'end': '0x203f428', 'return': 'int'}, 'native_launcher_run_file': {'start': '0x2042540', 'end': '0x20425f2', 'return': 'int'}, 'native_launcher_os_version': {'start': '0x2042630', 'end': '0x2042636', 'return': 'unsigned'}, 'native_launcher_validate_file': {'start': '0x2042636', 'end': '0x20426f0', 'return': 'int'}, 'native_launcher_daily_tip_proc': {'start': '0x2042c88', 'end': '0x20430b0', 'return': 'unsigned'}, 'native_launcher_daily_tip_create': {'start': '0x20430b0', 'end': '0x204313a', 'return': 'void'}, 'native_launcher_show_daily_tip': {'start': '0x204313a', 'end': '0x20431ae', 'return': 'int'}, 'native_launcher_usb_panel_proc': {'start': '0x20431ae', 'end': '0x20433a4', 'return': 'unsigned'}, 'native_launcher_usb_panel_create': {'start': '0x20433a4', 'end': '0x2043408', 'return': 'void'}, 'native_launcher_usb_panel_gate': {'start': '0x204357e', 'end': '0x204367e', 'return': 'void'}, 'native_launcher_spaced_grid_hit': {'start': '0x204367e', 'end': '0x20437c2', 'return': 'int'}, 'native_launcher_cell_origin': {'start': '0x20437c2', 'end': '0x204380e', 'return': 'unsigned'}, 'native_launcher_backlight_notify': {'start': '0x204380e', 'end': '0x2043836', 'return': 'void'}}
FAMILY_FUNCTIONS=tuple(FAMILY)
VOID_CONTRACTS=tuple(n for n,f in FAMILY.items()if f['return']=='void')
SOURCE_GROUP=('launcher_program_loader.c','launcher_daily_tip.c','launcher_usb_panel.c','launcher_flow_geometry.c')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
REQUIRED_C_PROVIDERS=('native_home_proc','native_launcher_grid_hit','native_runtime_memcpy','native_runtime_memset','native_runtime_strcpy','native_runtime_malloc','native_runtime_free','native_heap_init','native_runtime_map_divide','native_runtime_signed_remainder','native_fs_fopen','native_fs_fread','native_fs_fseek','native_fs_fclose','native_fs_chdir','native_ros_twai_sem','native_ros_sig_sem','native_settings_GetLanguage','native_settings_SetLanguage','native_gui_GetMessage','native_gui_TranslateMessage','native_gui_DispatchMessage','native_gui_PostQuitMessage','native_heap_GetFreeBytes','native_heap_UpdateFreeStatistics')
EXTRA_EXERCISES=('exercise_real_FS','exercise_real_home')
EXPECTED_COUNTS={'exercise':{'cases':2227,'function_calls':2227,'intentional_differences':15},'exercise_real_FS':{'cases':5,'function_calls':5},'exercise_real_home':{'cases':2,'function_calls':2}}

def _finish(records,observations,scope):
 counts=collections.Counter(r['function']for r in records)
 return {'result':'PASS','cases':records,'per_function':dict(counts),'case_count':len(records),'function_calls':sum(counts.values()),'intentional_differences':observations,'scope':scope}

def exercise(guests,lookup,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);app=compiled_app(out);records=[];observations=[];details={}
 assert all(set(FAMILY_FUNCTIONS)|set(REQUIRED_C_PROVIDERS)<=t.keys()for t in lookup)
 with fixture_adapters(guests,lookup,out)as adapters:
  for phase,component in [('geometry',geometry),('policy',policy),('loader',program)]:
   folder=out/phase;folder.mkdir(parents=True,exist_ok=True);result=component.exercise(adapters,lookup,folder)
   original_records(phase,result['cases']);records.extend(result['cases'])
   observations.extend(result.get('safe_observations',[]));observations.extend(result.get('address_sensitive_ctor_observations',[]))
   if phase=='loader':
    chains=result['actual_C_payload_Home_modal_chains'];migrated_heap_records('old-Home4',chains,folder);records.extend(chains)
   details[phase]={'case_count':result['case_count'],'per_function':result['per_function']}
   (folder/'component-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n')
 assert len(records)==2227 and len(observations)==15
 result=_finish(records,observations,{'caller_owned_guests_lookup_profile_modules_transport':True,'ordinary15_family_records':2223,'additional_existing_Home_fixture_chains':4,'safety3_and_constructor12_are_separate':True,'unchanged_original_records_order_digests_count':2228,'Home6_actual_heap_live_stock_migration':True,'all_state_leases_released':True,'fresh_compiled_C_app':app,'component_scopes':details,'ordinary_callee_saved_and_SP_contract_not_full21_body_equivalence':True})
 assert all(result['per_function'].get(n,0)>0 for n in FAMILY_FUNCTIONS)
 return result

def _real(guests,lookup,out,name,exercise,expected):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);app=compiled_app(out)
 with fixture_adapters(guests,lookup,out)as adapters:result=exercise(adapters,lookup,out)
 if name=='real-Home-FS':migrated_heap_records(name,result['cases'],out)
 else:original_records(name,result['cases'])
 assert result['case_count']==expected
 counts=collections.Counter(r['function']for r in result['cases'])
 result.update(per_function=dict(counts),function_calls=sum(counts.values()),intentional_differences=[])
 result['scope']={'frozen_component_scope':result['scope'],'caller_owned_guests_lookup_profile_modules_transport':True,'state_lease_released':True,'frozen_records_order_digests_equal':name!='real-Home-FS','Home6_actual_heap_migration':name=='real-Home-FS','fresh_compiled_C_app':app}
 return result

def exercise_real_FS(guests,lookup,out):return _real(guests,lookup,out,'real-FS',real.exercise,5)
def exercise_real_home(guests,lookup,out):return _real(guests,lookup,out,'real-Home-FS',real.exercise_home,2)
