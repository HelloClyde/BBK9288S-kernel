"""Borrowed FileDialog scratch separated from live font and renderer storage."""
STATE_BASE=0x2780000
MAX_COMPARED=65538+1024
STATE_BYTES=0x11000
NODE_BASE=0x27d0000
NODE_BYTES=0x11000


def validate_layout(*,state_base=STATE_BASE,state_bytes=STATE_BYTES,live_heap=None,module=None):
    from gui_actual_font_input import ARENA,ARENA_SIZE,FRONT,SHADOW,COMPAT_PIXELS,PIXEL_SIZE
    from settings_gui_fixture import BASE,SIZE
    from settings_gui_fs_fixture import BASE as FS_BASE
    from test_c_recovery import STACK
    if type(state_base)is not int or state_bytes!=STATE_BYTES or MAX_COMPARED>state_bytes:
        raise ValueError('exact FileDialog scratch extent required')
    protected=[('live-font-arena',ARENA,ARENA_SIZE),('font-front-pixels',FRONT,PIXEL_SIZE),
        ('font-shadow-pixels',SHADOW,PIXEL_SIZE),('font-compat-pixels',COMPAT_PIXELS,PIXEL_SIZE),
        ('window-fixture-and-modal-heap',BASE,SIZE),('FS-cache-and-thread-packet',FS_BASE,0x10000),
        ('path-heap',0x2730000,0x8000),('caller-stack-RET-STOP-lease',STACK-0x10000,0x12000)]
    if live_heap is not None:
        first,last=live_heap
        if type(first)is not int or type(last)is not int or not first<last:
            raise ValueError('invalid actual live heap interval')
        protected.append(('actual-live-heap',first,last-first))
    if module is not None:
        protected.append(('actual-loaded-C-module',int(module['address'],16),module['bytes']))
    owned=[('FileDialog-state-and-full-path-tail',state_base,state_bytes),('FileDialog-node-and-full-output-tail',NODE_BASE,NODE_BYTES)]
    for index,(label,start,size)in enumerate(owned):
        if not 0x2700000<=start<start+size<=0x2800000:raise ValueError('FileDialog borrowed fixture outside declared test RAM')
        for other,at,count in protected+owned[index+1:]:
            if start<at+count and at<start+size:raise ValueError(label+' overlaps '+other)
    return {'owned':[{'role':label,'start':hex(start),'bytes':size,'end':hex(start+size)}for label,start,size in owned],
        'protected':[{'role':label,'start':hex(start),'bytes':size,'end':hex(start+size)}for label,start,size in protected],
        'maximum_ordinary_path_comparison_bytes':MAX_COMPARED,
        'symbolic_external_control_handler_PC_values_are_not_written_code_or_RAM_leases':True,
        'physical_task_stack_or_application_memory_budget_claimed':False}
