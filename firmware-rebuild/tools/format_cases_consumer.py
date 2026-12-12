from format_oracle_common import *
from format_time_gui_cases import TimeGuiGuest,TimeGuest,GUI,F,initialize,HEAP,HEAP_SIZE,FRAMEBUFFER,FRAMEBUFFER_SIZE,state,STATE as TIME_STATE,word
from format_time_native_bridges import actual_native_GDI_C_calls
from format_consumer_boundary_scope import owned_namespace,bind_outer_ui
class FormatTimeGuest(TimeGuiGuest):
 def __init__(self,*args):
  TimeGuest.__init__(self,*args)
  self.confirm=6;self.created=[];self.callback_fields=[];self.local_pointers=[];self.input_groups={};self.widgets={}
  owned=owned_namespace(self,self.lookup)
  self.handlers,self.observers=GUI.make_handlers(self,owned);self.observers={}
  self.handlers.update({0x2027574:self.text,0x202a60a:self.messagebox,0x2030f4e:self.move,GUI.EXTERNAL_LIST:self.listbox})
  self.formatter_component_contract=bind_outer_ui(self,self.handlers,self.lookup,owned)
  self.format_entries=[]
 def observe_format(self,r,v):
  fmt=F.u32(r,v[18]+4)
  self.format_entries.append({'entry':hex(v[16]),'first8':r.read(v[16],8).hex(),'raw21':v,'entry_stack32':r.read(v[18],32).hex(),'format':self.cstring(fmt).hex(),'arguments':[F.u32(r,v[18]+8+i*4)for i in range(3)]})

def exercise_consumer(raw,lookup,out,spec):
 out=Path(out);out.mkdir(exist_ok=True);guests=[];records=[];diagnostics=[]
 try:
  for i,g in enumerate(raw):guests.append(FormatTimeGuest(g,lookup[i],lookup[0],i,spec))
  (out/'explicit-formatter-component-boundaries.json').write_text(json.dumps([g.formatter_component_contract for g in guests],indent=2)+'\n')
  with actual_native_GDI_C_calls(guests,lookup,out):
   for field in [0,1,2,3,4]:
    for editing,digits in [(0,0),(1,1),(1,2),(1,3)]:
     initialize(guests,lookup);values=[];label=f'actual-Time-fields-{field}-{editing}-{digits}'
     for i,g in enumerate(guests):
      g.remote.write(TIME_STATE,state(2000,2,29,12,59,58,field=field,editing=editing,digits=digits));g.format_entries=[]
      g.observers[lookup[i]['native_runtime_sprintf']]=g.observe_format
      ret,events=g.run(lookup[i]['native_time_PaintTimeFields'],[F.DC,10,12,22]);assert ret is None
      assert len(g.format_entries)==2
      assert not any(e.get('backend')=='sprintf-two-fixed'for e in events)
      regions=[]
      for at,size in [(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(HEAP,HEAP_SIZE),(FRAMEBUFFER,FRAMEBUFFER_SIZE),(TIME_STATE,36)]:
       memory=bytearray(g.remote.read(at,size))
       for slot,name in g.pixel_fields:
        if at<=slot<=at+size-4:
         assert F.u32(g.remote,slot)==lookup[i][name];memory[slot-at:slot-at+4]=word(lookup[0][name])
       regions.append(memory.hex())
      values.append({'return':ret,'events':events,'RAM_exact_named_GUI_pointer_identities':regions,'formats':[{'format':e['format'],'arguments':e['arguments'][:(3 if field<=2 and j==1 or field>2 and j==0 or not editing and j==0 else 2)]}for j,e in enumerate(g.format_entries)]})
      diagnostics.append({'label':label,'guest':i,'format_actual_entries':g.format_entries})
     # The formatter's third unused stack word is diagnostic only. Its real
     # arguments and consumed strings are checked by the renderer output/RAM.
     for v in values:v.pop('formats')
     if values[1:]!=values[:1]*2:
      (out/'first-difference.json').write_text(json.dumps({'label':label,'values':values},indent=2));raise AssertionError(label)
     records.append({'function':'native_time_PaintTimeFields','label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
  result={'result':'PASS','case_count':len(records),'cases':records,'per_function':{'native_time_PaintTimeFields':len(records)},'real_formatter_dependency_calls':len(records)*2,'scope':'actual original/C Time painting consumers execute actual formatter and recovered GUI/pixel algorithms; explicit pre-existing rendering interfaces only'}
  with gzip.open(out/'cases.json.gz','wt')as f:json.dump(records,f)
  with gzip.open(out/'diagnostics.json.gz','wt')as f:json.dump(diagnostics,f)
  (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');return result
 finally:
  for g in reversed(guests):g.close()
