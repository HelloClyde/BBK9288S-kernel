"""Exact component boundary identity; does not claim BitBlt body execution."""
FACTORY_BITBLT=0x201ddfe
PROVIDER='native_gui_BitBlt'
ALIAS='native_gui_backend_BitBlt'
SIGNATURE='void(int,int,int,int,int,int,int,int,unsigned)'
def component_BitBlt_endpoint(table,index):
    if PROVIDER not in table:
        if ALIAS in table:raise ValueError('partial BitBlt provider namespace')
        return FACTORY_BITBLT
    target=table[PROVIDER]
    if type(target)is not int:raise ValueError('invalid BitBlt endpoint')
    if index==0:
        if target!=FACTORY_BITBLT:raise ValueError('factory BitBlt identity differs')
    elif not 0x2396000<=target<0x2400000:
        raise ValueError('stale or missing actual C BitBlt endpoint')
    if ALIAS in table and table[ALIAS]!=target:raise ValueError('BitBlt alias bypasses its actual C provider')
    return target
