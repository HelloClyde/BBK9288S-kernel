"""Actual initialized GUI/font/block-heap consumers, with explicit class input."""
from pathlib import Path
import collections,gzip,hashlib,json
from gui_lifecycle_cases import initialize,snapshot,HEAP,OUTPUT,INPUT,U,W
def active_gui(g,n,index,spec,out,label):
 assert g.run(n['native_gui_InitGUI'],[])[0]==0
 before=snapshot(g,n,spec)
 (out/(label+'-default-init-'+str(index)+'.json')).write_text(json.dumps(before,indent=2)+'\n')
 count=0;assigned=[]
 for bucket in range(26):
  node=U(g.remote,0x2292520+bucket*4)
  while node:
   name=g.remote.read(node,16).split(b'\0')[0];identifier=0xa1100000+count
   g.remote.write(OUTPUT,W(node,16,0,0,0,identifier));value,_=g.run(n['native_gui_SetWindowClassInfo'],[OUTPUT]);assert value==1 and U(g.remote,node+28)==identifier
   assigned.append({'name':name.decode(),'class_metadata':identifier});count+=1;node=U(g.remote,node+36)
 assert count==12
 assert g.run(n['native_gui_SetDesktopRect'],[0,0,159,239])[0]==1
 assert U(g.remote,int(spec['fixed_RAM_objects']['native_gui_desk_private_dc']['address'],0))!=0
 snapshot(g,n,spec);return assigned
def exercise(guests,lookup,out,spec):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
 def case(subject,label,action):
  values=[]
  for i,g in enumerate(guests):
   initialize(g,lookup[i],spec,i);result=action(g,lookup[i],i);values.append({'result':result,'memory':snapshot(g,lookup[i],spec)})
  if values[1:]!=[values[0],values[0]]:
   (out/'first-difference.json').write_text(json.dumps({'function':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(label+' differs; first-difference.json')
  counts[subject]+=1;records.append({'function':subject,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
  with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
  print('GUI lifecycle natural PASS',len(records),label,flush=True)
 def font_repeat(g,n,i):
  assert g.run(n['native_gui_lifecycle_InitGDIResources'],[])[0]==1
  g.run(n['native_gui_lifecycle_TerminateGDIResources'],[])
  result=g.run(n['native_gui_lifecycle_InitGDIResources'],[]);assert result[0]==1
  assert U(g.remote,0x2380434)==13 and U(g.remote,0x2380438)==3
  return result
 case('native_gui_lifecycle_InitGDIResources','real-font-init-shutdown-init-registry-generation',font_repeat)
 for init,term,heaps in [('InitMenuPools','TerminateMenuPools',(0x2292f18,0x2292f28,0x2292f38)),('InitNotifyHeap','TerminateNotifyHeap',(0x2293708,)),('InitDesktop','TerminateDesktopHeaps',(0x2293200,0x22931f0))]:
  subject='native_gui_lifecycle_'+term
  def allocated(g,n,i,init=init,subject=subject,heaps=heaps):
   assert g.run(n['native_gui_lifecycle_'+init],[])[0]==1
   allocations=[]
   for heap in heaps:
    value,_=g.run(n['native_gui_block_alloc'],[heap]);assert value;allocations.append(value)
   result=g.run(n[subject],[]);return {'return':result,'actual_block_allocations':allocations}
  case(subject,'actual-owned-block-heaps-'+term,allocated)
 def timer_records(g,n,i):
  assert g.run(n['native_gui_lifecycle_InitTimers'],[])[0]==1
  allocations=[]
  for slot,size in ((0,12),(7,44),(15,28)):
   value,_=g.run(n['native_runtime_malloc'],[size]);assert value;g.remote.write(value,bytes([slot+1])*size);g.remote.write(0x229371c+slot*4,W(value));allocations.append(value)
  result=g.run(n['native_gui_lifecycle_TerminateTimers'],[]);assert result[0]==1 and g.remote.read(0x229371c,64)==bytes(64)
  return {'return':result,'actual_owned_timer_records':allocations}
 case('native_gui_lifecycle_TerminateTimers','three-real-timer-records-freed-in-table-order',timer_records)
 for label,font_type,family,charset,height,text,length,ops in [('VBF-ASCII',b'vbf',b'SansSerif',b'ISO8859-1',13,b'Natural VBF',0xffffffff,0x23805ac),('RAW-ROM-GBK',b'rbf',b'song',b'GBK',16,b'\xd6\xd0A\xce\xc4',5,0x238043c),('VBF-zero-length',b'vbf',b'SansSerif',b'ISO8859-1',13,b'Zero',0,0x23805ac)]:
  def paint(g,n,i,label=label,font_type=font_type,family=family,charset=charset,height=height,text=text,length=length,ops=ops):
   assigned=active_gui(g,n,i,spec,out,label)
   for at,value in [(INPUT,font_type),(INPUT+32,family),(INPUT+64,charset),(INPUT+128,text)]:g.remote.write(at,value+b'\0')
   font,_=g.run(n['native_gui_CreateLogFont'],[INPUT,INPUT+32,INPUT+64,*b'rrncnn',height,0]);assert font
   dev=U(g.remote,font+64);assert U(g.remote,dev+88)==ops,('actual selected FontOps producer',hex(U(g.remote,dev+88)),hex(ops))
   old,_=g.run(n['native_gui_SelectFont'],[0,font]);assert old
   g.remote.write(0x3c0000,b'\x55'*9600);g.remote.write(0x3c2580,b'\x55'*9600)
   width,events=g.run(n['native_gui_TextOutLen'],[0,3,5,INPUT+128,length]);assert not events
   front=g.remote.read(0x3c2580,9600);shadow=g.remote.read(0x3c0000,9600)
   if length==0:assert width==0 and front==b'\x55'*9600
   else:assert width>0 and front!=b'\x55'*9600
   previous,_=g.run(n['native_gui_SelectFont'],[0,old]);assert previous==font;g.run(n['native_gui_DestroyLogFont'],[font])
   g.run(n['native_gui_TerminateGUI'],[])
   return {'width':width,'front_pixels':front.hex(),'shadow_pixels':shadow.hex(),'actual_font_object':font,'actual_SBC_device':dev,'borrowed_FontOps_record':ops,'application_class_metadata':assigned,'font_selection_restored_then_owned_object_destroyed':True}
  case('native_gui_TextOutLen','actual-InitGUI-to-font-select-pixels-to-TerminateGUI-'+label,paint)
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),'function_calls':sum(counts.values()),'actual_TextOutLen_consumers':3,'default_class_dirty_tail_snapshots_retained_before_public_application_assignment':True,'NAND_opened':False}
