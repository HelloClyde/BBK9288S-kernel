"""Original expanded bitmap drawing family; caller owns images/guests/transport.

Reserve2740000..2760000,2292500..2294500,2319E00..231A7B0,
2380500..2380900,226809C/226814C/2268278,4029A,48230/16,
caller oracle STACK and RET/STOP. All bytes and21 registers are restored.
Only verified62/72-byte frame identities are compared by role; all pixels,
source/guard bytes, bitmap/window records and heap state remain strict.
"""
from pathlib import Path
from types import SimpleNamespace
import json,collections
from test_c_recovery import STOP,STACK
from test_system_c import RET
from test_gui_fillbox import frame_contracts
from gui_bitmap_trace import BitmapGuest,NEW
import gui_bitmap_scale_oracle as scale
import gui_bitmap_pixels_oracle as pixels
FAMILY_FUNCTIONS=NEW
VOID_CONTRACTS=('native_gui_FillBoxWithBitmap','native_gui_fb2_PutBox','native_gui_fb2_PutBoxMask')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
SOURCE_GROUP=('gui_bitmap_fill.c','gui_bitmap_gal.c')
EXTRA_EXERCISES=('exercise_pixels',)
EXPECTED_COUNTS={'exercise':{'cases':1015,'function_calls':1015,'input_domain_observations':0},'exercise_pixels':{'cases':298,'function_calls':298,'input_domain_observations':0}}
NATIVE=((0x201d4dc,0x201d790,'void'),(0x2018ffa,0x201900a,'int'),(0x2019742,0x2019878,'int'),(0x201991c,0x2019a56,'int'),(0x2019a56,0x2019a74,'int'),(0x201b2cc,0x201b662,'int'),(0x20074ea,0x200753a,'void'),(0x200755a,0x200765c,'void'))
RANGES=((0x2740000,0x20000),(0x2292500,0x2000),(0x2319e00,0x9b0),(0x2380500,0x400),(0x226809c,4),(0x226814c,4),(0x2268278,4),(0x4029a,1),(0x48230,16),(STACK-0x1000,0x2000),(RET,2),(STOP,2))

def actual_frames(guests,lookup):
 proxies=[]
 for g in guests:
  inputs=getattr(g,'bitmap_inputs',None)
  assert isinstance(inputs,dict)and {'profile','module'}<=inputs.keys(),'caller actual bitmap profile/module inputs required'
  spec=inputs['profile'];functions={f['name']:f for f in spec['functions']}
  for name,(first,last,returns)in zip(FAMILY_FUNCTIONS,NATIVE):
   f=functions[name];assert(int(f['start'],0),int(f['end'],0),f['return'])==(first,last,returns),'bitmap native entry/range/type differs'
  proxies.append(SimpleNamespace(remote=g.remote,fillbox_inputs={k:inputs[k]for k in ['profile','module']},**({'process':g.process}if hasattr(g,'process')else{})))
 return frame_contracts(proxies,lookup)

def _run(guests,lookup,out,component):
 assert len(guests)==len(lookup)==3
 out=Path(out);out.mkdir(parents=True,exist_ok=True);frames=actual_frames(guests,lookup);saved=[];adapters=[]
 try:
  for i,g in enumerate(guests):
   assert int.from_bytes(g.remote.read(0x4823c,4),'little')&1==0,'caller DMA must be inactive'
   saved.append((g,g.remote.regs(),[(at,g.remote.read(at,size))for at,size in RANGES]))
   a=BitmapGuest(g,lookup[i],frames[i],g.bitmap_inputs.get('existing_breakpoints',frozenset({STOP})))
   a.void_entries.update(lookup[i][f['name']]for f in g.bitmap_inputs['profile']['functions']if f['return']=='void');adapters.append(a)
   if i:a.remote.guards({lookup[0][n]for n in (*FAMILY_FUNCTIONS,'native_gui_hw_CopyBytes')})
  result=(scale if component=='scale'else pixels).exercise(adapters,lookup,out)
  contract=EXPECTED_COUNTS['exercise'if component=='scale'else'exercise_pixels']
  assert len(result['cases'])==contract['cases']and sum(result['per_function'].values())==contract['function_calls']
  result.update(case_count=len(result['cases']),function_calls=sum(result['per_function'].values()),input_domain_corrections=[],input_domain_observation_count=0)
  (out/'actual-provider-entries.json').write_text(json.dumps([a.remote.real_entries for a in adapters]))
  (out/'actual-frame-DMA-lifetime.json').write_text(json.dumps([{'frame':frames[i],'retired':a.remote.retired,'DMA':a.remote.dmas,'identities':a.remote.raw_normalizations}for i,a in enumerate(adapters)]))
  result['actual_provider_entry_counts']=[dict(collections.Counter(r['function']for r in a.remote.real_entries))for a in adapters]
  result['scope']='Expanded Bitmap28, physical2bpp pixels0..3, keyFFFFFFFF means opaque. Pure C nearest scaling separately validates1/2/3/4-byte RAM pixel layouts on small positive dimensions. Real row/heap/color/HW providers execute; pointer identity only after actual automatic-owner/DMA completion proof. No compressed-asset decoder, other physical driver, silicon arbitration or full-system completion claim.'
  return result
 finally:
  for a in adapters:
   for at in tuple(a.remote.owned):a.remote.unown(at)
   for at in tuple(a.remote.external-{STOP}):a.remote.remote.command(f'z0,{at:x},2')
  for g,v,regions in reversed(saved):
   for at,data in regions:g.remote.write(at,data)
   g.remote.setregs(v);assert g.remote.regs()==v,'caller registers not restored'
   for at,data in regions:assert g.remote.read(at,len(data))==data,('caller RAM/MMIO not restored',hex(at))

def exercise(guests,lookup,out):return _run(guests,lookup,out,'scale')
def exercise_pixels(guests,lookup,out):return _run(guests,lookup,out,'pixels')
