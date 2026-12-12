"""Keep two audited oracle code placements below the original heap boundary."""
START=0x2396000
LIMIT=0x2400000
PREFERRED=0x23d0000
PAGE=0x1000

def choose_moved_module_address(primary,*,needs_application_range):
    if not needs_application_range:return 0x2700000
    base=int(primary['address'],16)
    size=primary['bytes']
    if type(size)is not int or size<=0:raise ValueError('invalid actual primary module extent')
    end=base+size
    if base!=START or end>=LIMIT:raise ValueError('primary C module exceeds audited code reservation')
    if PREFERRED>=end and PREFERRED+size<LIMIT:return PREFERRED
    packed=(end+PAGE-1)//PAGE*PAGE
    if packed<end or packed+size>=LIMIT:
        raise ValueError('two disjoint module extents do not fit before the original heap')
    return packed

def validate_moved_module_extents(primary,moved):
    p=int(primary['address'],16);q=int(moved['address'],16)
    pn=primary['bytes'];qn=moved['bytes']
    if type(pn)is not int or type(qn)is not int or min(pn,qn)<=0:
        raise ValueError('invalid linked module extents')
    if p!=START or q%PAGE or q<p+pn or q+qn>=LIMIT:
        raise ValueError('actual linked code placements overlap or exceed original heap boundary')
    return {'primary_start':hex(p),'primary_end':hex(p+pn),'moved_start':hex(q),
            'moved_end':hex(q+qn),'original_heap_start':hex(LIMIT),
            'gap_between_modules':q-(p+pn),'bytes_before_heap':LIMIT-(q+qn),
            'actual_two_module_extents_nonoverlapping':True}
