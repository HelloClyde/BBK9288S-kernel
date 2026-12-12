from format_oracle_common import *
def exercise_edges(guests,lookup,out):
 out=Path(out);out.mkdir(exist_ok=True);records=[];diagnostics=[]
 def one(fmt,args,label):
  values=[]
  for i,g in enumerate(guests):
   g.remote.write(DATA,b'\xa5'*SIZE);g.remote.write(FMT,fmt+b'\0');g.remote.write(TEXT,b'precision-string\0')
   ret,_=g.run(lookup[i]['native_runtime_sprintf'],[DATA,0x11111111,0x22222222,0x33333333,FMT,*args],subject='native_runtime_sprintf')
   values.append({'return':ret,'RAM':g.remote.read(DATA,SIZE).hex()});diagnostics.append({'label':label,'guest':i,'entry':g.entry_trace[-1],'raw21':g.raw_registers[-1]})
  if values[1:]!=values[:1]*2:
   (out/'first-difference.json').write_text(json.dumps({'format':fmt.hex(),'label':label,'values':values},indent=2));raise AssertionError(label)
  records.append({'function':'native_runtime_sprintf','label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
 for spec in [b'f',b'e']:
  for flags in [b'',b'+',b' ',b'0',b'-',b'+0',b'-0']:
   for value in [-12.5,-0.0,0.125,9.99999]:
    fmt=b'%'+flags+b'32.2'+spec;one(fmt,[*double(value)],f'float-flags-{fmt!r}-{value}')
 for precision in [-3,-1,0,1,30]:
  for width in [-25,0,25]:one(b'%*.*s',[width,precision,TEXT],f'dynamic-string-{width}-{precision}')
 for precision in [-3,0,2,17]:
  one(b'%d|%*.*f|%s|%x',[-17,30,precision,*double(0.125),TEXT,0xabcdef],f'interleaved-precision-{precision}')
 result={'result':'PASS','case_count':len(records),'cases':records,'per_function':{'native_runtime_sprintf':len(records)},'scope':'valid combinations of signs/zero/left padding, dynamic negative precision, and actual mixed scalar/binary64 argument cursor advancement'}
 with gzip.open(out/'cases.json.gz','wt')as f:json.dump(records,f)
 with gzip.open(out/'diagnostics.json.gz','wt')as f:json.dump(diagnostics,f)
 (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');return result
