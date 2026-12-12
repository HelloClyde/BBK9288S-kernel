"""The historical20 Time formatter cases own format/Time, with explicit outer UI receivers."""
from pathlib import Path
import json
from format_provider_scope import actual_format_contract
DATA=json.loads((Path(__file__).parent/'fixtures/runtime-format-family.json').read_text())
PROTECTED=tuple(n for n,_ in DATA['functions']+DATA['Time_functions'])+('native_format_sprintf_words',)
GUI_OBSERVERS=('native_gui_ReleaseDC','native_gui_PostQuitMessage')
# Exact existing make_handlers receiver PCs plus its historical MoveWindow
# override. These are fixture interfaces, never byte-scanned pointer guesses.
OUTER_UI=frozenset((0x200cf54,0x20209c8,0x2020bd0,0x201d4dc,0x202608a,
 0x202773a,0x2027574,0x2022c3c,0x2022e50,0x2038a9c,0x2038d22,0x2038996,
 0x201d29a,0x2007124,0x202d254,0x2037284,0x209716e,0x202fdec,0x2032ecc,
 0x20330b6,0x20330d2,0x208ae00,0x20092ca,0x2026f1a,0x201dae4,0x2026f8a,
 0x20265bc,0x202660a,0x2039ed6,0x202a60a,0x2038ff0,0x2030f4e))
def owned_namespace(guest,full):
    context=guest.raw.text_rendering_inputs;spec=context['profile'];module=context['module'];functions={f['name']:f for f in spec['functions']}
    actual_format_contract(full,guest.index)
    names=PROTECTED+GUI_OBSERVERS
    if not set(names)<=full.keys():raise ValueError('partial historical formatter/Time component namespace')
    for name in names:
        if module:expected=int((module['symbols']if name in module['symbols']else module['C_support'])[name],16)
        elif name=='native_format_sprintf_words':expected=int(functions['native_runtime_sprintf']['start'],16)
        else:expected=int(functions[name]['start'],16)
        if full[name]!=expected:raise ValueError('formatter component actual provider identity differs: '+name)
    if set(int(functions[n]['start'],16)for n in PROTECTED if n in functions)&OUTER_UI:raise ValueError('formatter/Time subject cannot become an outer UI fixture')
    return {n:full[n]for n in names}
def bind_outer_ui(guest,handlers,full,owned):
    spec=guest.raw.text_rendering_inputs['profile'];by_factory={int(f['start'],16):f['name']for f in spec['functions']};records=[];allowed=set()
    for factory in sorted(OUTER_UI):
        if factory not in handlers:continue
        callback=handlers.pop(factory);name=by_factory.get(factory);actual=full[name]if name else factory
        if actual in owned.values():raise ValueError('outer receiver would replace an owned formatter/Time provider')
        if actual in handlers:raise ValueError('outer UI receiver target collision')
        def invoke(remote,regs,callback=callback,factory=factory):
            # Metadata-only role dispatch for the existing fixture. The real
            # CPU registers/PC are not edited here; the historical receiver
            # selects its unchanged role by factory PC.
            view=list(regs);view[16]=factory;return callback(remote,view)
        handlers[actual]=invoke;allowed.add(actual)
        records.append({'factory_entry':hex(factory),'actual_receiver_entry':hex(actual),'recovered_provider_used_only_as_component_receiver':name,'business_body_execution_claimed':False})
    for pc in handlers:
        if pc in full.values()and pc not in allowed:raise ValueError('undeclared C provider result fixture in formatter component: '+hex(pc))
    return {'owned_provider_names':list(owned),'outer_UI_receivers':records,'format_and_Time_bodies_replaced':False,'full_font_GDI_GUI_execution_claimed':False}
