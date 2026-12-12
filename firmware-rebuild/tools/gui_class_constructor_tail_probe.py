"""Read-only-at-entry observation of real original class descriptor tails."""
from pathlib import Path
import hashlib,json,struct,sys
from test_c_recovery import config,STOP,STACK
from test_system_c import OracleGuest
from oracle_provider_aliases import original_provider_symbols,expand_provider_aliases
from gui_combo_edit_scope import _Guest,_Remote
from gui_lifecycle_cases import initialize,HEAP,HEAP_BYTES,OUTPUT,LOG,U,W
F=Path(__file__).resolve().parents[1]
class RegisterObserver(_Remote):
 def __init__(self,r):super().__init__(r,{STOP});self.events=[];assert self.command('Z0,200cd4e,2')=='OK'
 def command(self,c):
  if c!='c':return super().command(c)
  while True:
   reply=super().command('c');assert reply.startswith(('T05','S05'));v=self.regs()
   if v[16]!=0x200cd4e:return reply
   info=v[6];words=list(struct.unpack('<6I',self.read(info,24)));name=self.read(words[0],32).split(b'\0')[0]
   self.events.append({'PC':hex(v[16]),'caller_return_PC':hex(U(self,v[18])),'descriptor_address':hex(info),'name':name.decode(errors='replace'),'all6_words':[hex(x)for x in words],'info20':hex(words[5])})
   assert super().command('z0,200cd4e,2')=='OK';assert super().command('s').startswith(('T05','S05'));assert super().command('Z0,200cd4e,2')=='OK'
def run():
 out=F/'build/gui-class-tail-original-probe-v2-public-consumer';out.mkdir(parents=True,exist_ok=True);spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());n=expand_provider_aliases(spec,original_provider_symbols(spec));g=OracleGuest(config.SOURCE,out,'factory-tail');r=RegisterObserver(g.remote);a=_Guest(g,r);a.void_entries={n[f['name']]for f in spec['functions']if f['return']=='void'};records=[]
 try:
  for name in ('progressbar','multiedit','toolbar','treeview','gif'):
   for poison in (0,0x13579bdf,0x2468ace0):
    initialize(a,n,spec,0);r.write(STACK-8,W(poison));before=len(r.events)
    value,events=a.run(n['native_gui_'+name+'_register'],[]);assert value==1 and not events
    captured=r.events[before:];assert len(captured)==(2 if name=='multiedit'else 1)
    assert all(e['info20']==hex(poison)for e in captured),(name,hex(poison),captured)
    nodes=[]
    for bucket in range(26):
     node=U(r,0x2292520+bucket*4);seen=set()
     while node:
      assert HEAP<=node<=HEAP+HEAP_BYTES-40 and node not in seen;seen.add(node);actual=U(r,node+28);assert actual==poison
      r.write(OUTPUT,W(node,16,0xaaaaaaaa,0xbbbbbbbb,0xcccccccc,0xdddddddd));ret,_=a.run(n['native_gui_class_info'],[1,OUTPUT]);assert ret==0
      got=list(struct.unpack('<6I',r.read(OUTPUT,24)));assert got==[node,16,0xaaaaaaaa,0xbbbbbbbb,0xcccccccc,poison],got
      replacement=poison^0x55555555;r.write(OUTPUT+20,W(replacement));ret,_=a.run(n['native_gui_class_info'],[0,OUTPUT]);assert ret==0 and U(r,node+28)==replacement
      # Minimal valid control prefix for the public accessors: checked tag1,
      # kind12, and its real registered class node at the documented216B.
      r.write(LOG,bytes(220));r.write(LOG,struct.pack('<HH',1,0x12));r.write(LOG+216,W(node))
      public,_=a.run(0x2030d80,[LOG]);assert public==replacement
      public_new=replacement^0xaaaaaaaa;old,_=a.run(0x2030da4,[LOG,public_new]);assert old==replacement and U(r,node+28)==public_new
      nodes.append({'node':hex(node),'name':r.read(node,16).split(b'\0')[0].decode(),'additional_initial':hex(actual),'GetClassInfo_mask16_read32':hex(got[5]),'SetClassInfo_mask16_write32':hex(replacement),'public_GetWindowClassAdditionalData_read32':hex(public),'public_SetWindowClassAdditionalData_old32':hex(old),'public_new_full32':hex(public_new)})
      node=U(r,node+36)
    records.append({'constructor':name,'caller_prior_stack_word_at_entry_SP_minus8':hex(poison),'return':value,'descriptor_register_calls':captured,'registered_nodes_and_consumers':nodes})
  result={'result':'PASS_FACTORY_POISON_PRODUCER_CONSUMER_OBSERVATION','ordinary_threeway_records':0,'records':records,'case_count':len(records),'source_sha256':hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),'normal_CPU_call_initialization_only':True,'entry_observer_changed_PC_registers_or_descriptor':False,'conclusion':'All5 original constructors leave info+20 unwritten; class_register copies its full32 bits into class_record+28; Get/SetClassInfo mask16 exposes that complete32-bit value. It is not padding and cannot be masked from full state equivalence.'};(out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(result['result'],len(records))
 finally:r.cleanup();g.close()
if __name__=='__main__':run()
