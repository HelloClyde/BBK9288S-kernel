"""Caller-owned frame oracle: actual module proof and precise RAM/BP leases."""
from pathlib import Path
from contextlib import contextmanager
import json
from test_c_recovery import STOP,STACK
from test_system_c import RET
from test_gui_fillbox import frame_contracts
from gui_fillbox_trace import CopyGuest
from gui_frames_cases import NEW_FRAME_FUNCTIONS
RANGES=((0x4029a,1),(0,256),(0x48230,16),(0x2268098,164),(0x226814c,4),(0x2268278,4),(0x2292500,0x2000),(0x2319e00,0x9b0),(0x2380000,0x15978),(0x2700000,0x7000),(0x2710000,9664),(0x2714000,9664),(STACK-0x1000,0x2000),(RET,2))
REQUIRED_C_PROVIDERS=NEW_FRAME_FUNCTIONS+('native_gui_FillBox','native_gui_GetGDCapability','native_gui_GetWindowElementColor','native_gui_SetPenColor','native_gui_SetBrushColor','native_gui_gal_SetClipping','native_gui_gal_GetFgColor','native_gui_gal_SetFgColor','native_gui_gal_FillRect','native_gui_gal_DrawHLine','native_gui_gal_DrawVLine','native_gui_gal_DrawLine','native_gui_gal_DrawRect','native_gui_gc_FillRect','native_gui_gc_DrawHSpan','native_gui_gc_DrawVSpan','native_gui_gc_DrawLine','native_gui_gc_DrawRect','native_gui_fb2_DrawPixel','native_gui_fb2_DrawHLine','native_gui_fb2_DrawVLine','native_gui_hw_CopyBytes','native_gui_internal_RefreshDCClip','native_gui_button_DrawFrame','native_gui_button_DrawCheck','native_gui_button_DrawPressed','native_gui_static_proc')
def validate_metadata(guests,lookup):
    """Offline field/provider admission; does not authorize a live VM."""
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('frames require original/main/moved guests')
    intervals=[]
    for i,g in enumerate(guests):
        context=getattr(g,'frames_inputs',None)
        legacy_keys={'profile','module','breakpoints'}
        dedicated_keys=legacy_keys|{'kernel','fresh_hardware_family'}
        if not isinstance(context,dict)or set(context)not in(legacy_keys,dedicated_keys):raise ValueError('caller must supply exact frames_inputs')
        if set(context)==dedicated_keys and(context['fresh_hardware_family']!='GUI_frames'or set(context['breakpoints'])!={STOP}):raise ValueError('dedicated frames family/STOP contract differs')
        profile=context['profile'];functions={f['name']:f for f in profile['functions']}
        if not set(REQUIRED_C_PROVIDERS)<=functions.keys():raise ValueError('incomplete actual frame dependency closure')
        if STOP not in context['breakpoints']:raise ValueError('caller STOP ownership missing')
        from typed_rom_callbacks import catalog
        allowed=catalog()['slots']
        if len(profile['ROM_provider_slots'])!=len(allowed)or {r['address']for r in profile['ROM_provider_slots']}!={r['address']for r in allowed}:raise ValueError('actual complete ordinary typed selection differs')
        for name in REQUIRED_C_PROVIDERS:
            if i==0:
                if context['module']is not None or lookup[i][name]!=int(functions[name]['start'],16):raise ValueError('original frame namespace differs')
            else:
                m=context['module'];base=int(m['address'],16);end=base+m['bytes']
                if not(0x2396000<=base<end<0x2400000)or lookup[i][name]!=int(m['symbols'][name],16)or not base<=lookup[i][name]<end or lookup[i][name]==lookup[0][name]:raise ValueError('frame C provider is old or differs from actual module')
        if i:
            if any(base<a+n and a<end for a,n in RANGES):raise ValueError('frame fixture overlaps code')
            intervals.append((base,end))
    from oracle_module_ownership import static_plan
    static_plan(guests[1].frames_inputs['module'],guests[2].frames_inputs['module'])
    return True
def validate(guests,lookup):
    validate_metadata(guests,lookup)
    from oracle_module_ownership import validate_live_module_pair
    validate_live_module_pair(guests[1:],[g.frames_inputs['module']for g in guests[1:]],lookup[1:])
    from oracle_module_ownership import _require
    for i,g in enumerate(guests):
        if 'fresh_hardware_family'in g.frames_inputs:
            owner=_require(g,g.frames_inputs['module'],lookup[i])
            if owner.index!=i:raise ValueError('actual owned frame guest implementation order differs')
    return True

@contextmanager
def owned_scope(guests,lookup,out):
    # The frame oracle also exercises the existing FillBox component. Shared
    # callers already supply its metadata; dedicated DMA guests need the same
    # precise read-only alias, leased without changing the caller namespace.
    validate(guests,lookup);aliases=[];primary=None
    try:
        for g in guests:
            if not hasattr(g,'fillbox_inputs'):
                if g.frames_inputs.get('fresh_hardware_family')!='GUI_frames':raise ValueError('missing caller FillBox component metadata')
                aliases.append((g,dict(vars(g))))
                g.fillbox_inputs={'profile':g.frames_inputs['profile'],'module':g.frames_inputs['module']}
        with _owned_scope(guests,lookup,out)as value:yield value
    except BaseException as error:primary=error;raise
    finally:
        errors=[]
        for g,namespace in reversed(aliases):
            try:
                del g.fillbox_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items()),'Frame component metadata lease was not restored'
            except BaseException as error:errors.append({'kind':'frame-component-input-lease','index':None,'error':repr(error)})
        from guest_cleanup import finish_cleanup
        finish_cleanup(errors,primary)

@contextmanager
def _owned_scope(guests,lookup,out):
    validate(guests,lookup);frames=frame_contracts(guests,lookup);saved=[];adapters=[];primary=None;slotproof=[]
    try:
        for i,g in enumerate(guests):
            if int.from_bytes(g.remote.read(0x4823c,4),'little')&1:raise ValueError('DMA must be idle before frame scope')
            saved.append((g,dict(vars(g)),g.remote.regs(),[(a,g.remote.read(a,n))for a,n in RANGES]))
            adapter=CopyGuest(g,lookup[i],frames[i]);adapters.append(adapter);profile=g.frames_inputs['profile'];adapter.void_entries.update(lookup[i][f['name']]for f in profile['functions']if f['return']=='void')
            # Execute each VM's actual data producer before provider guards.
            # Alternate typed identities enter through its ROM source, never
            # by replacing the producer's RAM output after execution.
            from initialized_data_state import run_initialized_data
            data_producer=run_initialized_data(adapter,lookup[i],profile,g.frames_inputs['module'],i)
            for row in profile['ROM_provider_slots']:
                if 'initialized_RAM_address'not in row:continue
                at=int(row['initialized_RAM_address'],16);expected=lookup[i][row['provider']]
                if adapter.remote.read(at,4)!=expected.to_bytes(4,'little'):raise ValueError('frame initialized callback target differs')
            # Profile selectors keep only their selection keys; independently
            # validated catalog supplies the fixed production initializer RAM.
            from typed_rom_callbacks import catalog
            selected={r['address']:r for r in profile['ROM_provider_slots']}
            checked=0
            for row in catalog()['slots']:
                if row['address']not in selected or row['kind']!='GAL_GC_framebuffer_initialization':continue
                at=int(row['initialized_RAM_address'],16);expected=lookup[i][row['provider']]
                if adapter.remote.read(at,4)!=expected.to_bytes(4,'little'):raise ValueError('natural GAL callback initialization differs')
                checked+=1
            slotproof.append({'implementation':i,'production_GAL_initializer_fields_verified':checked,'primary_natural_ROM_copy':i==1,'moved_exact_typed_source_initializers':i==2,'data_producer':data_producer,'output_RAM_patched':False})
            if i:adapter.remote.guards({lookup[0][f['name']]for f in profile['functions']})
            for name in NEW_FRAME_FUNCTIONS:
                at=lookup[i][name];adapter.remote.positive[at]=name;adapter.remote.add(at)
        yield adapters,guests[0].frames_inputs['profile']
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for a in reversed(adapters):
            try:
                for at in tuple(a.remote.owned):a.remote.unown(at)
                for at in tuple(a.remote.external-{STOP}):a.remote.remote.command(f'z0,{at:x},2')
            except BaseException as error:errors.append(repr(error))
        for g,namespace,registers,ranges in reversed(saved):
            try:
                for at,data in reversed(ranges):g.remote.write(at,data)
                g.remote.setregs(registers)
                assert g.remote.regs()==registers
                for at,data in ranges:assert g.remote.read(at,len(data))==data
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as error:errors.append(repr(error))
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'frame-caller-restoration.json').write_text(json.dumps({'result':'PASS_RESTORED'if not errors and primary is None else'BODY_FAILED_CALLER_RESTORED'if not errors else'RESTORATION_FAILED','primary':primary,'errors':errors,'actual_production_initializer':slotproof,'caller21regs_RAM_namespace_identity_restored':not errors,'NAND_opened':False,'physical_device':False},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
