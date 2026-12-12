"""Observe the real variadic native ABI; never stub its return or output."""
from pathlib import Path
import sys,json,struct
from test_c_recovery import STACK,STOP
from test_system_c import OracleGuest,RET
from launcher_home_oracle_common import LauncherGuestAdapter
FORMAT=0x20962b4;FMT=0x21e5950
class FormatABIError(AssertionError):pass
class FormatterGuestAdapter(LauncherGuestAdapter):
 def __init__(self,guest,lookup,out,label):
  super().__init__(guest,lookup);self.out=Path(out);self.label=label;self.format_calls=[];self.expected_format_index=0;self.expected_format_specs=None
  from format_provider_scope import actual_format_contract
  self.formatter_contract=actual_format_contract(lookup,('factory','linked','moved').index(label))
  self.format_entry=self.formatter_contract['words']if self.formatter_contract is not None else FORMAT
  self.old_format_entries=set()if label=='factory'or self.formatter_contract is None else{0x20087da,0x209522a,0x20962b4,0x20962e6,0x20967cc,0x2096a4a,0x2096b1c,0x2097060}
 def run(self,address,args,wrapper=None,reply=0,trap_at=0x2038024,handlers=None,psr=None):
  assert wrapper is None and psr is None
  r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)];before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=0;before[18]=STACK
  r.write(STACK,struct.pack('<I',STOP)+b''.join(struct.pack('<I',n)for n in args[4:]));r.write(RET,bytes.fromhex('4006'));r.setregs(before)
  events=[];stops=set(handlers or{})|{self.format_entry}|self.old_format_entries;active=None;format_index=0
  for pc in stops:assert r.command(f'Z0,{pc:x},2')=='OK'
  try:
   while True:
    response=r.command('c');assert response.startswith(('T05','S05')),response
    after=r.regs();pc=after[16]
    if active is not None and pc==active['return_PC_raw']:
     text=r.read(active['destination_raw'],active['destination_object_bytes']);expected=bytes.fromhex(active['expected_text_hex'])
     active.update({'return_R4_raw':hex(after[4]),'return_SP_raw':hex(after[18]),'destination_after_object_hex':text.hex(),'actual_formatted_text_hex':text.split(b'\0',1)[0].hex(),'real_body_returned':True})
     assert after[18]==active['entry_SP_raw']+4 and after[4]==len(expected)
     assert text.startswith(expected+b'\0')
     assert r.command(f'z0,{pc:x},2')=='OK';self.format_calls.append(active);active=None;format_index+=1
     continue
    if pc==STOP:break
    if pc in self.old_format_entries:raise AssertionError('old recovered formatter body reached')
    if pc==self.format_entry:
     assert active is None
     sp=after[18];return_pc,fmt,firstvar=struct.unpack('<3I',r.read(sp,12));dest=after[6]
     specs=self.expected_format_specs or[(FMT,self.expected_format_index,100)]
     assert format_index<len(specs),'unexpected extra formatter call'
     expected_fmt,expected_var,capacity=specs[format_index]
     receipt={'caller_subject':hex(address),'entry_PC':hex(pc),'registers21_raw':list(map(hex,after)),'entry_SP_raw':sp,'destination_raw':dest,'format_SPplus4_raw':hex(fmt),'vararg0_SPplus8_raw':hex(firstvar),'return_PC_raw':return_pc,'raw_stack_128B_hex':r.read(sp,128).hex(),'caller_return_neighborhood_hex':r.read(return_pc-16,24).hex(),'expected_fmt':hex(expected_fmt),'expected_index':expected_var,'destination_object_bytes':capacity,'entry_first_instruction_hex':r.read(self.format_entry,2).hex()}
     if not(sp<dest and dest+capacity<=STACK and fmt==expected_fmt and firstvar==expected_var):
      receipt['result']='FAIL_REAL_NATIVE_FORMATTER_ABI';(self.out/(self.label+'-first-ABI-difference.json')).write_text(json.dumps(receipt,indent=2)+'\n');raise FormatABIError((self.label,hex(dest),hex(sp),hex(fmt),hex(firstvar)))
     template=r.read(expected_fmt,100).split(b'\0',1)[0];assert template.count(b'%d')==1
     expected_text=template.replace(b'%d',str(expected_var).encode());assert len(expected_text)<capacity
     receipt['expected_text_hex']=expected_text.hex()
     assert r.command(f'Z0,{return_pc:x},2')=='OK';active=receipt
     assert r.command(f'z0,{self.format_entry:x},2')=='OK';response=r.command('s');assert response.startswith(('T05','S05')),response
     stepped=r.regs();assert stepped[16]not in [self.format_entry,RET,STOP];receipt['single_stepped_actual_entry_PC_after']=hex(stepped[16]);receipt['actual_entry_instruction_executed']=True
     assert r.command(f'Z0,{self.format_entry:x},2')=='OK';continue
    assert pc in(handlers or{}),('unexpected PC',hex(pc))
    value,event=handlers[pc](r,after);events.append(event);after[4]=value&0xffffffff;after[16]=RET;r.setregs(after)
   assert active is None
   assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'outer Home ABI'
   return None if address in self.void_entries else after[4],events
  finally:
   if active is not None:r.command(f"z0,{active['return_PC_raw']:x},2")
   for pc in stops:assert r.command(f'z0,{pc:x},2')=='OK'
   (self.out/(self.label+'-real-native-format-calls.json')).write_text(json.dumps(self.format_calls,indent=2)+'\n')


from contextlib import contextmanager
@contextmanager
def formatter_empty_download_counts(guests):
    """A new precision input, not an output ignore: ten empty categories.

    The existing29 safety observations leave legitimate different native/C
    category counts. Supply exactly these40B for the independent Home path
    and restore every caller word even on error; capacity outputs are read
    and checked before this cleanup.
    """
    saved=[]
    try:
        for guest in guests:
            saved.append((guest.remote,guest.remote.read(0x22e2ed8,40)))
            guest.remote.write(0x22e2ed8,bytes(40))
        yield
    finally:
        for remote,data in saved:remote.write(0x22e2ed8,data)

def exercise_formatter_abi(guests,lookup,out):
    """Ten equal mouse paths and four explicit capacity safety observations.

    Caller owns all guests/loading/lookup/transport. No formatter result stub:
    true entry ABI, first instruction and real native body return are checked.
    The old factory permits capacity31 and does not warn; only the safe C
    paths execute those eight additional format calls per C guest.
    """
    from launcher_home_oracle_common import fixture_adapters,isolated_phase_input
    import launcher_formatter_home_oracle as home
    import launcher_formatter_capacity_oracle as capacity
    out=Path(out);out.mkdir(parents=True,exist_ok=True);adapters=[]
    try:
        with fixture_adapters(guests,lookup)as base:
            adapters=[FormatterGuestAdapter(g,lookup[i],out,n)for i,(g,n)in enumerate(zip(base,['factory','linked','moved']))]
            with formatter_empty_download_counts(adapters):
                with isolated_phase_input(adapters):ordinary=home.exercise(adapters,lookup,out/'home',indices=tuple(range(10)))
                with isolated_phase_input(adapters):safe=capacity.exercise(adapters,lookup,out/'capacity',categories=(0,3,6,9))
            assert ordinary['case_count']==10 and ordinary['per_function']=={'native_home_proc':10}
            assert[len(a.format_calls)for a in adapters]==[10,18,18]
            observations=[]
            for raw in safe['observations']:
                row=dict(raw);row['function']='native_launcher_scan_downloaded'
                row['raw_RAM_snapshots']=[{**z,'file':'capacity/'+z['file']}for z in row['raw_RAM_snapshots']]
                observations.append(row)
            assert len(observations)==4 and all(not row['native_equals_C']for row in observations)
            return {'result':'PASS','cases':ordinary['cases'],'case_count':10,'function_calls':10,'per_function':ordinary['per_function'],
                'intentional_differences':observations,'scope':{'ordinary_records':10,'separate_capacity_safety_observations':4,
                'subject_invocations_per_guest':14,'exact40B_empty_download_counts_precision_input_restored':True,'native_formatter_real_calls_by_guest':[10,18,18],
                'factory_does_not_reject_or_warn_on_capacity31':True,'native_formatter_entry':'0x20962b4','actual_formatter_endpoints':[hex(a.format_entry)for a in adapters],'recovered_formatter_contracts':[a.formatter_contract for a in adapters],
                'true_ABI':'R6 destination; SP+4 format; SP+8 first variable argument',
                'all_format_entries_exact_expected_fixed_and_variable_arguments':True,
                'all_actual_entry_first_instructions_single_stepped_then_real_body_executed':True,
                'all_real_return_PC_SP_R4_and_output_strings_checked':True,'no_native_formatter_result_or_output_stub':True,
                'format_body_reports':['factory-real-native-format-calls.json','linked-real-native-format-calls.json','moved-real-native-format-calls.json'],
                'local_adapter_no_caller_class_method_or_transport_mutation':True,'old_recovered_entry_guards_retained':True,
                'remaining_GUI_FS_and_resource_receivers_are_explicit_existing_launcher_boundary_fixtures':True}}
    finally:
        for adapter in adapters:adapter.close()
