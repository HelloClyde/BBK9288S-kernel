"""Caller-owned MoveWindow/BitBlt10 oracle. No guest construction/build/load.
Reserve2740000..2758000,2292500..2294500,2319E00..231A7B0,
2380248..2380258,2380500..2380900,226809C,226814C,2268278,
low000..100,48230..48240,27FD000..27FF000 and caller RET bytes.
All ranges and21 architectural regs are restored. Caller STOP remains owned
by the caller; only this local adapter's breakpoints are borrowed.
"""
from pathlib import Path
import json,gzip,hashlib
from native_flow import Image
from audit_c_stack import own_frame
from test_c_recovery import config,ROOT,STOP,STACK
from test_system_c import RET
from gui_move_bitblt_trace import CopyGuest
import gui_move_bitblt_direct as direct
import gui_move_bitblt_consumer as consumer
FAMILY_FUNCTIONS=('native_gui_MoveWindow','native_gui_BitBlt','native_gui_gal_CopyBox','native_gui_gal_CrossBlit','native_gui_fb2_CopyBox','native_gui_fb2_Blit','native_gui_packed2_GetBox','native_gui_packed2_PutBox','native_gui_packed2_GetRow','native_gui_packed2_UnpackRow')
VOID_CONTRACTS=tuple(n for n in FAMILY_FUNCTIONS if n not in ['native_gui_MoveWindow','native_gui_gal_CopyBox','native_gui_gal_CrossBlit'])
EXTRA_EXERCISES=('exercise_ListBox_move',)
EXPECTED_COUNTS={'exercise':{'cases':670,'function_calls':670,'input_domain_observations':0},'exercise_ListBox_move':{'cases':32,'function_calls':32,'input_domain_observations':2}}
SOURCE_GROUP=('gui_bitblt_pixels.c','gui_bitblt_gal.c','gui_bitblt_window.c')
RANGES=((0,256),(0x48230,16),(0x226809c,4),(0x226814c,4),(0x2268278,4),(0x2292500,0x2000),(0x2319e00,0x9b0),(0x2380248,16),(0x2380500,0x400),(0x2740000,0x18000),(STACK-0x1000,0x2000),(RET,2))

def frame_contracts(guests,lookup):
 path=ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz'
 with gzip.open(path,'rt')as f:ops=json.load(f)['entries']
 result=[]
 for index,(g,table)in enumerate(zip(guests,lookup)):
  inputs=getattr(g,'move_bitblt_inputs',None)
  assert isinstance(inputs,dict)and set(inputs)=={'profile','module'},'caller must supply read-only profile and actual per-guest module metadata'
  spec=inputs['profile'];providers={f['name']:f for f in spec['functions']}
  assert set(FAMILY_FUNCTIONS)<=providers.keys()
  if index==0:
   assert inputs['module']is None
   for name in FAMILY_FUNCTIONS:assert table[name]==int(providers[name]['start'],0)
   raw=config.SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==spec['source_sha256']
   memory=Image(raw[64:],0x2000000,0x2000e54,0x2099016,ops)
  else:
   meta=inputs['module'];base=int(meta['address'],0);end=base+meta['bytes']
   assert 0x2396000<=base<end<0x2400000,'actual module must avoid payload and oracle RAM'
   for name in FAMILY_FUNCTIONS:assert table[name]==int(meta['symbols'][name],0)and base<=table[name]<end
   data=g.remote.read(base,meta['bytes']);assert hashlib.sha256(data).hexdigest()==meta['sha256'],'guest loaded module differs from supplied metadata'
   memory=Image(data,base,base,end,ops)
  from hw_copy_provider_contract import actual_HW_entry
  actual_HW_entry(g,table,index)
  start=table['native_gui_packed2_PutBox'];flow=memory.trace(start);last=max(i.end for i in flow['instructions'].values());frame=own_frame(memory,start,last);first=memory.decode(start)
  assert first.word&0xfff0==0x0200 and not first.ext,'packed buffer saved-register prologue changed'
  frame.update(entry=hex(start),end=hex(last),saved_register_bytes=4*(1+(first.word&15)))
  result.append(frame)
 return result

def _run(guests,lookup,out,kind):
 assert len(guests)==len(lookup)==3
 out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];adapters=[]
 frames=frame_contracts(guests,lookup)
 try:
  for index,g in enumerate(guests):
   assert int.from_bytes(g.remote.read(0x4823c,4),'little')&1==0,'caller DMA must be stopped'
   saved.append((g,g.remote.regs(),[(at,g.remote.read(at,size))for at,size in RANGES]))
   from hw_copy_provider_contract import actual_HW_entry
   table=dict(lookup[index]);table['native_gui_hw_CopyBytes']=actual_HW_entry(g,lookup[index],index)
   adapter=CopyGuest(g,table,frames[index]);adapter.void_entries.update(table[n]for n in VOID_CONTRACTS);adapter.void_entries.add(table['native_gui_hw_CopyBytes'])
   if index:adapter.remote.guards({lookup[0][n]for n in FAMILY_FUNCTIONS}|({0x2005332}if table['native_gui_hw_CopyBytes']!=0x2005332 else set()))
   adapters.append(adapter)
  result=(direct if kind=='direct'else consumer).exercise(adapters,lookup,out)
  expected=EXPECTED_COUNTS['exercise'if kind=='direct'else'exercise_ListBox_move']
  assert len(result['cases'])==expected['cases']and sum(result['per_function'].values())==expected['function_calls']and len(result['input_domain_observations'])==expected['input_domain_observations'],'frozen subject/scenario accounting changed'
  assert result['result']=='PASS'
  result['case_count']=len(result['cases']);result['function_calls']=sum(result['per_function'].values())
  result['input_domain_corrections']=result['input_domain_observations']
  result['compatibility_observation_scope']='Two reachable native inactive-padding values versus deterministic C initialization; not extra ordinary equivalence cases.'
  trace=[{'frame':frames[i],'retired':a.remote.retired,'DMA':a.remote.dmas,'exact_pointer_identity_normalizations':a.remote.raw_normalizations}for i,a in enumerate(adapters)]
  (out/'actual-copy-frame-DMA-lifetime.json').write_text(json.dumps(trace,indent=2)+'\n')
  (out/'safe-padding-observations.json').write_text(json.dumps(result['input_domain_observations'],indent=2)+'\n')
  result['scope']='Real normal copy bodies; pointer identity only after actual72B frame/DMA retirement proof. Native inactive packed guard differences are separate observations; valid framebuffer, window, heap and event bytes remain strict. Existing typed font/bitmap/metric boundaries remain explicit in ListBox consumer.'
  return result
 finally:
  for a in adapters:
   # On success all return scopes are closed; on failure remove only owned
   # observers/fixture BPs before restoring caller memory and registers.
   for at in tuple(a.remote.owned):a.remote.unown(at)
   for at in tuple(a.remote.external-{STOP}):a.remote.remote.command(f'z0,{at:x},2')
  for g,registers,regions in reversed(saved):
   for at,data in regions:g.remote.write(at,data)
   g.remote.setregs(registers)
   assert g.remote.regs()==registers,'caller architectural state not restored'
   for at,data in regions:assert g.remote.read(at,len(data))==data,('caller RAM/MMIO not restored',hex(at))

def exercise(guests,lookup,out):return _run(guests,lookup,out,'direct')
def exercise_ListBox_move(guests,lookup,out):return _run(guests,lookup,out,'consumer')
