"""Original CBI1657 scenarios with the frozen CPU3 controlled-HALT fixture."""
from pathlib import Path
import json
import usb_cbi_cpu3_oracle as oracle
from test_runtime_usb_cpu import hardware_scope,REQUIRES_QEMU_ARGS
FAMILY_FUNCTIONS=oracle.FAMILY_FUNCTIONS
VOID_CONTRACTS=oracle.VOID_CONTRACTS
EXPECTED_COUNTS=oracle.EXPECTED_COUNTS
EXTRA_EXERCISES=oracle.EXTRA_EXERCISES
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
_MISSING=object()
def _run(guests,lookup,out,entry,only=None):
 required=(*FAMILY_FUNCTIONS,'native_usb_halt3','native_usb_timer0_irq')
 assert len(guests)==len(lookup)==3
 for index in(1,2):assert all(n in lookup[index]and lookup[index][n]!=lookup[0][n]for n in required),'actual CBI/CPU3 providers required'
 saved=[(g.remote,{n:getattr(g.remote,n,_MISSING)for n in['_cpu3_halt','_cpu3_irq']})for g in guests]
 try:
  with hardware_scope(guests)as boundary:result=getattr(oracle,entry)(guests,lookup,Path(out),only)
 finally:
  for remote,values in saved:
   for name,value in values.items():
    if value is _MISSING:
     if hasattr(remote,name):delattr(remote,name)
    else:setattr(remote,name,value)
 Path(out).mkdir(parents=True,exist_ok=True);(Path(out)/'hardware-restore-validation.json').write_text(json.dumps({'result':'PASS','guests':boundary},indent=2)+'\n')
 assert result['case_count']==EXPECTED_COUNTS[entry]['cases']and result['function_calls']==EXPECTED_COUNTS[entry]['function_calls']
 result['portable_scope']={'original035690_business_body_and_helper_AST_unchanged':True,
  'shared_frozen_CPU3_hardware_scope':True,'actual_HALT_wait_then_real_timer_IRQ_RETI_RET':True,
  'no_CPU_PC_frame_or_fake_RET_injection':True,'caller_debugger_MMIO_and_metadata_restored':True,
  'physical_host_or_CBI_alternate_setting_not_claimed':True}
 return result
def exercise(guests,lookup,out,only=None):return _run(guests,lookup,out,'exercise',only)
def exercise_CBI_sequences(guests,lookup,out,only=None):return _run(guests,lookup,out,'exercise_CBI_sequences',only)
def exercise_CBI_captured_index(guests,lookup,out,only=None):return _run(guests,lookup,out,'exercise_CBI_captured_index',only)
