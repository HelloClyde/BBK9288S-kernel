"""Caller-owned GC construction oracle; genuine heap, constructors and raster consumers."""
from pathlib import Path
import collections,hashlib,json,struct
from test_c_recovery import STACK,STOP
from test_system_c import RET
FAMILY_FUNCTIONS=('native_gui_gal_InitOutput','native_gui_gal_AllocateGC','native_gui_gal_FreeGC','native_gui_gc_Open','native_gui_gc_Close','native_gui_gc_MapMemGC','native_gui_gc_AllocateMemGC','native_gui_gc_FreeMemGC','native_gui_fb2_Open','native_gui_fb2_SetPalette','native_gui_fb2_GetPalette','native_gui_fb2_InitializeBuffers','native_gui_gc_MemGCBoxSize','native_gui_gal_SetColorfulPalette')
VOID_CONTRACTS=('native_gui_gal_FreeGC','native_gui_gc_Close','native_gui_gc_FreeMemGC','native_gui_fb2_SetPalette','native_gui_fb2_GetPalette')
SOURCE_GROUP=('gui_gc_lifecycle.c','gui_gc_palette.c')
EXTRA_EXERCISES=()
# Final counts are frozen after the first complete targeted terminal run.
EXPECTED_COUNTS={'exercise':{'cases':169,'function_calls':169,'input_domain_observations':0}}
NATIVE=[('native_gui_gal_InitOutput', 33661990, 33662220, 'int'), ('native_gui_gal_AllocateGC', 33657166, 33657320, 'int'), ('native_gui_gal_FreeGC', 33657320, 33657356, 'void'), ('native_gui_gc_Open', 33662220, 33662526, 'unsigned'), ('native_gui_gc_Close', 33662526, 33662566, 'void'), ('native_gui_gc_MapMemGC', 33662566, 33662616, 'int'), ('native_gui_gc_AllocateMemGC', 33662616, 33662686, 'unsigned'), ('native_gui_gc_FreeMemGC', 33662686, 33662694, 'void'), ('native_gui_fb2_Open', 33583454, 33583468, 'unsigned'), ('native_gui_fb2_SetPalette', 33583468, 33583470, 'void'), ('native_gui_fb2_GetPalette', 33583470, 33583472, 'void'), ('native_gui_fb2_InitializeBuffers', 33575350, 33575374, 'unsigned'), ('native_gui_gc_MemGCBoxSize', 33664156, 33664256, 'int'), ('native_gui_gal_SetColorfulPalette', 33658006, 33658576, 'int')]
A=0x2740000;HEAP=A+0x10000;GC=A+0x200;OUT=A+0x600
RANGES=((A,0x20000),(0x2380000,0x15978),(0x2268098,12),(0x2268148,4),(0x2292500,0x2000),(0x2319e00,0x9b0),(0x3c0000,0x4b00),(0x4029a,1),(0x48230,16),(STACK-0x2000,0x3000),(STOP,2),(RET,2))
def word(r,a):return int.from_bytes(r.read(a,4),'little')
def put(r,a,*v):r.write(a,struct.pack('<'+'I'*len(v),*[x&0xffffffff for x in v]))
class EntryRemote:
 def __init__(self,r,names,lookup,old,prior=()):
  self.r=r;self.owned=set();self.prior=set(prior);self.positive={lookup[n]:n for n in names};self.guards=set(old)-set(self.positive);self.trace=[]
  try:
   for a in set(self.positive)|self.guards:
    if a not in self.prior:assert r.command(f'Z0,{a:x},2')=='OK';self.owned.add(a)
  except BaseException:self.close();raise
 @property
 def remote(self):return self.r
 def __getattr__(self,n):return getattr(self.r,n)
 def close(self):
  for a in tuple(self.owned):assert self.r.command(f'z0,{a:x},2')=='OK';self.owned.remove(a)
 def command(self,c):
  if c!='c':return self.r.command(c)
  while True:
   reply=self.r.command('c');assert reply.startswith(('T05','S05')),reply;v=self.r.regs();a=v[16]
   if a in self.guards:raise AssertionError(('old family body executed',hex(a)))
   if a not in self.positive:return reply
   n=self.positive[a];row={'function':n,'PC':hex(a),'return_PC':hex(word(self.r,v[18])),'regs':v,'stack_args':self.r.read(v[18]+4,16).hex()}
   if n=='native_gui_fb2_SetPalette':
    count=v[8];assert count<=256;row['palette']=self.r.read(v[9],count*4).hex();row['first']=v[7];row['count']=count
   self.trace.append(row)
   assert self.r.command(f'z0,{a:x},2')=='OK';reply=self.r.command('s');assert reply.startswith(('T05','S05')),reply
   assert self.r.command(f'Z0,{a:x},2')=='OK'
   if self.r.regs()[16]==STOP:return reply
class LocalGuest:
 def __init__(self,g,remote,void):self.remote=remote;self.process=g.process;self.void_entries=void
 def run(self,*a,**kw):
  from test_system_c import OracleGuest
  return OracleGuest.run(self,*a,**kw)
def exercise(guests,lookup,out):
 assert len(guests)==len(lookup)==3;out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];adapters=[];records=[];counts=collections.Counter();raw_identity=[]
 spec=guests[0].gc_lifecycle_inputs['profile'];assert spec['source_sha256']=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
 functions={f['name']:f for f in spec['functions']}
 for n,first,last,returns in NATIVE:assert(int(functions[n]['start'],0),int(functions[n]['end'],0),functions[n]['return'])==(first,last,returns),'native GC contract changed'
 native={f['name']:int(f['start'],0)for f in spec['functions']};reverse={v:k for k,v in native.items()};known_gc={0x238019c}
 def norm(data,at,index,gcs=()):
  b=bytearray(data)
  fields=sorted({a for gc in gcs for a in range(gc+72,gc+168,4)if at<=a<=at+len(b)-4})
  # Every normalized location is an actual method field in an observed GC.
  for a in fields:
   value=int.from_bytes(b[a-at:a-at+4],'little');name=next((n for n,v in lookup[index].items()if v==value and n in native),None)
   if name:
    raw_identity.append({'guest':index,'GC_field':hex(a),'provider':name,'actual':hex(value),'native':hex(native[name])});b[a-at:a-at+4]=struct.pack('<I',native[name])
   elif value in reverse and index:raise AssertionError(('method retained old recovered provider',hex(a),reverse[value]))
  return bytes(b)
 def call(name,label,args,writes=(),regions=(),gcs=()):
  results=[]
  for i,g in enumerate(adapters):
   for a,b in writes:g.remote.write(a,b)
   start=len(g.remote.trace);value,events=g.run(lookup[i][name],[x&0xffffffff for x in args]);assert not events
   gcset=set(gcs)
   if name in ('native_gui_gc_Open','native_gui_gc_AllocateMemGC')and value:gcset.add(value);known_gc.add(value)
   if name=='native_gui_gal_AllocateGC'and value==0:gcset.add(word(g.remote,args[4]));known_gc.add(word(g.remote,args[4]))
   memory=[norm(g.remote.read(a,n),a,i,gcset)for a,n in regions]
   palette=[{k:r[k]for k in ('function','first','count','palette')}for r in g.remote.trace[start:]if'palette'in r]
   results.append((value,memory,palette))
  
  if not results[0]==results[1]==results[2]:(out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'results':[(r[0],[x.hex()for x in r[1]],r[2])for r in results]},indent=2))
  assert results[0]==results[1]==results[2],(name,label,[(r[0],[hashlib.sha256(x).hexdigest()for x in r[1]],r[2])for r in results])
  records.append({'function':name,'label':label,'digest':hashlib.sha256(repr(results[0]).encode()).hexdigest()});counts[name]+=1
  return results[0][0]
 def initialize():
  for i,g in enumerate(adapters):
   g.remote.write(A,bytes(0x20000))
   from initialized_data_state import run_initialized_data
   run_initialized_data(g,lookup[i],spec,guests[i].gc_lifecycle_inputs['module'],i)
   for at,row in fields.items():
    ram=int(row['native_consumer_proof']['initialized_RAM_address'],0)
    assert word(g.remote,ram)==lookup[i][row['provider']],'actual initializer word copy differs'
    assert word(g.remote,at)==(int(row['original_target'],0)if i==2 else lookup[i][row['provider']]),'initializer ROM source was not restored'
   put(g.remote,0x23806d4,160,240)
   cb=0x2319ef4;put(g.remote,cb,cb,cb,0x101);g.remote.write(0x2319e00,bytes(2));g.run(lookup[i]['native_heap_init'],[HEAP,HEAP+0xf000])
 def sample(index,at=0x238019c):return adapters[index].remote.read(at,168)
 try:
  import gzip
  from test_c_recovery import ROOT,config
  from native_flow import Image
  from typed_rom_callbacks import validated_callback_slots
  raw=config.SOURCE.read_bytes()[64:]
  with gzip.open(ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz','rt')as stream:ops=json.load(stream)['entries']
  selected=validated_callback_slots(raw,0x2000000,spec,Image(raw,0x2000000,0x2000e54,0x2099016,ops))
  fields={a:r for a,r in selected.items()if r['table_kind']=='GAL_GC_framebuffer_initialization'}
  ROM_receipt=[]
  for i,g in enumerate(guests):
   assert word(g.remote,0x4823c)&1==0,'caller DMA must be inactive'
   inp=g.gc_lifecycle_inputs;assert inp['profile']['source_sha256']==spec['source_sha256']
   for n in FAMILY_FUNCTIONS:assert lookup[i][n]==(native[n]if inp['module']is None else int(inp['module']['symbols'][n],0))
   saved.append((g,g.remote.regs(),[(a,g.remote.read(a,n))for a,n in RANGES]+[(a,g.remote.read(a,4))for a in fields]));void={lookup[i][f['name']]for f in spec['functions']if f['return']=='void'}
   for at,row in fields.items():
    old=int(row['original_target'],0);target=lookup[i][row['provider']];before=word(g.remote,at)
    if i==2:
     assert before==old,'alternate typed input must be the actual factory ROM source'
    else:assert before==target,'factory/linked actual ROM field differs; no linked backfill permitted'
    ROM_receipt.append({'guest':i,'ROM':hex(at),'RAM':row['native_consumer_proof']['initialized_RAM_address'],'provider':row['provider'],'before':hex(before),'actual':hex(word(g.remote,at)),'moved_source_temporarily_relocated_by_initializer_frontdoor':i==2,'output_RAM_patched':False})
   r=EntryRemote(g.remote,FAMILY_FUNCTIONS,lookup[i],set(native[n]for n in FAMILY_FUNCTIONS)if i else(),inp.get('existing_breakpoints',{STOP}));adapters.append(LocalGuest(g,r,void))
  initialize()
  call('native_gui_fb2_InitializeBuffers','normal-static-buffers',[],regions=((0x2268098,8),))
  call('native_gui_fb2_Open','normal-driver-open',[GC],regions=((0x2268098,8),))
  for n in ('native_gui_fb2_SetPalette','native_gui_fb2_GetPalette'):call(n,'valid-noop',[GC,0,0,OUT],regions=((OUT,64),))
  for bpp in [1,2,4,8,16,24,32]:
   for g in adapters:put(g.remote,0x2380010,160,240,bpp,1)
   call('native_gui_gc_Open',f'configured-bits-{bpp}',[GC],writes=((GC,bytes([0x5a])*168),),regions=((GC,168),),gcs=(GC,))
   call('native_gui_gal_SetColorfulPalette',f'actual-palette-{bpp}',[GC],regions=((GC,168),),gcs=(GC,))
  initialize()
  call('native_gui_gal_InitOutput','actual-construct-all-fields',[],regions=((0x23800c0,28),(0x238019c,168),(0x2292a44,68)),gcs=(0x238019c,))
  for i,g in enumerate(adapters):
   assert word(g.remote,0x22925bc)==0x23800c0 and word(g.remote,0x22925c0)==0x238019c
   assert word(g.remote,0x238019c+68)==0x3c2580
  call('native_gui_gc_Close','physical-gc-no-release',[0x238019c],regions=((0x238019c,168),(0x231a790,32)),gcs=(0x238019c,))
  for bits in [1,2,4,8,16,24,32]:
   for width in [1,3,4,7,16,31]:
    pitch=width*(bits//8)if bits>=16 else(width+3)&~3
    call('native_gui_gc_MemGCBoxSize',f'size-{bits}-{width}',[0x238019c,width,5,1,bits,OUT,OUT+4],writes=((OUT,bytes([0xa5])*8),),regions=((OUT,8),))
    assert word(adapters[0].remote,OUT)==pitch*5 and word(adapters[0].remote,OUT+4)==pitch
    call('native_gui_gc_MapMemGC',f'map-{bits}-{width}',[GC,width,5,1,bits,pitch,pitch*5,A+0x1000],writes=((GC,bytes([0x6c])*168),),regions=((GC,168),))
  for planes,bits in [(0,0),(4,2),(2,2),(1,3)]:call('native_gui_gc_MemGCBoxSize',f'normal-parameter-result-{planes}-{bits}',[0x238019c,9,3,planes,bits,OUT,OUT+4],writes=((OUT,bytes([0x7b])*8),),regions=((OUT,8),))
  for flags in [0,1,4,5,6,21]:
   for i,g in enumerate(adapters):
    g.remote.write(GC,sample(i));put(g.remote,GC+64,flags)
   result=call('native_gui_gc_AllocateMemGC',f'source-flags-{flags}',[GC],regions=((HEAP,0x200),(0x231a790,32)),gcs=())
   if result:call('native_gui_gc_FreeMemGC',f'release-flags-{flags}',[result],regions=((HEAP,0x200),(0x231a790,32)),gcs=(result,))
  for bits in [1,2,4,8,16,24,32]:
   for width in [1,4,13]:
    for i,g in enumerate(adapters):
     g.remote.write(GC,sample(i));put(g.remote,GC+20,bits)
    result=call('native_gui_gal_AllocateGC',f'owned-gc-{bits}-{width}',[GC,width,3,123,OUT],writes=((OUT,bytes([0xdd])*4),),regions=((HEAP,0x1000),(OUT,4),(0x231a790,32)),gcs=tuple(known_gc))
    assert result==0
    actual=word(adapters[0].remote,OUT);pitch=word(adapters[0].remote,actual+24);size=word(adapters[0].remote,actual+28)
    assert pitch==(width*(bits//8)if bits>=16 else(width+3)&~3)and size==pitch*3
    for g in adapters:assert g.remote.read(word(g.remote,actual+68),size)==bytes([255])*size
    release='native_gui_gc_Close'if width==13 else'native_gui_gal_FreeGC'
    call(release,f'owned-pair-release-{bits}-{width}',[actual],regions=((HEAP,0x1000),(0x231a790,32)),gcs=tuple(known_gc))
    for g in adapters:assert word(g.remote,0x231a7a0)==0 and word(g.remote,0x231a798)==HEAP,'owned allocation leaked'
  for heap_bytes in [64,256]:
   for i,g in enumerate(adapters):
    g.remote.write(HEAP,bytes(0x1000));g.run(lookup[i]['native_heap_init'],[HEAP,HEAP+heap_bytes]);g.remote.write(GC,sample(i))
   if heap_bytes==64:
    assert call('native_gui_gc_AllocateMemGC','normal-heap-exhaustion-gc',[GC],regions=((HEAP,256),(0x231a790,32)))==0
   assert call('native_gui_gal_AllocateGC',f'normal-heap-exhaustion-{heap_bytes}',[GC,128,16,0,OUT],writes=((OUT,bytes([0xdd])*4),),regions=((HEAP,512),(OUT,4),(0x231a790,32)),gcs=tuple(known_gc))==0xffffffff
   for g in adapters:assert word(g.remote,0x231a7a0)==0
  for i,g in enumerate(adapters):
   g.remote.write(HEAP,bytes(0x10000));g.run(lookup[i]['native_heap_init'],[HEAP,HEAP+0xf000])
  from gui_gc_lifecycle_consumers import run as consumers
  consumer_records,consumer_counts=consumers(adapters,lookup,[g.gc_lifecycle_inputs for g in guests],out)
  records.extend(consumer_records);counts.update(consumer_counts)
  result={'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),'function_calls':sum(counts.values()),'input_domain_corrections':[],'input_domain_observation_count':0,'scope':'Real native data-copy and GC construction; standard physical2bpp driver, actual heap/compatible DC, bitmap scaling/key/opaque pixels. SDK172/native168 prefix difference explicit. Exact method-field identities only, all other compared bytes strict. No custom driver rejection-path dynamic claim, silicon arbitration or system completion claim. Caller owns guests/STOP/transport; only alternate exact catalog fields rebound and restored.', 'actual_entry_counts':[dict(collections.Counter(r['function']for r in g.remote.trace))for g in adapters]}
  (out/'actual-initialization-ROM-fields.json').write_text(json.dumps(ROM_receipt,indent=2))
  assert len(records)==169 and set(counts)==set(FAMILY_FUNCTIONS)and all(counts.values())
  (out/'trace.json').write_text(json.dumps([g.remote.trace for g in adapters]));(out/'typed-GC-identities.json').write_text(json.dumps(raw_identity));return result
 finally:
  for g in adapters:g.remote.close()
  for g,v,regions in reversed(saved):
   for a,b in regions:g.remote.write(a,b)
   g.remote.setregs(v);assert g.remote.regs()==v
   for a,b in regions:assert g.remote.read(a,len(b))==b,('scope restore',hex(a))
