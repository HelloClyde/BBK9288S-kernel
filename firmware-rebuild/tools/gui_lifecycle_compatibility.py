"""Class dirty-tail output observations; these are never ordinary equal cases."""
from pathlib import Path
import json,struct
from gui_lifecycle_cases import initialize,snapshot,U
def exercise(guests,lookup,out,spec):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);observations=[]
 for label,subject in [('resources','native_gui_lifecycle_InitResources'),('GUI','native_gui_InitGUI')]:
  values=[]
  for i,g in enumerate(guests):
   n=lookup[i];initialize(g,n,spec,i)
   if label=='resources':
    assert g.run(n['native_gui_gal_InitOutput'],[])[0]==1
    assert g.run(n['native_gui_internal_InitDCSystem'],[])[0]==1
    assert g.run(n['native_gui_lifecycle_InitElementColors'],[])[0]==1
   result=g.run(n[subject],[]);assert result[0]==(1 if label=='resources'else 0)
   value=snapshot(g,n,spec);values.append(value);(out/(label+'-full-state-'+str(i)+'.json')).write_text(json.dumps({'return':result,'memory':value},indent=2)+'\n')
  nodes=[]
  data=bytes.fromhex(values[0]['GUI_globals']);heap=bytes.fromhex(values[0]['private_heap'])
  for bucket in range(26):
   node=struct.unpack_from('<I',data,0x20+bucket*4)[0];seen=set()
   while node:
    assert node not in seen;seen.add(node);at=node-0x2720000;name=heap[at:at+16].split(b'\0')[0].decode();nodes.append((node,name));node=struct.unpack_from('<I',heap,at+36)[0]
  assert len(nodes)==12
  differences=[]
  for key in values[0]:
   if key!='private_heap':assert values[0][key]==values[1][key]==values[2][key],('unexpected non-class difference',label,key)
  h=[bytes.fromhex(v['private_heap'])for v in values]
  allowed={node+28:name for node,name in nodes}
  for offset in range(0,len(h[0]),4):
   words=[struct.unpack_from('<I',x,offset)[0]for x in h]
   if len(set(words))==1:continue
   at=0x2720000+offset;assert at in allowed and words==[0x20972d4,0,0],('unexpected full-state difference',label,hex(at),words)
   differences.append({'class':allowed[at],'exact_class_additional_field':hex(at),'width':4,'original_linked_moved_raw32':[hex(x)for x in words]})
  assert len(differences)==12
  observations.append({'function':subject,'label':'default-success-'+label+'-class-dirty-tail-correction','classification':'KNOWN_INITIALIZED_C_ZERO_VERSUS_FACTORY_UNWRITTEN_CONSUMED_STACK_WORD','ordinary_equivalence_case':False,'all_other_compared_bytes_equal':True,'differences':differences,'full_original_linked_moved_states_retained':True,'producer_and_public32bit_consumer_poison_proof':'gui_class_constructor_tail_probe.py','field_masked_or_ignored_in_ordinary_comparisons':False})
 return {'result':'PASS','case_count':0,'function_calls':0,'cases':[],'per_function':{},'intentional_differences':observations,'ordinary_equality_claimed':False,'default_success_observation_count':2}
