from launcher_flow_oracle_common import *

def exercise(gs,lookup,out):
 rng=random.Random(0x4367e);records=[];counts=collections.Counter()
 def one(name,args,label):
  results=[]
  for i,g in enumerate(gs):
   zero_inputs(g);ret,ev=g.run(lookup[i][name],[x&0xffffffff for x in args]);results.append({'return':ret,'events':ev,'point':g.remote.read(OUT,4).hex()})
  records.append({'function':name,'label':label,'digest':same(results,out,label,{'args':args})});counts[name]+=1
 for x in [-1,0,15,16,17,53,54,55,56,57,93,94,95,96,97,131,132,133,134,159,160]:
  for y in [0,71,72,73,89,90,91,107,108,109]:one('native_launcher_spaced_grid_hit',[x,y,16,72,54,90,56,90,3,1,2],f'defined-{x}-{y}')
 for i in range(600):
  a=[rng.getrandbits(32)for _ in range(11)];a[8]=rng.choice([0,1,2,3,0xffffffff]);a[9]=rng.choice([0,1,2,0xffffffff]);a[10]=rng.getrandbits(32)
  one('native_launcher_spaced_grid_hit',a,f'raw-{i}')
 for index in [0,1,2,3,255,256,257,0xffffffff]:
  for cols in [0,1,2,3,255,0xffffffff,0x80000000]:one('native_launcher_cell_origin',[OUT,index,16,72,54,90,56,90,cols],f'origin-{index}-{cols}')
 for i in range(250):one('native_launcher_cell_origin',[OUT,*[rng.getrandbits(32)for _ in range(8)]],f'origin-raw-{i}')
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts)}
