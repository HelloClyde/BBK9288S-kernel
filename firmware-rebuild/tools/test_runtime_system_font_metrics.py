"""Actual initialized font records and system metrics, no font result handlers."""
from pathlib import Path
import collections,gzip,hashlib,json,struct
from font_lifecycle_scope import owned_scope,REQUIRED_C_PROVIDERS
from font_lifecycle_cases import initialize,HEAP,HEAP_SIZE
FAMILY_FUNCTIONS=('native_gui_GetSysCharWidth','native_gui_GetSysCharHeight')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':30,'function_calls':30}}
def exercise(guests,lookup,out):
 records=[];counts=collections.Counter();out=Path(out);out.mkdir(parents=True,exist_ok=True)
 with owned_scope(guests,lookup,out)as(adapters,spec):
  font_records=[]
  for i,g in enumerate(adapters):
   initialize(g,lookup[i],spec)
   base=struct.unpack('<I',g.remote.read(int(spec['fixed_RAM_objects']['native_gui_font_dev_records']['address'],16),4))[0]
   assert base and len(g.remote.read(base,15*108))==15*108;font_records.append(base)
   if i:
    for name in FAMILY_FUNCTIONS:assert g.remote.command(f'Z0,{lookup[0][name]:x},2')=='OK'
  try:
   for index in range(15):
    for name in FAMILY_FUNCTIONS:
     results=[]
     for i,g in enumerate(adapters):
      r=g.remote;r.write(int(spec['fixed_RAM_objects']['native_gui_font_system_logfont']['address'],16)+64,struct.pack('<I',font_records[i]+108*index))
      before=r.read(HEAP,HEAP_SIZE)+r.read(0x22930a0,76)+r.read(0x2268278,4)
      value,events=g.run(lookup[i][name],[]);assert not events
      assert before==r.read(HEAP,HEAP_SIZE)+r.read(0x22930a0,76)+r.read(0x2268278,4),'metrics changed font/heap/errno'
      results.append(value)
     assert results[1:]==[results[0],results[0]],(index,name,results)
     records.append({'function':name,'label':'actual-devfont-'+str(index),'actual_results':results,'digest':hashlib.sha256(repr(results).encode()).hexdigest()});counts[name]+=1
  finally:
   for i,g in enumerate(adapters):
    if i:
     for name in FAMILY_FUNCTIONS:assert g.remote.command(f'z0,{lookup[0][name]:x},2')=='OK'
 return {'result':'PASS','cases':records,'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'intentional_differences':[],
         'actual_15_devfonts':True,'font_results_or_return_values_mocked':False,'NAND_opened':False,'physical_device':False}
