"""Exact CALL relocation for an explicitly native GDI backend, not a stub."""
from contextlib import contextmanager
from pathlib import Path
import json,struct
from native_flow import encoded_branch
@contextmanager
def actual_native_GDI_C_calls(guests,lookup,out):
 fixture=json.loads((Path(__file__).parent/'fixtures/resource-native-C-calls.json').read_text());edits=[];records=[]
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
