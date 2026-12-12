"""Exact Scroll API receiver bindings for the ListBox component oracle.

These receivers measure calls made by ListBox; they do not execute Scroll bodies.
The separate scrollbar consumer oracle runs the real ListBox -> Scroll chain.
"""

# Factory address, C provider name, and the receiver's actual argument contract.
CONTRACTS = (
    (0x203001a, 'native_gui_ScrollWindow', 'void(int,int,int)'),
    (0x203007e, 'native_gui_EnableScrollBar', 'unsigned(int,int,unsigned)'),
    (0x2030154, 'native_gui_SetScrollPos', 'unsigned(int,int,int)'),
    (0x2030362, 'native_gui_SetScrollInfo',
     'unsigned(int,int,const T_GUI_ScrollInfo*,unsigned)'),
    (0x203050e, 'native_gui_ShowScrollBar', 'unsigned(int,int,unsigned)'),
)


def bindings(guest, factory, current):
    """Validate only these five provider identities, including linked symbols."""
    inputs = guest.listbox_inputs
    rows = {f['name']: f for f in inputs['profile']['functions']}
    module = inputs['module']
    result = []
    for old, name, signature in CONTRACTS:
        row = rows.get(name)
        if row is None or int(row['start'], 16) != old:
            raise ValueError('ListBox Scroll contract factory entry: ' + name)
        if row.get('source') != 'window_scroll_services.c' or factory.get(name) != old:
            raise ValueError('ListBox Scroll contract provider source: ' + name)
        actual = current.get(name)
        if module is None:
            if actual != old:
                raise ValueError('ListBox factory Scroll lookup: ' + name)
        else:
            base = int(module['address'], 16)
            symbol = module['symbols'].get(name)
            if (symbol is None or int(symbol, 16) != actual or actual == old
                    or not base <= actual < base + module['bytes']):
                raise ValueError('ListBox linked Scroll lookup: ' + name)
        result.append({'factory': old, 'provider': name, 'address': actual,
                       'signature': signature, 'execution': 'component_receiver_fixture'})
    if len({r['address'] for r in result}) != len(result):
        raise ValueError('ListBox Scroll receiver address collision')
    return result


def remap_receivers(handlers, contracts):
    """Move declared component receivers; original bodies remain reject guarded."""
    result = dict(handlers)
    moves = [(r['factory'], r['address']) for r in contracts
             if r['factory'] in handlers and r['factory'] != r['address']]
    for old, actual in moves:
        if actual in handlers:
            raise ValueError('ListBox Scroll receiver overwrite')
        result[actual] = result.pop(old)
    return result
