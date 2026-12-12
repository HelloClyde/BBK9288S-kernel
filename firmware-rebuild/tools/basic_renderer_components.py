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
