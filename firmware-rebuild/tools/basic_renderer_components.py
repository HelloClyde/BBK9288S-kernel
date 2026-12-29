"""Narrow declared component dependency identities, never a generic C-body bypass."""
CONTRACTS={0x2027574:('native_gui_TextOutLen',('native_gui_backend_BasicTextOutLen','settings_backend_TextOutLen','time_backend_TextOut','native_gui_backend_DrawText')),
           0x201d29a:('native_gui_FillBox',('native_gui_backend_FillBox','native_gui_backend_BasicFillBox','resource_backend_DrawBackground','time_backend_FillBox'))}
def renderer_component_endpoint(table,index,factory):
    if factory not in CONTRACTS:raise ValueError('renderer boundary is not declared')
    name,aliases=CONTRACTS[factory]
    if name not in table:
        if any(a in table for a in aliases):raise ValueError('partial renderer provider namespace')
        return factory
    target=table[name]
    if type(target)is not int:raise ValueError('invalid renderer endpoint')
    if index==0:
        if target!=factory:raise ValueError('factory renderer identity differs')
    elif not 0x2396000<=target<0x2400000:raise ValueError('stale or missing C renderer endpoint')
    if any(a in table and table[a]!=target for a in aliases):raise ValueError('renderer alias bypasses actual C provider')
    return target

# Historical aliases are acceptable only when consistent with the provider.
BASIC_DRAWING={
    'native_gui_backend_BasicFillBox':('native_gui_FillBox',0x201d29a),
    'native_gui_backend_BasicPutSubImage':('native_gui_PutSubImageArea',0x2022e50),
    'native_gui_backend_BasicTextOutLen':('native_gui_TextOutLen',0x2027574),
}
def basic_drawing_address(table,index,name):
    provider,factory=BASIC_DRAWING[name]
    actual=table.get(provider)
    legacy=table.get(name)
    if actual is not None and legacy is not None and actual!=legacy:
        raise ValueError('conflicting basic drawing endpoints: '+name)
    value=actual if actual is not None else legacy
    if value is None:return factory
    if type(value)is not int or not 0<value<=0xffffffff or value&1:
        raise ValueError('invalid basic drawing endpoint: '+name)
    if not index and value!=factory:
        raise ValueError('unexpected factory drawing endpoint: '+name)
    return value
