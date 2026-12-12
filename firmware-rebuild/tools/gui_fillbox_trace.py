"""Test-only local receiver for actual packed72 frame/DMA lifetime observations for Solid62 and packed72.
No function result, caller register or PC is synthesized by this observer.
"""
import struct,json
from test_system_c import OracleGuest
from test_c_recovery import STOP
PUT='native_gui_packed2_PutBox';SOLID='native_gui_packed2_SolidRow';OWNERS={PUT:72,SOLID:62};BLIT='native_gui_packed2_BlitRow';COPY='native_gui_packed2_CopyRow';HW='native_gui_hw_CopyBytes'
STATE=0x229376c;DMA=0x48230

def u32(r,a):return struct.unpack('<I',r.read(a,4))[0]

class CopyRemote:
 def __init__(self,remote,lookup,frame):
  self.remote=remote;self.lookup=lookup;self.frame=frame;self.external={STOP};self.owned=set();self.watches={};self.active=[];self.retired=[];self.dmas=[];self.rows=[];self.current=None;self.raw_normalizations=[];self.negative=set();self.real_entries=[]
  self.positive={lookup[name]:name for name in OWNERS};self.positive.update({lookup[BLIT]:BLIT,lookup[COPY]:COPY,lookup[HW]:HW})
  for name in ['native_gui_FillBox','native_gui_gal_GetFgColor','native_gui_gal_SetFgColor','native_gui_gal_SetClipping','native_gui_gal_FillRect','native_gui_gc_FillRect','native_gui_fb2_DrawHLine']:self.positive[lookup[name]]=name
  for at in self.positive:self.add(at)
 def __getattr__(self,n):return getattr(self.remote,n)
 def add(self,at):
  if at not in self.external and at not in self.owned:assert self.remote.command(f'Z0,{at:x},2')=='OK';self.owned.add(at)
 def unown(self,at):
  if at in self.owned:
   if at not in self.external:assert self.remote.command(f'z0,{at:x},2')=='OK'
   self.owned.remove(at)
 def watch(self,at,kind,row):
  self.watches.setdefault(at,[]).append((kind,row));self.add(at)
 def entry(self,name,v):
  self.real_entries.append({'function':name,'PC':v[16],'SP':v[18],'register_args':list(v[6:10])})
  if name in OWNERS:
   frame=self.frame[name];sp=v[18];row={'id':len(self.retired)+len(self.active),'entry_SP':sp,'frame_first':sp-frame['machine_own_frame_max_bytes'],'frame_end':sp-frame['saved_register_bytes'],'return_PC':u32(self.remote,sp),'active_DMA':0,'sources':[],'DMA':[],'temporary_bytes':OWNERS[name],'owner_function':name,'color':u32(self.remote,v[18]+4)&3 if name==SOLID else None}
   self.active.append(row);self.watch(row['return_PC'],'PutBox',row)
  elif name==BLIT:
   assert self.active,'BlitRow must be inside a real PutBox frame'
   source=u32(self.remote,v[18]+4);owner=self.active[-1]
   assert owner['frame_first']<=source and source+owner['temporary_bytes']<=owner['frame_end'],('packed72 exceeds actual frame',source,owner)
   if owner['owner_function']==SOLID:assert self.remote.read(source,62)==bytes([owner['color']*85])*62,'SolidRow62 not fully initialized'
   if owner['sources']:assert owner['sources'][-1]==source,'same packed automatic object changes address within call'
   owner['sources'].append(source);self.current=owner
   self.rows.append({'owner':owner['id'],'source':source,'entry_SP':v[18],'width':v[9],'pixels':v[6]})
  elif name==COPY:
   assert self.current in self.active and self.current['sources'],'CopyRow reads only a currently owned packed source'
   assert u32(self.remote,STATE+132)==self.current['sources'][-1],'BlitRow must overwrite retired source before CopyRow'
  elif name==HW:
   assert u32(self.remote,DMA+12)&1==0,'new DMA call began while prior transfer active'
   src,dst,size,flags=v[6:10];assert self.active,'DMA copy must complete within PutBox'
   owner=self.active[-1]
   row={'source':src,'destination':dst,'bytes':size,'flags':flags,'input':self.remote.read(src,size).hex(),'owner':owner['id'],'return_PC':u32(self.remote,v[18])}
   owner['active_DMA']+=1;owner['DMA'].append(row);self.dmas.append(row);self.watch(row['return_PC'],'DMA',row)
 def returned(self,pc,v):
  for kind,row in self.watches.pop(pc,[]):
   if kind=='DMA':
    assert u32(self.remote,DMA+12)&1==0,'actual DMA still active at hardware return'
    assert self.remote.read(row['destination'],row['bytes']).hex()==row['input'],'DMA destination differs from submitted source'
    row['complete_before_return']=True
    owner=next(o for o in self.active if o['id']==row['owner']);owner['active_DMA']-=1
   else:
    assert self.active and self.active[-1]is row and not row['active_DMA'],'PutBox retired before synchronous DMA completion'
    assert v[18]==row['entry_SP']+4,'PutBox actual return SP mismatch'
    row['retired_after_DMA_complete']=True;self.retired.append(self.active.pop());self.current=None
  if pc not in self.positive:self.unown(pc)
 def command(self,text):
  if text.startswith(('Z0,','z0,')):
   at=int(text.split(',')[1],16)
   if text.startswith('Z0,'):
    result=self.remote.command(text);self.external.add(at);return result
   self.external.discard(at)
   if at in self.owned:return 'OK'
   return self.remote.command(text)
  result=self.remote.command(text)
  if text!='c':return result
  for unused in range(100000):
   assert result.startswith(('T05','S05')),result
   v=self.remote.regs();pc=v[16]
   assert pc not in self.negative,('old recovered copy body reached',hex(pc))
   was_return=pc in self.watches
   if was_return:self.returned(pc,v)
   if pc in self.external:return result
   if pc not in self.positive:
    if was_return:result=self.remote.command('c');continue
    return result
   self.entry(self.positive[pc],v)
   # Execute the real first opcode; never transfer a PC to a replacement body.
   assert self.remote.command(f'z0,{pc:x},2')=='OK'
   step=self.remote.command('s');assert step.startswith(('T05','S05')),step
   assert self.remote.command(f'Z0,{pc:x},2')=='OK'
   result=self.remote.command('c')
  raise AssertionError('bounded actual copy trace exceeded normal call limit')
 def normalize(self,at,raw):
  result=bytearray(raw)
  if not self.retired:return result
  assert not self.active,'normalization requires actual automatic object return'
  def apply(field,owner,source,offset=0,DMA_register=False):
   if not at<=field<=at+len(result)-4:return
   actual=struct.unpack_from('<I',result,field-at)[0]
   if DMA_register:
    if(actual&0x0fffffff)!=source+offset:return
   elif actual!=source:return
   assert owner['retired_after_DMA_complete']and all(d['complete_before_return']for d in owner['DMA'])
   token=(0xfe000000|owner['temporary_bytes'])if not DMA_register else((actual&0xf0000000)|0x0e000000|(owner['temporary_bytes']<<8)|offset)
   struct.pack_into('<I',result,field-at,token)
   self.raw_normalizations.append({'field':field,'raw':actual,'owner_id':owner['id'],'owner_function':owner['owner_function'],'frame_first':owner['frame_first'],'frame_end':owner['frame_end'],'temporary_bytes':owner['temporary_bytes'],'DMA_complete':True,'DMA_postincrement_offset':offset})
  owner=next((o for o in reversed(self.retired)if o['sources']),None)
  if owner is not None:apply(STATE+132,owner,owner['sources'][-1])
  # A short subsequent CPU-only row leaves the prior completed DMA register
  # unchanged. Qualify that historical value against the actual last DMA's
  # own retired object, never against the newest CPU-only row's frame.
  if self.dmas:
   transfer=self.dmas[-1];dma_owner=next(o for o in self.retired if o['id']==transfer['owner'])
   if transfer['source']in dma_owner['sources']:
    assert transfer['complete_before_return']and transfer['bytes']<=dma_owner['temporary_bytes']
    apply(STATE,dma_owner,transfer['source'])
    apply(DMA+4,dma_owner,transfer['source'],transfer['bytes'],True)
  return result
 def guards(self,addresses):
  self.negative=set(addresses)
  for at in self.negative:self.add(at)
 def close(self):
  assert not self.active and not self.watches,'observer cannot leave an active packed frame or DMA return BP'
  for at in tuple(self.owned):self.unown(at)

class CopyGuest(OracleGuest):
 def __init__(self,guest,lookup,frame):
  self.remote=CopyRemote(guest.remote,lookup,frame);self.void_entries=set(guest.void_entries)
 def close(self):self.remote.close()
