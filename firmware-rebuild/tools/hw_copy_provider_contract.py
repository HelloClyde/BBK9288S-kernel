"""Pinned HW leaf identity and actual loaded C-module binding for observers."""
import hashlib
NAME='native_gui_hw_CopyBytes'
FACTORY=0x2005332
END=0x2005388
PIN='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
def actual_HW_entry(guest,table,index):
    inputs=getattr(guest,'hardware_copy_inputs',None)
    if inputs is None:
        if NAME in table:raise ValueError('HW C provider needs actual profile/module inputs')
        return FACTORY
    if not isinstance(inputs,dict)or set(inputs)!={'profile','module'}:raise ValueError('invalid HW caller input contract')
    spec=inputs['profile'];rows=[f for f in spec['functions']if f['name']==NAME]
    if not rows:
        if NAME in table:raise ValueError('HW symbol is not an actual profile provider')
        return FACTORY
    if len(rows)!=1 or spec['source_sha256']!=PIN:raise ValueError('HW factory identity differs')
    f=rows[0]
    if (int(f['start'],16),int(f['end'],16),f['return'],f['source'])!=(FACTORY,END,'void','gui_hw_copy.c'):
        raise ValueError('HW original owner/ABI range differs')
    target=table.get(NAME)
    if type(target)is not int:raise ValueError('missing actual HW endpoint')
    if index==0:
        if target!=FACTORY or inputs['module']is not None:raise ValueError('factory HW namespace differs')
        return target
    module=inputs['module']
    if not isinstance(module,dict):raise ValueError('missing actual loaded HW module')
    base=int(module['address'],16);end=base+module['bytes']
    if not 0x2396000<=base<=target<end<0x2400000:raise ValueError('HW code is not in actual allowed C module')
    if int(module['symbols'].get(NAME,'0'),16)!=target or target==FACTORY:raise ValueError('HW entry is not the actual module symbol')
    raw=guest.remote.read(base,module['bytes'])
    if hashlib.sha256(raw).hexdigest()!=module['sha256']:raise ValueError('actual loaded HW module bytes differ')
    return target
