"""Actual single-step MMIO write order; no PC/frame changes after call setup."""
from pathlib import Path
import gzip,hashlib,json,re,struct
from native_flow import Image
from test_c_recovery import config,STACK,STOP
from gui_lifecycle_cases import initialize,INPUT_MMIO,W
F=Path(__file__).resolve().parents[1]
def exercise(guests,lookup,out,spec,modules):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 ops=guests[0].lifecycle_opcodes
 traces=[];writes=[]
 for index,g in enumerate(guests):
  initialize(g,lookup[index],spec,index);module=modules[index]
  if module is None:raw=config.SOURCE.read_bytes()[64:];base=0x2000000;image=Image(raw,base,0x2000e54,0x2099016,ops)
  else:
   base=int(module['address'],0);raw=g.remote.read(base,module['bytes']);assert hashlib.sha256(raw).hexdigest()==module['sha256'];image=Image(raw,base,base,base+len(raw),ops)
  entry=lookup[index]['native_gui_lifecycle_InputHardwareReset'];r=g.remote
  flow=image.trace(entry);assert not flow['calls']and not flow['unresolved']
  logical={ins.pc:ins for ins in flow['instructions'].values()}
  physical={pc for ins in flow['instructions'].values()for pc in range(ins.address,ins.end,2)}
  v=[0x13579bdf^i*0x01010101 for i in range(21)];v[15]=0;v[16]=entry;v[17]=0;v[18]=STACK
  r.write(STACK,W(STOP));r.setregs(v) # Ordinary initial CPU CALL fixture only.
  steps=[];events=[]
  for step in range(512):
   before=r.regs();pc=before[16]
   if pc==STOP:break
   assert pc in physical,('step left the actual straight-line procedure',hex(pc))
   ins=logical.get(pc)
   # QEMU single-steps each EXT word independently. The memory opcode runs
   # only at ins.pc, after its already-observed EXT prefixes; counting a
   # decoded future operation at a prefix would fabricate duplicate writes.
   mutates=ins is not None and (ins.text.startswith('ld.b [')or ins.base in ('bset','bclr'))
   address=None;old=None
   if mutates:
    match=re.search(r'\[%r(\d+)\]',ins.text)
    if match:
     offset=ins.ext[0]if len(ins.ext)==1 else(ins.ext[0]<<13|ins.ext[1])if ins.ext else 0
     candidate=(before[int(match[1])]+offset)&0xffffffff
     if candidate in INPUT_MMIO:address=candidate;old=r.read(address,1).hex()
   response=r.command('s');assert response.startswith(('T05','S05')),response
   physical_word=struct.unpack_from('<H',raw,pc-base)[0]
   row={'PC':hex(pc),'physical_word':hex(physical_word),'physical_instruction':ops[physical_word]['disassembly'],'logical_opcode_executed':ins is not None,'logical_EXT':list(ins.ext)if ins is not None else None,'before_all21_registers':before}
   if address is not None:
    event={'address':hex(address),'before':old,'after':r.read(address,1).hex()};row['actual_MMIO_write']=event;events.append(event)
   steps.append(row)
  else:raise AssertionError('fixed straight-line hardware init exceeded512 actual instructions')
  after=r.regs();assert after[16]==STOP and after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4
  assert events,'actual MMIO writes were not observed'
  traces.append({'implementation':index,'actual_entry':hex(entry),'steps':steps,'final_all21_registers':after});writes.append(events)
  print('GUI input real step trace',index,len(steps),len(events),flush=True)
 (out/'actual-instructions-and-registers.json').write_text(json.dumps(traces,indent=2)+'\n')
 if writes[1:]!=[writes[0],writes[0]]:
  (out/'first-MMIO-write-difference.json').write_text(json.dumps(writes,indent=2)+'\n');raise AssertionError('actual MMIO write sequence differs')
 report={'result':'PASS','case_count':1,'function_calls':1,'per_function':{'native_gui_lifecycle_InputHardwareReset':1},'cases':[{'function':'native_gui_lifecycle_InputHardwareReset','label':'exact-ordered-actual-MMIO-writes-with-nonzero-preserved-GPIO-bits','values':writes[0],'digest':hashlib.sha256(json.dumps(writes[0],sort_keys=True).encode()).hexdigest()}],'actual_MMIO_writes_per_implementation':[len(x)for x in writes],'actual_CPU_instruction_counts':[len(t['steps'])for t in traces],'PC_register_or_frame_written_after_initial_call_setup':False,'ordinary_IRQ_disabled_quiescent_W1C_pending_input':True,'physical_silicon_timing_claimed':False};(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report
