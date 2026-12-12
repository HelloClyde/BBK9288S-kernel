"""Caller-owned, normal byte-DMA copy domain; no result stubs or private loaders."""
from pathlib import Path
import hashlib,json,struct,collections
from test_c_recovery import STOP,STACK
from test_system_c import RET
FAMILY_FUNCTIONS=('native_gui_hw_CopyBytes',)
VOID_CONTRACTS=FAMILY_FUNCTIONS
EXTRA_EXERCISES=()
SOURCE_GROUP=('gui_hw_copy.c',)
EXPECTED_COUNTS={'exercise':{'cases':476,'function_calls':476,'input_domain_observations':0}}
ARENA=0x2740000;SIZE=0x3000;DMA=0x48230;TRIGGER=0x4029a
RANGES=((ARENA,SIZE),(DMA,16),(TRIGGER,1),(STACK-0x1000,0x2000),(RET,2))

def exercise(guests,lookup,out):
 assert len(guests)==len(lookup)==3
 out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];guards=[];records=[];raw_registers=[]
 scenarios=[]
 for size in [1,2,3,4,7,8,15,16,24,25,32,60,62,64,72,159,160,240,320,960,4096]:
  for offset in range(4):
   for destination in range(4):scenarios.append((size,offset,destination,0,True,f'bytes-{size}-src{offset}-dst{destination}'))
 for high in [0,0x400,0xa00,0x1000]:
  for ie in [0,16]:
   for ccr in range(16):scenarios.append((62,1,3,high|ie|ccr,True,f'PSR-{high|ie|ccr:x}'))
 for phase in range(4):
  for index,size in enumerate([23,62,160]):scenarios.append((size,phase,3-phase,0x10,index==0,f'sequence-{phase}-{index}'))
 assert len(scenarios)==476
 try:
  for i,g in enumerate(guests):
   r=g.remote;assert int.from_bytes(r.read(DMA+12,4),'little')&1==0,'caller DMA must be inactive'
   saved.append((g,r.regs(),[(a,r.read(a,n))for a,n in RANGES]))
   if i:
    assert lookup[i][FAMILY_FUNCTIONS[0]]!=lookup[0][FAMILY_FUNCTIONS[0]],'C provider not linked'
    prior=getattr(g,'hw_copy_inputs',{}).get('existing_breakpoints',frozenset({STOP}))
    if lookup[0][FAMILY_FUNCTIONS[0]]not in prior:
     assert r.command(f'Z0,{lookup[0][FAMILY_FUNCTIONS[0]]:x},2')=='OK';guards.append(r)
  for size,offset,destination,psr,reset,label in scenarios:
   results=[];reg_rows=[]
   for i,g in enumerate(guests):
    r=g.remote
    if reset:r.write(ARENA,bytes((j*37+size)&255 for j in range(SIZE)));r.write(DMA,bytes(16))
    before=r.read(ARENA,SIZE);expected=bytearray(before);expected[0x1800+destination:0x1800+destination+size]=before[offset:offset+size]
    r.write(STACK,struct.pack('<I',STOP));r.write(RET,bytes.fromhex('4006'))
    v=[0x13579bdf^j*0x01010101 for j in range(21)];v[6:10]=[ARENA+offset,ARENA+0x1800+destination,size,0x77000000];v[15]=0;v[16]=lookup[i][FAMILY_FUNCTIONS[0]];v[17]=psr;v[18]=STACK;r.setregs(v)
    reply=r.command('c');after=r.regs();assert reply.startswith(('S05','T05'))and after[16]==STOP,(label,reply,list(map(hex,after)))
    assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,'actual C33 callee-save/SP contract'
    assert after[19:]==v[19:],'multiply registers clobbered'
    actual=r.read(ARENA,SIZE);assert actual==expected,(label,i,'byte copy/guard mismatch')
    mmio=r.read(DMA,16);count,source,dest,control=struct.unpack('<4I',mmio)
    assert(count,source,dest,control)==(0x80000000,(ARENA+offset+size)|0x30000000,(ARENA+0x1800+destination+size)|0x70000000,0),'normal synchronous DMA completion state'
    assert after[17]==((psr&~15)|0x12),'original IE enabled and observed completion flags'
    results.append({'arena':actual.hex(),'DMA':mmio.hex(),'trigger':r.read(TRIGGER,1).hex(),'PSR':after[17],'SP':after[18]});reg_rows.append({'before':v,'after':after})
   if results[1:]!=[results[0]]*2:
    (out/'first-difference.json').write_text(json.dumps({'label':label,'results':results},indent=2));raise AssertionError(label)
   records.append({'function':FAMILY_FUNCTIONS[0],'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()});raw_registers.append({'label':label,'guests':reg_rows})
   if len(records)%100==0:print('HW byte copy PASS',len(records),flush=True)
  (out/'architectural-register-observations.json').write_text(json.dumps(raw_registers))
  assert len(records)==476
  # Aggregate adapter metadata never adds observer hits to ordinary calls.
  return {'result':'PASS','cases':records,'case_count':len(records),'function_calls':len(records),'per_function':{FAMILY_FUNCTIONS[0]:len(records)},'input_domain_observations':[],'scope':'Valid nonoverlapping byte buffers, count1..4096, actual packed-pixel flags77000000. Full pixels/guard bytes, MMIO, PSR, callee-save/SP and multiply registers strict; incidental caller-scratch outputs recorded but not public void return ABI. No zero-count or undocumented DMA mode claim.'}
 finally:
  for r in guards:assert r.command(f'z0,{lookup[0][FAMILY_FUNCTIONS[0]]:x},2')=='OK'
  for g,v,regions in reversed(saved):
   for a,data in regions:g.remote.write(a,data)
   g.remote.setregs(v);assert g.remote.regs()==v
   for a,data in regions:assert g.remote.read(a,len(data))==data,('caller memory/MMIO restore',hex(a))
