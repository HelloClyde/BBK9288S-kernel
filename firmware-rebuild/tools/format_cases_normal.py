from format_oracle_common import *
def exercise(guests,lookup,out):
 out=Path(out);out.mkdir(exist_ok=True);records=[];counts=collections.Counter();diagnostics=[]
 def one(name,args,label,writes=(),variadic=False):
  values=[]
  for i,g in enumerate(guests):
   g.remote.write(DATA,b'\xa5'*SIZE);g.remote.write(0x2292284,b'\x5a'*65)
   for address,data in writes:g.remote.write(address,data)
   actual=[args[0],0x12345678,0x87654321,0xabcdef01,*args[1:]]if variadic else args
   ret,_=g.run(lookup[i][name],actual,subject=name)
   value={'return':ret,'RAM':g.remote.read(DATA,SIZE).hex(),'packet':g.remote.read(0x2292284,65).hex()};values.append(value)
   diagnostics.append({'function':name,'label':label,'guest':i,'entry':g.entry_trace[-1],'raw21':g.raw_registers[-1]})
  if values[1:]!=values[:1]*2:
   (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'values':values},indent=2));raise AssertionError((name,label))
  counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
  if len(records)%100==0:print('FORMAT',len(records),label,flush=True)
 for c in range(256):one('native_format_digit_character',[c],f'digit-byte-{c}')
 for count in [0,1,2,63,64,65,127,128,129]:
  one('native_format_emit_packet',[0x12345678,TEXT,count],f'packet-{count}',[(TEXT,bytes((i*37)&255 for i in range(129)))])
 for fmt,args in [(b'',[]),(b'plain text',[]),(b'%%',[]),(b'[%s]',[TEXT]),(b'%c%c%c',[65,0,255]),(b'%s / %s',[TEXT,TEXT+16]),(b'%d %u %x %o',[-1,0xffffffff,0x89abcdef,511]),(b'%*.*d',[12,5,-17]),(b'%*.*s',[-12,3,TEXT]),(b'%+ d',[42]),(b'%-08d',[42]),(b'%ld %hu %hx',[-123,0x8000,0xffff])]:
  one('native_runtime_sprintf',[DATA,FMT,*args],f'sprintf-basic-{fmt!r}',[(FMT,fmt+b'\0'),(TEXT,b'alpha\0'+b'\xa5'*10+b'beta\0')],True)
 integer_values=[0,1,7,8,9,10,15,16,127,255,32767,32768,65535,0x7fffffff,0x80000000,0xffffffff]
 for spec in [b'd',b'i',b'u',b'o',b'x',b'X']:
  for flags in [b'',b'+',b'#',b'0',b'-']:
   for value in integer_values:
    fmt=b'%'+flags+b'12.5'+spec
    one('native_runtime_sprintf',[DATA,FMT,value],f'integer-{fmt!r}-{value}',[(FMT,fmt+b'\0')],True)
 for fmt in [b'%05d',b'%.0d',b'%#o',b'%#08X',b'%+12.0d',b'%hd',b'%hu',b'%hx']:
  for value in [0,1,0x7fff,0x8000,0xffff,0x80000000,0xffffffff]:
   one('native_runtime_sprintf',[DATA,FMT,value],f'integer-special-{fmt!r}-{value}',[(FMT,fmt+b'\0')],True)
 for spec in [b's',b'c',b'%']:
  for flags in [b'',b'-',b'0']:
   fmt=b'%'+flags+b'25.3'+spec
   one('native_runtime_sprintf',[DATA,FMT,TEXT if spec==b's' else 65],f'text-padding-{fmt!r}',[(FMT,fmt+b'\0'),(TEXT,b'abcdef\0')],True)
 floats=[0.0,-0.0,1.0,-1.0,1.25,0.125,9.99999,99.999,0.0001,1e-12,1e15,1e20,1e100,1e-300,5e-324,float('inf'),float('-inf'),float('nan')]
 for spec in [b'f',b'e',b'E',b'g',b'G']:
  for precision in [0,1,2,6,17,21]:
   for value in floats:
    fmt=b'%#30.'+str(precision).encode()+spec
    one('native_runtime_sprintf',[DATA,FMT,*double(value)],f'float-{fmt!r}-{value}',[(FMT,fmt+b'\0')],True)
 for value in [1.0,1.25,9.99999,0.125]:
  for requested in [1,2,6,17]:
   for exponent in [-20,0,20]:
    one('native_format_decimal',[*double(value),STATE,requested,BUFFER],f'decimal-{value}-{requested}-{exponent}',[(STATE,words(exponent))])
 for base in [8,10,16]:
  for value in [0,1,15,16,0x7fffffff,0x80000000,0xffffffff]:
   state=[ARGS,ord('L'),ord('L'),ord('H'),ord('L'),ord('L'),25,-1,BUFFER,0,0,0,0,0,0,0,0]
   one('native_format_integer',[STATE,value,base,FMT],f'direct-integer-{base}-{value}',[(STATE,words(*state)),(FMT,b'X\0')])
 for fmt,arg in [(b'd',-42),(b'u',0xffffffff),(b'x',0xdeadbeef),(b's',TEXT),(b'c',65),(b'%',0)]:
  state=[ARGS,ord('L'),ord('+'),ord('H'),ord('H'),ord('L'),25,3,BUFFER,0,0,0,0,0,0,0,0]
  one('native_format_conversion',[STATE,FMT,BUFFER],f'direct-conversion-{fmt!r}',[(STATE,words(*state)),(ARGS,words(arg)),(FMT,fmt+b'\0'),(TEXT,b'abcdef\0')])
 for value in [0.,1.25,0.125,99.99,1e20,float('inf'),float('nan')]:
  for fmt in [b'e',b'f']:
   state=[ARGS,ord('L'),ord('L'),ord('H'),ord('H'),ord('L'),35,6,BUFFER,0,0,0,0,0,0,0,0]
   one('native_format_float',[STATE,*double(value),FMT],f'direct-float-{fmt!r}-{value}',[(STATE,words(*state)),(FMT,fmt+b'\0')])
 for mode in [ord('M'),ord('S')]:
  for fmt,args in [(b'literal',[]),(b'%05d|%-25s',[42,TEXT]),(b'%#30.3f',[*double(1.25)])]:
   one('native_format_core',[mode,DATA,FMT,ARGS],f'core-{mode}-{fmt!r}',[(FMT,fmt+b'\0'),(ARGS,words(*args)),(TEXT,b'alphabet\0')])
 result={'result':'PASS','case_count':len(records),'cases':records,'per_function':dict(counts),'scope':'normal valid conversion formats and bounded writable destination/format buffers; raw diagnostic registers retained, ordinary C ABI asserted'}
 with gzip.open(out/'cases.json.gz','wt')as f:json.dump(records,f)
 with gzip.open(out/'diagnostics.json.gz','wt')as f:json.dump(diagnostics,f)
 (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');return result
