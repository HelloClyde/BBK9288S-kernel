from format_oracle_common import *
from format_caller_probe import build_probe
def exercise_callers(guests,lookup,out):
 out=Path(out);out.mkdir(exist_ok=True);meta,code=build_probe(out/'probe');records=[];diagnostics=[];observations=[]
 for caller,fmt in [('format_probe_integer',b'%d:%08X:%s:%c:%*.*u'),('format_probe_float',b'%.2f/%.4e/%#.3g'),('format_probe_words',b'%d:%08X:%s:%c:%*.*u')]:
  values=[]
  for i,g in enumerate(guests):
   g.remote.write(DATA,b'\xa5'*SIZE);g.remote.write(FMT,fmt+b'\0');g.remote.write(TEXT,b'variadic C caller\0');g.remote.write(0x27d0000,code)
   target=lookup[i]['native_runtime_sprintf']
   if caller=='format_probe_words'and i:target=lookup[i]['native_format_sprintf_words']
   # The adapter has the exact legacy word signature; the original entry's
   # machine contract is the authority for that historical word consumer.
   name='native_format_sprintf_words'if caller=='format_probe_words'else'native_runtime_sprintf'
   if name not in lookup[i]or target!=lookup[i][name]:
    rows=dict(lookup[i]);rows[name]=target;previous=g.lookup;g.lookup=rows
   else:previous=None
   try:ret,_=g.run(int(meta['symbols'][caller],0),[target,DATA,FMT,TEXT],subject=name)
   finally:
    if previous is not None:g.lookup=previous
   values.append({'return':ret,'RAM':g.remote.read(DATA,SIZE).hex()})
   diagnostics.append({'caller':caller,'guest':i,'actual_formatter_entry':g.entry_trace[-1],'raw21':g.raw_registers[-1]})
  if values[1:]!=values[:1]*2:
   (out/'first-difference.json').write_text(json.dumps({'caller':caller,'values':values},indent=2));raise AssertionError(caller)
  record={'function':name,'label':caller,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()}
  (observations if caller=='format_probe_words'else records).append(record)
 result={'result':'PASS','case_count':2,'cases':records,'per_function':{'native_runtime_sprintf':2},'ordinary_C_helper_ABI_observations':observations,'actual_calls':3,'scope':'two original sprintf subjects use real typed C pointer callers; one legacy address-word ordinary C helper equivalence is separate and is not an additional original function subject'}
 with gzip.open(out/'cases.json.gz','wt')as f:json.dump(records,f)
 with gzip.open(out/'diagnostics.json.gz','wt')as f:json.dump(diagnostics,f)
 (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');return result
