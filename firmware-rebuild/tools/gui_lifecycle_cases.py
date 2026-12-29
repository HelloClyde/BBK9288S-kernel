"""Normal GUI startup support, actual heap/ROS/VBF and ordered IAL MMIO."""
from pathlib import Path
import collections,gzip,hashlib,json,struct
from test_c_recovery import STACK
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
U=lambda r,a:struct.unpack('<I',r.read(a,4))[0]
HEAP=0x2720000;HEAP_BYTES=0x10000;INPUT=0x2708000;OUTPUT=0x2709000;LOG=0x270a000
GPIO_INPUT=((0x402c0,0xf0),(0x402d0,0xc0),(0x402df,0xc0),(0x402d2,0xc0),(0x402ca,0xfc),(0x402c7,0xf0),(0x402c8,0xc0))
INPUT_MMIO=(0x300f02,0x300f04,0x402c0,0x402d0,0x402df,0x402d2,0x402ca,0x402ce,0x402c7,0x402cc,0x402c8,0x402c9,0x40270,0x40277,0x40287,0x40280,0x4026c,0x40262,0x40275,0x40164,0x4014d,0x40165,0x40166,0x40292,0x40269,0x40285)
SOURCE_NAMES=('gui_lifecycle.c','gui_lifecycle_registries.c','gui_lifecycle_colors.c','gui_lifecycle_desktop.c','gui_lifecycle_input.c','gui_lifecycle_vbf.c','gui_lifecycle_classes.c')
def initialize(g,n,spec,index):
 r=g.remote
 from initialized_data_state import run_initialized_data
 run_initialized_data(g,n,spec,g.initialized_data_module,index)
 selectors=[r for r in spec['ROM_provider_slots']if 'initialized_RAM_address'in r]+spec['ROM_font_operation_slots']+spec['ROM_font_lifecycle_slots']+spec['ROM_gui_lifecycle_slots']+spec.get('ROM_gui_event_slots',[])
 for row in selectors:
  at=int(row['initialized_RAM_address'],0);provider=row['provider']
  assert U(r,at)==n[provider],('typed callback input',provider,hex(at),hex(U(r,at)),hex(n[provider]))
 r.write(0x2292500,bytes(0x2000));r.write(0x2319a00,bytes(0xd00));r.write(0x2319df8,W(INPUT+0x1000));r.write(0x2319e00,b'\0\0')
 for sem in (0x2319ed0,0x2319ef4):r.write(sem,W(sem,sem)+b'\x01\x01\0\0')
 r.write((int(spec['fixed_RAM_objects']['native_boot_ram_storage']['address'],16)+16 if 'native_boot_ram_storage'in spec.get('fixed_RAM_objects',{})else int(spec['bindings']['native_fs_initialized'],0)),W(0));r.write(0x2268278,W(0))
 r.write(HEAP,b'\x6a'*HEAP_BYTES);r.write(INPUT,bytes(0x3000));r.write(STACK-4096,bytes(4608))
 from console_state import prepare
 prepare(r);g.lifecycle_known_classes={}
 value,_=g.run(n['native_heap_init'],[HEAP+0x100,HEAP+HEAP_BYTES-0x100]);assert value==0
 # Native factory display dimensions are part of the ordinary160x240 mode.
 r.write(0x23806d4,W(160,240))
 # Valid preserved GPIO fields are nonzero, so an incorrect AND0F versus
 # native EXT-expanded ANDCF cannot pass merely on all-zero port reset data.
 for address,value in GPIO_INPUT:r.write(address,bytes([value]))
 assert r.read(0x40285,1)==b'\0','controlled IAL startup requires quiescent pending factors'
def snapshot(g,n,spec,*,application_idle=None):
 r=g.remote;data=bytearray(r.read(0x2380000,0x15978));heap=bytearray(r.read(HEAP,HEAP_BYTES))
 for row in [r for r in spec['ROM_provider_slots']if 'initialized_RAM_address'in r]+spec['ROM_font_operation_slots']+spec['ROM_font_lifecycle_slots']+spec['ROM_gui_lifecycle_slots']+spec.get('ROM_gui_event_slots',[]):
  at=int(row['initialized_RAM_address'],0);actual=U(r,at);assert actual==n[row['provider']],('typed callback output',row['provider'],hex(actual))
  struct.pack_into('<I',data,at-0x2380000,int(row['original_target'],0))
 # GC_Open's fixed producer copies driver20/24 to GC80/84 and the
 # contiguous15 driver methods28..84 to GC108..164. Verify the exact source
 # and destination fields before canonicalizing their code identities.
 if U(r,0x22925c0)==0x238019c:
  factory=__import__('test_c_recovery').config.SOURCE.read_bytes()[64:]
  for destination,source in [(80,20),(84,24)]+[(108+4*i,28+4*i)for i in range(15)]:
   actual=U(r,0x238019c+destination);assert actual==U(r,0x2380010+source),('GC_Open exact method copy',destination,source)
   original=struct.unpack_from('<I',factory,0x225271c+source-0x2000000)[0]
   struct.pack_into('<I',data,0x19c+destination,original)
 # Actual class_register stores the SDK int4 callback at allocated40B+24;
 # CreateWindowEx consumes that field. Only these traced registry records
 # qualify; unrelated equal words in heap data never do.
 providers={int(f['start'],0):f['name']for f in spec['functions']};actual={n[f['name']]:f['name']for f in spec['functions']}
 for bucket in range(26):
  node=U(r,int(spec['fixed_RAM_objects']['native_gui_class_buckets']['address'],0)+bucket*4);seen=set()
  while node:
   assert HEAP<=node<=HEAP+HEAP_BYTES-40 and node not in seen,('actual class registry chain',hex(node));seen.add(node)
   callback=U(r,node+24);name=actual.get(callback)
   if name is None and callback in providers:assert n[providers[callback]]==callback,('class retained old recovered callback',providers[callback],hex(callback))
   if name is not None:g.lifecycle_known_classes[node+24]=(name,next(int(f['start'],0)for f in spec['functions']if f['name']==name))
   node=U(r,node+36)
 for at,(name,original)in g.lifecycle_known_classes.items():
  if U(r,at)==n[name]:struct.pack_into('<I',heap,at-HEAP,original)
 globals_data=bytearray(r.read(0x2292500,0x2000))
 if any(f['name']=='native_gui_lifecycle_AcquireEvents'for f in spec['functions']) and U(r,0x2293144):
  expected=n['native_gui_lifecycle_AcquireEvents']if application_idle is None else application_idle
  assert U(r,0x2293144)==expected,'actual InitGUI or explicitly owned application IdleHandler producer'
  if application_idle is None:struct.pack_into('<I',globals_data,0x2293144-0x2292500,0x20374a8)
 from console_state import snapshot as console_snapshot
 return {'initialized_data_except_exact_verified_callback_identities':data.hex(),'GUI_globals':globals_data.hex(),'private_heap':heap.hex(),'heap_globals':r.read(0x231a790,20).hex(),'sem1_and_sem4':r.read(0x2319ed0,12).hex()+r.read(0x2319ef4,12).hex(),'errno':U(r,0x2268278),'output':r.read(OUTPUT,256).hex(),'console':console_snapshot(r),'IAL_ordered_MMIO_final_bytes':[{'address':hex(at),'byte':r.read(at,1).hex()}for at in INPUT_MMIO]}
def exercise_support(guests,lookup,out,spec):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
 def case(subject,label,action):
  values=[]
  for i,g in enumerate(guests):
   initialize(g,lookup[i],spec,i);result=action(g,lookup[i],i);values.append({'result':result,'memory':snapshot(g,lookup[i],spec)})
  if values[1:]!=[values[0],values[0]]:
   (out/'first-difference.json').write_text(json.dumps({'function':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(subject+' '+label+' differs; first-difference.json')
  counts[subject]+=1;records.append({'function':subject,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
  with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
  print('GUI lifecycle support PASS',len(records),subject,label,flush=True)
 def direct(name,args=()):return lambda g,n,i:g.run(n[name],[x&0xffffffff for x in args])
 for value,base in [(b'0',0),(b'1234',10),(b'  +256',10),(b'-1',10),(b'0755',0),(b'0xabcdef',0),(b'101010',2),(b'z',36),(b'4294967295',10),(b'4294967296',10),(b'0xffffffff',16),(b'0x100000000',16)]:
  def convert(g,n,i,value=value,base=base):g.remote.write(INPUT,value+b'\0');return g.run(n['native_runtime_strtoul'],[INPUT,OUTPUT,base])
  case('native_runtime_strtoul','ordinary-number-'+value.decode()+'-base'+str(base),convert)
 for name in ('InitDesktopConfiguration','InitDesktopState','InitDesktopCursors','InitDesktopMetrics','InitDesktop','InitMenuPools','TerminateMenuPools','InitNotifyHeap','TerminateNotifyHeap','TerminateDesktopHeaps','InitTimers','TerminateTimers','InitGlyphBuffer','TerminateGlyphBuffer','TextBackendNoop','ResetFontRegistry','TerminateVBF','TerminateRawFonts','InputPointerInitNoop','InputSyncNoop','GetKeyboardState','InputHardwareReset','InputTouchReset','InputKeyboardInitialize'):
  subject='native_gui_lifecycle_'+name;case(subject,'direct-normal-empty-state',direct(subject))
 for name in ('InitializeInputDriver','InitInput','ResetInputState','TerminateInput'):
  subject='native_gui_lifecycle_'+name
  def input_driver(g,n,i,subject=subject):
   g.run(n['native_gui_gal_InitOutput'],[])
   return g.run(n[subject],[])
  case(subject,'real-physical-GC-and-IAL-initialized-record',input_driver)
 for val in (None,b'0x000000',b'0xffffff',b'0x1000000'):
  def colors(g,n,i,val=val):
   g.run(n['native_gui_gal_InitOutput'],[])
   if val is not None:g.remote.write(INPUT,val+b'\0');g.remote.write(0x2380304,W(INPUT))
   return g.run(n['native_gui_lifecycle_InitElementColors'],[])
  case('native_gui_lifecycle_InitElementColors','factory-table'if val is None else'valid-configuration-'+val.decode(),colors)
 for text in (b'Arial',b'vbf-SansSerif-rrncnn-11-13-ISO8859-1'):
  def charset(g,n,i,text=text):g.remote.write(INPUT,W(INPUT+64));g.remote.write(INPUT+64,text+b'\0');return g.run(n['native_gui_vbf_NameCharset'],[INPUT])
  case('native_gui_vbf_NameCharset','font-name-'+text.decode(),charset)
 case('native_gui_lifecycle_InitVBF','allocate-108-byte-VBF-and-actual-register',direct('native_gui_lifecycle_InitVBF'))
 def terminate_vbf(g,n,i):g.run(n['native_gui_lifecycle_InitVBF'],[]);return g.run(n['native_gui_lifecycle_TerminateVBF'],[])
 case('native_gui_lifecycle_TerminateVBF','actual-owned-VBF-free',terminate_vbf)
 for suffix in ('CharWidth','StringWidth','AverageWidth','MaxWidth','Height','Size','Ascent','Descent','BitmapSize','MaxBitmapSize','Bitmap'):
  subject='native_gui_vbf_'+suffix
  for text in (b'A',b'W',b' ',b'\xe9'):
   def operation(g,n,i,subject=subject,text=text,suffix=suffix):
    g.run(n['native_gui_lifecycle_InitVBF'],[]);dev=U(g.remote,0x22930f0)
    g.remote.write(LOG,bytes(72));g.remote.write(LOG+56,W(13));g.remote.write(LOG+64,W(dev));g.remote.write(INPUT,text+b'\0')
    args=[LOG,dev]
    if suffix in ('CharWidth','BitmapSize','Bitmap'):args += [INPUT,1]
    elif suffix=='StringWidth':args +=[INPUT,1,2]
    elif suffix=='Size':args +=[13]
    return g.run(n[subject],args)
   case(subject,'real-VBF-data-'+text.hex(),operation)
 for name in ('progressbar','multiedit','toolbar','treeview','gif'):
  subject='native_gui_'+name+'_register'
  def constructor(g,n,i,subject=subject):
   # Explicit strict factory domain: its unwritten local additional word is0.
   g.remote.write(STACK-8,W(0));return g.run(n[subject],[])
  case(subject,'original-unwritten-tail0-normal-registration',constructor)
  subject='native_gui_'+name+'_unregister'
  def destructor(g,n,i,name=name,subject=subject):
   g.remote.write(STACK-8,W(0));assert g.run(n['native_gui_'+name+'_register'],[])[0]==1
   snapshot(g,n,spec);return g.run(n[subject],[])
  case(subject,'actual-registered-class-normal-unregister',destructor)
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),'function_calls':sum(counts.values()),'full_InitGUI_or_TerminateGUI_claimed':False,'NAND_opened':False}

def exercise_complete(guests,lookup,out,spec):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
 def prerequisite(g,n):
  assert g.run(n['native_gui_gal_InitOutput'],[])[0]==1
  assert g.run(n['native_gui_internal_InitDCSystem'],[])[0]==1
  assert g.run(n['native_gui_lifecycle_InitElementColors'],[])[0]==1
 def case(subject,label,action):
  values=[]
  for i,g in enumerate(guests):
   initialize(g,lookup[i],spec,i);result=action(g,lookup[i],i);values.append({'result':result,'memory':snapshot(g,lookup[i],spec)})
  if values[1:]!=[values[0],values[0]]:
   (out/'first-difference.json').write_text(json.dumps({'function':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(subject+' '+label+' differs; first-difference.json')
  counts[subject]+=1;records.append({'function':subject,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
  with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
  print('GUI lifecycle complete PASS',len(records),subject,label,flush=True)
 def resources(g,n,i):prerequisite(g,n);return g.run(n['native_gui_lifecycle_InitResources'],[])
 case('native_gui_lifecycle_InitGDIResources','actual-raw-and-VBF-fonts-with-C-console',lambda g,n,i:g.run(n['native_gui_lifecycle_InitGDIResources'],[]))
 def gdi_shutdown(g,n,i):
  assert g.run(n['native_gui_lifecycle_InitGDIResources'],[])[0]==1
  return g.run(n['native_gui_lifecycle_TerminateGDIResources'],[])
 case('native_gui_lifecycle_TerminateGDIResources','free-owned-raw-and-VBF-fonts-reset-registry',gdi_shutdown)
 def gdi_small_heap(g,n,i):
  g.run(n['native_heap_init'],[HEAP+0x100,HEAP+0x500]);return g.run(n['native_gui_lifecycle_InitGDIResources'],[])
 case('native_gui_lifecycle_InitGDIResources','real-heap-exhaustion-preserves-factory-success-return',gdi_small_heap)
 def resource_exhaustion(g,n,i):
  g.run(n['native_heap_init'],[HEAP+0x100,HEAP+0x1100]);prerequisite(g,n)
  value=g.run(n['native_gui_lifecycle_InitResources'],[]);assert value[0]==0;return value
 case('native_gui_lifecycle_InitResources','real-caption-allocation-failure-before-class-producers',resource_exhaustion)
 def bad_color(g,n,i):
  g.remote.write(INPUT,b'0x1000000\0');g.remote.write(0x2380304,W(INPUT))
  value=g.run(n['native_gui_InitGUI'],[]);assert value[0]==3;return value
 case('native_gui_InitGUI','defined-configuration-RGB24-upper-bound-failure-stage3',bad_color)
 def initialization_exhaustion(g,n,i):
  g.run(n['native_heap_init'],[HEAP+0x100,HEAP+0x1100])
  value=g.run(n['native_gui_InitGUI'],[]);assert value[0]==4;return value
 case('native_gui_InitGUI','real-caption-allocation-failure-stage4',initialization_exhaustion)
 def shutdown(g,n,i):
  assert g.run(n['native_gui_InitGUI'],[])[0]==0
  before=snapshot(g,n,spec)
  (out/('successful-init-before-application-metadata-'+str(i)+'.json')).write_text(json.dumps(before,indent=2)+'\n')
  # The application assigns meaningful class IDs through the actual public
  # SetWindowClassInfo -> SendMessage -> DesktopProc -> class_info chain.
  # Preceding factory dirty-tail differences remain verbatim above. This is
  # an explicit teardown input, not a canonicalization/mask of those words.
  count=0;assigned=[]
  for bucket in range(26):
   node=U(g.remote,0x2292520+bucket*4)
   while node:
    name=g.remote.read(node,16).split(b'\0')[0];identifier=0xa1100000+count
    g.remote.write(OUTPUT,W(node,16,0,0,0,identifier))
    result,_=g.run(n['native_gui_SetWindowClassInfo'],[OUTPUT]);assert result==1 and U(g.remote,node+28)==identifier
    assigned.append({'name':name.decode(),'id':hex(identifier)});count+=1;node=U(g.remote,node+36)
  assert count==12
  assert g.run(n['native_gui_SetDesktopRect'],[0,0,159,239])[0]==1
  assert U(g.remote,int(spec['fixed_RAM_objects']['native_gui_desk_private_dc']['address'],0))!=0
  snapshot(g,n,spec)
  return g.run(n['native_gui_TerminateGUI'],[])
 case('native_gui_TerminateGUI','application-class-IDs-and-actual-desktop-private-DC-ordered-shutdown',shutdown)
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),'function_calls':sum(counts.values()),'NAND_opened':False}
