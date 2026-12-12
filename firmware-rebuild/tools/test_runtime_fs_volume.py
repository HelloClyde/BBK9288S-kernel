"""Complete FS volume8 with explicit test-only media-management contracts.

Actual FS BPB/FAT/root/cache/heap/paths/streams and progress callbacks execute.
Device initialization20803F6 and low-level device format2080D3A are declared
unrecovered boundaries. The real C model records their arguments and delivers
configured progress0/50 and result; it is not NAND formatting. Physical block
read/write is the other model. Callback100 comes from actual FS format policy.
Caller reserves the ordinary old-provider/block boundaries and private test
code27C0000..27C00A8 plus state27C4000..27C4180. Own code/state/BPs unwind.
"""
from pathlib import Path
import json
from fs_stream_oracle_common import actual_RTC_bridges,REQUIRED_GUEST_QEMU_ARGS
from fs_stream_registry import REQUIRED_C_PROVIDERS as STREAM_PROVIDERS
from fs_attributes_cache_common import preserve_fixture_scratch,require_explicit_RTC
from fs_volume_backend_fixture import build_probe
from fs_volume_oracle import VolumeGuestAdapter,_exercise,PROBE_STATE,PROBE_STATE_SIZE
FAMILY_FUNCTIONS=('native_fs_allocate_directory_cache','native_fs_format','native_fs_init',
 'native_fs_decode_boot_sector','native_fs_load_boot_sector','native_fs_allocate_cluster_cache',
 'native_fs_allocate_FAT_cache','native_fs_device_sector_count')
VOID_CONTRACTS=();EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':137,'function_calls':137}}
REQUIRED_C_PROVIDERS=tuple(sorted(set(STREAM_PROVIDERS)|set(FAMILY_FUNCTIONS)|{'native_fs_stat','native_fs_get_free'}))

def exercise(guests,lookup,out):
 require_explicit_RTC(guests);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 for index in [1,2]:
  assert all(n in lookup[index]and n in lookup[0]and lookup[index][n]!=lookup[0][n]
   for n in REQUIRED_C_PROVIDERS),'complete real FS provider closure required'
 blob,probe,report=build_probe(out/'device-model')
 saved=[(g.remote.read(0x27c0000,len(blob)),g.remote.read(PROBE_STATE,PROBE_STATE_SIZE))for g in guests]
 adapters=[]
 try:
  for index,g in enumerate(guests):
   g.remote.write(0x27c0000,blob)
   negative={old for n,old in lookup[0].items()if index and n in lookup[index]and lookup[index][n]!=old}
   assert not negative&{0x20803f6,0x2080d3a,0x2081e62,0x2081ec0},'remove obsolete backend fixture if now recovered'
   adapter=VolumeGuestAdapter(g,negative,probe);adapters.append(adapter)
  with preserve_fixture_scratch(guests):
   with actual_RTC_bridges(adapters,lookup,out):result=_exercise(adapters,lookup,out,probe)
  assert result['case_count']==result['function_calls']==len(result['cases'])==137
  assert all(r.get('function')and r.get('label')for r in result['cases'])
  result['scope'].update({'test_only_device_model':report,'driver_owns_guests_loading_transport':True,
   'own_BPs_RTC_RET_and_test_model_RAM_restore':True,'actual_FS8_body_not_backend_algorithm_fixture':True})
  return result
 finally:
  try:
   for adapter in adapters:adapter.close()
  finally:
   for guest,(code,state)in zip(guests,saved):
    guest.remote.write(0x27c0000,code);guest.remote.write(PROBE_STATE,state)
    assert guest.remote.read(0x27c0000,len(code))==code and guest.remote.read(PROBE_STATE,PROBE_STATE_SIZE)==state
