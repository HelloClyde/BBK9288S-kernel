"""RAM/breakpoint lease for the normal text oracle; no hardware state touched."""
from contextlib import contextmanager
import json
from pathlib import Path
from test_c_recovery import STACK,STOP
from test_system_c import RET
from gui_combo_edit_scope import _Remote,_Guest
from text_rendering_cases import NEW_FONT_FUNCTIONS
from draw_text_cases import NEW_DRAW_FUNCTIONS,STATIC_REAL_C,STATIC_OUTER
from text_cache_dc_cases import CACHE_CLOSURE

FIXED_RANGES=((0x2380000,0x15978),(0x2268098,164),(0x22925bc,4),(0x22932ec,4),(0x2306ffc,36),(0x2292590,12),(0x2292a08,212),
    (0x2700000,0x7000),(0x2710000,9664),(0x2714000,9664),(STACK-4096,4608),(RET,2))
REQUIRED_C_PROVIDERS=STATIC_REAL_C+STATIC_OUTER+CACHE_CLOSURE+NEW_DRAW_FUNCTIONS+NEW_FONT_FUNCTIONS+('native_gui_button_CalcTextRect',
    'native_gui_gal_SetClipping','native_gui_gal_GetFgColor','native_gui_gal_SetFgColor',
    'native_gui_gal_GetPixel','native_gui_gal_DrawPixel','native_gui_fb2_DrawPixel','native_gui_fb2_ReadPixel',
    'native_gui_NormalizeRect','native_gui_IntersectRect','native_gui_DoesIntersect','native_gui_GetBoundRect',
    'native_runtime_strlen','native_runtime_memcpy','native_runtime_memset')

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('DrawTextEx requires original/linked/moved caller guests')
    all_inputs=[]
    for i,g in enumerate(guests):
        inputs=getattr(g,'draw_text_inputs',None)
        if not isinstance(inputs,dict)or set(inputs)!={'profile','module','breakpoints'}:raise ValueError('caller must supply draw_text_inputs profile/module/breakpoints')
        spec=inputs['profile'];functions={f['name']:f for f in spec['functions']}
        if not set(REQUIRED_C_PROVIDERS)<=functions.keys():raise ValueError('partial actual text C provider closure')
        if STOP not in inputs['breakpoints']:raise ValueError('caller must own STOP breakpoint')
        for name in REQUIRED_C_PROVIDERS:
            if name not in lookup[i]or not isinstance(lookup[i][name],int):raise ValueError('missing actual provider '+name)
            if i==0:
                if inputs['module']is not None or lookup[i][name]!=int(functions[name]['start'],16):raise ValueError('factory provider namespace differs')
            else:
                module=inputs['module'];base=int(module['address'],16);end=base+module['bytes']
                if lookup[i][name]!=int(module['symbols'][name],16)or not base<=lookup[i][name]<end:raise ValueError('C provider does not match actual module '+name)
                if lookup[i][name]==lookup[0][name]:raise ValueError('old body retained in C namespace '+name)
        palette=int(spec['fixed_RAM_objects']['native_gui_system_pixels']['address'],16);ranges=FIXED_RANGES+((palette,68),)
        if i and any(base<at+size and at<end for at,size in ranges):raise ValueError('text fixture overlaps the actual module')
        if len(spec.get('ROM_font_operation_slots',[]))!=29:raise ValueError('DrawTextEx requires exact29 typed font fields')
        all_inputs.append((inputs,ranges))
    return all_inputs

@contextmanager
def owned_scope(guests,lookup,out):
    inputs=validate(guests,lookup);saved=[];adapters=[];primary=None;slotproof=[]
    try:
        for i,(g,(context,ranges))in enumerate(zip(guests,inputs)):
            namespace=dict(vars(g));registers=list(g.remote.regs());memory=[(at,g.remote.read(at,size))for at,size in ranges]
            remote=_Remote(g.remote,frozenset(context['breakpoints']));adapter=_Guest(g,remote)
            saved.append((g,adapter,remote,namespace,registers,memory));adapters.append(adapter)
            spec=context['profile'];adapter.void_entries.update(lookup[i][f['name']]for f in spec['functions']if f['return']=='void')
            from initialized_data_state import run_initialized_data
            producer_proof=run_initialized_data(adapter,lookup[i],spec,context['module'],i)
            for row in spec['ROM_font_operation_slots']:
                at=int(row['initialized_RAM_address'],16);expected=lookup[i][row['provider']]
                if remote.read(at,4)!=expected.to_bytes(4,'little'):raise ValueError('actual initialized font field target differs')
            slotproof.append({'implementation':i,'fields_verified':29,'linked_natural_ROM_copy':i==1,'moved_exact_typed_initialization':i==2,'actual_C_data_producer':producer_proof})
            if i:
                functions={f['name']:f for f in spec['functions']}
                for name in (*NEW_FONT_FUNCTIONS,*NEW_DRAW_FUNCTIONS,*CACHE_CLOSURE,*STATIC_REAL_C,*STATIC_OUTER):
                    assert remote.command(f'Z0,{int(functions[name]["start"],16):x},2')=='OK'
        yield adapters,inputs[0][0]['profile']
    except BaseException as error:
        primary=repr(error);raise
    finally:
        errors=[]
        for g,adapter,remote,namespace,registers,memory in reversed(saved):
            try:remote.cleanup()
            except BaseException as error:errors.append({'operation':'breakpoint cleanup','error':repr(error)})
            try:
                for at,data in reversed(memory):g.remote.write(at,data)
                g.remote.setregs(registers)
                assert list(g.remote.regs())==registers
                for at,data in memory:assert g.remote.read(at,len(data))==data
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as error:errors.append({'operation':'caller restoration','error':repr(error)})
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'draw-text-caller-lifecycle.json').write_text(json.dumps({'result':'PASS_RESTORED'if not errors and primary is None else'FAILED_BODY_CALLER_RESTORED'if not errors else'RESTORATION_FAILURE',
          'primary_error':primary,'cleanup_errors':errors,'caller_guests_retained':True,'caller_namespace_and_object_identities_verified':not errors,
          'caller_RAM_and21_registers_restored_at_stopped_scope_boundary':not errors,'font_field_initialization':slotproof,
          'hardware_snapshot_or_restoration_claimed':False,'NAND_opened':False},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError('text scope cleanup failed '+repr(errors))
