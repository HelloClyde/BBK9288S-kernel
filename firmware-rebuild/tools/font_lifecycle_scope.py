"""Owned RAM and stopped guest lease for the ordinary font lifecycle oracle."""
from contextlib import contextmanager
from pathlib import Path
import json
from test_c_recovery import STACK,STOP
from test_system_c import RET
from gui_combo_edit_scope import _Remote,_Guest
from font_lifecycle_cases import FONT_FUNCTIONS
from text_rendering_cases import NEW_FONT_FUNCTIONS
from oracle_provider_aliases import expand_provider_aliases
from typed_api_adapters import ordinary_C_support
from typed_font_lifecycle_callbacks import catalog
from typed_font_callbacks import catalog as font_operation_catalog
from oracle_module_ownership import validate_live_module_pair
from console_state import CONSOLE_RANGES,require_console

FIXED_RANGES=((0x2380000,0x15978),(0x2268098,164),(0x22925bc,4),(0x22932ec,4),(0x22930a0,76),
 (0x2319a00,0xd00),(0x231a790,20),(0x2268278,4),(0x2700000,0x7000),(0x2708000,0x2000),
 (0x2710000,9664),(0x2714000,9664),(0x2720000,0x10000),(STACK-4096,4608),(RET,2))+CONSOLE_RANGES
REQUIRED_C_PROVIDERS=FONT_FUNCTIONS+NEW_FONT_FUNCTIONS+('native_gui_font_GB2312Matches','native_heap_init','native_runtime_malloc','native_runtime_free',
 'native_runtime_memset','native_runtime_memcpy','native_runtime_strlen','native_runtime_strcpy','native_runtime_strncpy',
 'native_runtime_strcmp','native_runtime_strchr','native_runtime_strstr','native_runtime_toupper','native_runtime_isalpha',
 'native_format_digit_character','native_runtime_signed_divide','native_runtime_unsigned_remainder','native_ros_twai_sem',
 'native_ros_sig_sem','native_fs_fopen','native_gui_SelectFont','native_gui_GetSystemFont','native_gui_NormalizeRect',
 'native_gui_IntersectRect','native_gui_DoesIntersect','native_gui_gal_SetClipping','native_gui_gal_GetFgColor',
 'native_gui_gal_SetFgColor','native_gui_gal_DrawPixel','native_gui_fb2_DrawPixel','native_gui_fb2_ReadPixel',
 'native_runtime_printf','native_runtime_fprintf','native_format_core','native_format_emit_packet')

def validate_metadata(guests,lookup):
    """Offline shape/provider checks only; never permits guest execution."""
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('font lifecycle requires original/linked/moved caller guests')
    expected_rows=catalog()['slots'];inputs=[]
    for i,g in enumerate(guests):
        context=getattr(g,'font_lifecycle_inputs',None)
        if not isinstance(context,dict)or set(context)!={'profile','module','breakpoints'}:raise ValueError('caller must supply font_lifecycle_inputs profile/module/breakpoints')
        spec=context['profile'];functions={f['name']:f for f in spec['functions']}
        if not set(REQUIRED_C_PROVIDERS)<=functions.keys():raise ValueError('partial actual font lifecycle C provider closure')
        if STOP not in context['breakpoints']:raise ValueError('caller must own STOP breakpoint')
        names=set(functions)|set(ordinary_C_support(spec))|{row['name']for row in spec.get('cpu_support',[])}
        names.update(n for f in spec['functions']for n in f.get('cpu_boundary',{}).get('labels',[]))
        allowed=expand_provider_aliases(spec,{name:1 for name in names})
        if set(lookup[i])-allowed.keys():raise ValueError('polluted C provider namespace includes nonproviders')
        require_console(spec,lookup[i],context['module'])
        rows=spec.get('ROM_font_lifecycle_slots',[])
        if len(rows)!=3 or len({r['address']for r in rows})!=3:raise ValueError('exact three typed matcher fields required')
        for row in rows:
            expected=next((r for r in expected_rows if r['address']==row['address']),None)
            if expected is None or any(row.get(k)!=expected[k]for k in ('original_target','provider','kind','initialized_RAM_address')):raise ValueError('typed matcher field differs')
        font_rows=spec.get('ROM_font_operation_slots',[]);expected_font=font_operation_catalog()['slots']
        if len(font_rows)!=29 or len(expected_font)!=29:raise ValueError('combined Draw13+Font25 exact29 fields required')
        if len({row['address']for row in font_rows})!=29:raise ValueError('duplicate font operation field')
        expected_font={row['address']:row for row in expected_font}
        for row in font_rows:
            expected=expected_font.get(row['address'])
            if expected is None or any(row.get(k)!=expected[k]for k in ('original_target','provider','kind','initialized_RAM_address')):raise ValueError('actual combined font operation identity differs')
        if i==2:
            from oracle_module_ownership import static_plan
            static_plan(guests[1].font_lifecycle_inputs['module'],context['module'])
        for name in REQUIRED_C_PROVIDERS:
            if name not in lookup[i]or not isinstance(lookup[i][name],int):raise ValueError('missing actual provider '+name)
            if i==0:
                if context['module']is not None or lookup[i][name]!=int(functions[name]['start'],16):raise ValueError('factory provider namespace differs')
            else:
                module=context['module'];base=int(module['address'],16);end=base+module['bytes']
                if lookup[i][name]!=int(module['symbols'][name],16)or not base<=lookup[i][name]<end:raise ValueError('C provider does not match actual module '+name)
                if lookup[i][name]==lookup[0][name]:raise ValueError('old body in C provider namespace')
        ranges=FIXED_RANGES+tuple((int(spec['fixed_RAM_objects'][n]['address'],16),s)for n,s in [('native_gui_system_pixels',68),('native_fs_fat_errno',4)])
        if i and any(base<at+size and at<end for at,size in ranges):raise ValueError('fixture overlaps actual module')
        inputs.append((context,ranges))
    return inputs

def validate(guests,lookup):
    inputs=validate_metadata(guests,lookup)
    validate_live_module_pair(guests[1:],[inputs[1][0]['module'],inputs[2][0]['module']],lookup[1:])
    return inputs

@contextmanager
def owned_scope(guests,lookup,out):
    inputs=validate(guests,lookup);saved=[];adapters=[];primary=None
    try:
        for i,(g,(context,ranges))in enumerate(zip(guests,inputs)):
            namespace=dict(vars(g));registers=list(g.remote.regs());memory=[(at,g.remote.read(at,size))for at,size in ranges]
            remote=_Remote(g.remote,frozenset(context['breakpoints']));adapter=_Guest(g,remote);adapter.implementation=i;adapter.initialized_data_module=context['module']
            saved.append((g,adapter,remote,namespace,registers,memory));adapters.append(adapter)
            spec=context['profile'];adapter.void_entries.update(lookup[i][f['name']]for f in spec['functions']if f['return']=='void')
            if i:
                functions={f['name']:f for f in spec['functions']}
                for name in set(REQUIRED_C_PROVIDERS):assert remote.command(f'Z0,{int(functions[name]["start"],16):x},2')=='OK'
        yield adapters,inputs[0][0]['profile']
    except BaseException as error:primary=repr(error);raise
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
        (out/'font-lifecycle-caller.json').write_text(json.dumps({'result':'PASS_RESTORED'if not errors and primary is None else'FAILED_BODY_CALLER_RESTORED'if not errors else'RESTORATION_FAILURE','primary_error':primary,'cleanup_errors':errors,'caller_namespace_and_object_identities_verified':not errors,'caller_RAM_and_21_registers_restored_at_stopped_scope_boundary':not errors,'caller_guests_retained':True,'hardware_snapshot_or_restoration_claimed':False,'NAND_opened':False},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError('font lifecycle cleanup failed '+repr(errors))
