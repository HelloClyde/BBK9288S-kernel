"""Exact CALL relocation for an explicitly native GDI backend, not a stub."""
from contextlib import contextmanager
from pathlib import Path
import json,struct
from native_flow import encoded_branch
@contextmanager
def actual_native_GDI_C_calls(guests,lookup,out):
 fixture=json.loads((Path(__file__).parent/'settings-native-C-calls.json').read_text());edits=[];records=[]
 # Once the complete owner is C, its abandoned factory CALL sites are not
 # execution inputs. Keep them unchanged and prove the real owner projection.
 contexts=[getattr(getattr(g,'raw',g),'text_rendering_inputs',None)for g in guests]
 if all(isinstance(c,dict)and'profile'in c for c in contexts):
  spec=contexts[0]['profile'];owners=[]
  for row in fixture['calls']:
   address=int(row['address'],16);size=len(bytes.fromhex(row['original']))
   matches=[f for f in spec['functions']if int(f['start'],0)<=address and address+size<=int(f['end'],0)]
   if len(matches)!=1:break
   owners.append(matches[0])
  if len(owners)==len(fixture['calls']):
   observed=[]
   for i,g in enumerate(guests):
    for row,owner in zip(fixture['calls'],owners):
     address=int(row['address'],16);data=g.remote.read(address,len(bytes.fromhex(row['original'])))
     assert owner['name']in lookup[i]
     if i:assert lookup[i][owner['name']]!=int(owner['start'],0),'recovered GDI owner remains original'
     observed.append((g,address,data));records.append(dict(original_callsite=hex(address),implementation=i,selected_owner=owner['name'],actual_owner_entry=hex(lookup[i][owner['name']]),CALL_bytes_written=False))
   try:
    Path(out).mkdir(parents=True,exist_ok=True);(Path(out)/'actual-native-GDI-C-provider-calls.json').write_text(json.dumps(dict(result='PASS_RECOVERED_OWNERS_NO_ORIGINAL_CALLSITE_WRITES',rows=records),indent=2)+'\n');yield records
   finally:
    for g,address,data in observed:assert g.remote.read(address,len(data))==data
   return
 try:
  for i,g in enumerate(guests):
   if not i:continue
   for row in fixture['calls']:
    a=int(row['address'],16);raw=bytes.fromhex(row['original']);words=struct.unpack('<'+'H'*(len(raw)//2),raw);word=words[-1];ext=tuple(v&8191 for v in words[:-1]);pc=a+len(raw)-2
    assert row['provider']in lookup[i]and lookup[i][row['provider']]!=int(row['original_target'],16)
    target=lookup[i][row['provider']];replacement=struct.pack('<'+'H'*len(words),*encoded_branch(word,ext,pc,target));current=g.remote.read(a,len(raw));assert current in[raw,replacement],(hex(a),current.hex())
    if current!=replacement:g.remote.write(a,replacement);edits.append((g,a,current))
    records.append(dict(row,guest=i,actual_C_target=hex(target),replacement=replacement.hex(),already_linked=current==replacement))
  Path(out).mkdir(parents=True,exist_ok=True);(Path(out)/'actual-native-GDI-C-provider-calls.json').write_text(json.dumps(records,indent=2)+'\n');yield records
 finally:
  for g,a,raw in reversed(edits):g.remote.write(a,raw)
