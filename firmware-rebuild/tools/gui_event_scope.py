"""Leased RAM and precise modules on dedicated disposed GUI event guests."""
from contextlib import contextmanager
from pathlib import Path
import gzip,hashlib,json
from test_c_recovery import config,STACK,STOP
from test_system_c import RET
from gui_combo_edit_scope import _Guest,_Remote
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from oracle_module_ownership import _require,validate_live_module_pair
from link_c_module import validate_provider_imports
from build_system_c import validated_ROM_pointer_slots
from native_flow import Image
from gui_lifecycle_cases import HEAP,HEAP_BYTES,INPUT
DATASET=json.loads((Path(__file__).parent/'fixtures/gui-event-family.json').read_text())
FUNCTIONS=tuple(f['name']for f in DATASET['functions'])
REQUIRED_C_PROVIDERS=tuple(DATASET['required_C_providers'])
RANGES=((0,256),(0x3fc0,32),(0x2292300,32),(0x2380000,0x15978),(0x2292500,0x2000),(0x2319a00,0xd00),
 (0x231a790,20),(0x2268098,0x1e8),(0x2292284,65),(HEAP,HEAP_BYTES),(INPUT,0x3000),
 (0x3c0000,0x4b00),(STACK-4096,4608),(RET,2))
def validate(guests,lookup):
 if len(guests)!=3 or len(lookup)!=3:raise ValueError('GUI event requires three dedicated guests')
 contexts=[];spec=None
 for i,g in enumerate(guests):
  c=getattr(g,'gui_event_inputs',None)
  if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise caller GUI event inputs required')
  if c['fresh_hardware_family']!='GUI_event28' or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated GUI event/STOP contract differs')
  if spec is None:spec=c['profile']
  elif spec!=c['profile']:raise ValueError('guest profiles differ')
  functions={f['name']:f for f in spec['functions']}
  for row in DATASET['functions']:
   f=functions.get(row['name'])
   if f is None or any(f[k]!=row[k]for k in ('start','end','return'))or Path(f['source']).name!=row['source']:raise ValueError('GUI event complete original ABI/range differs: '+row['name'])
  if not set(REQUIRED_C_PROVIDERS)<=functions.keys():raise ValueError('partial actual GUI event dependency closure')
  validate_provider_imports(spec)
  module=c['module'];table=original_provider_symbols(spec)if module is None else selected_C_provider_symbols(spec,{**module['symbols'],**module.get('CPU_labels',{}),**module.get('C_support',{})})
  if lookup[i]!=expand_provider_aliases(spec,table):raise ValueError('polluted or foreign GUI event provider namespace')
  owner=_require(g,module,lookup[i])
  if owner.index!=i:raise ValueError('actual owned guest implementation order differs')
  if i:
   base=int(module['address'],0);end=base+module['bytes']
   if any(base<a+n and a<end for a,n in RANGES):raise ValueError('GUI fixture overlaps actual C module')
   if hashlib.sha256(g.remote.read(base,module['bytes'])).hexdigest()!=module['sha256']:raise ValueError('actual GUI module bytes differ')
  elif module is not None:raise ValueError('factory module must be absent')
  if g.remote.read(0x40285,1)!=b'\0':raise ValueError('fresh GUI event requires quiescent pending factors')
  contexts.append(c)
 validate_live_module_pair(guests[1:], [c['module']for c in contexts[1:]],lookup[1:])
 with gzip.open(Path(contexts[1]['kernel']).parent/'native/opcode-map.json.gz','rt')as stream:ops=json.load(stream)['entries']
 raw=config.SOURCE.read_bytes();body=raw[64:]
 if hashlib.sha256(raw).hexdigest()!=DATASET['source_sha256']:raise ValueError('factory source differs')
 image=Image(body,0x2000000,0x2000e54,0x2099016,ops)
 api=json.loads((Path(__file__).resolve().parents[1]/'profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
 slots=validated_ROM_pointer_slots(body,0x2000000,spec,api,image)
 if len([row for row in slots.values()if row.get('table_kind')in ('VBF_operation_initialization','IAL_operation_initialization')])!=12:raise ValueError('complete exact GUI12 callback selectors required')
 if len([row for row in slots.values()if row.get('table_kind')=='IAL_event_operation_initialization'])!=13:raise ValueError('complete exact event IAL13 selectors required')
 return spec,contexts,ops
@contextmanager
def owned_scope(guests,lookup,out):
 spec,contexts,ops=validate(guests,lookup);saved=[];adapters=[];errors=[];primary=None
 try:
  for i,g in enumerate(guests):
   namespace=dict(vars(g));regs=list(g.remote.regs());memory=[(at,g.remote.read(at,n))for at,n in RANGES]
   r=_Remote(g.remote,contexts[i]['breakpoints']);a=_Guest(g,r);a.implementation=i;a.lifecycle_opcodes=ops;a.initialized_data_module=contexts[i]['module']
   a.void_entries.update(lookup[i][f['name']]for f in spec['functions']if f['return']=='void')
   saved.append((g,r,namespace,regs,memory));adapters.append(a)
   if i:
    for name in set(FUNCTIONS)|set(REQUIRED_C_PROVIDERS):assert r.command(f'Z0,{lookup[0][name]:x},2')=='OK'
  yield adapters,spec,contexts
 except BaseException as e:primary=repr(e);raise
 finally:
  for g,r,namespace,regs,memory in reversed(saved):
   try:r.cleanup()
   except BaseException as e:errors.append({'operation':'owned breakpoint cleanup','error':repr(e)})
   try:
    for at,data in reversed(memory):g.remote.write(at,data)
    g.remote.setregs(regs);assert list(g.remote.regs())==regs
    for at,data in memory:assert g.remote.read(at,len(data))==data
    assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
   except BaseException as e:errors.append({'operation':'caller RAM/register/namespace restore','error':repr(e)})
  p=Path(out);p.mkdir(parents=True,exist_ok=True);(p/'caller-lease.json').write_text(json.dumps({'result':'PASS_RESTORED'if not errors else'RESTORATION_FAILURE','primary_error':primary,'errors':errors,'caller_RAM_and_all21_registers_restored':not errors,'caller_namespace_void_set_and_remote_identities_preserved':not errors,'hardware_snapshot_reversible_claimed':False,'dedicated_hardware_guests_must_be_disposed_after_family':True},indent=2)+'\n')
  if errors and primary is None:raise RuntimeError(errors)
