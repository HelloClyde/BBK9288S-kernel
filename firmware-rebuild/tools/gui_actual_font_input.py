"""Explicit stopped-component font input; actual heap/ROS/font/2bpp bodies.

The registry's two permanent allocations live in a separately owned arena for
one fixture generation. Logical fonts continue to use the caller's allocator.
Font shutdown is outside this component domain and is never intercepted.
"""
import struct
from contextlib import contextmanager
from font_lifecycle_cases import FONT_FUNCTIONS
from console_state import CONSOLE_RANGES,prepare as prepare_console,assert_font_log,require_console

ARENA=0x27b0000;ARENA_SIZE=0x4000
FRONT=0x27b4000;SHADOW=0x27b7000;PIXEL_SIZE=9600
COMPAT_PIXELS=0x27ba000
RANGES=((ARENA,ARENA_SIZE),(FRONT,PIXEL_SIZE),(SHADOW,PIXEL_SIZE),
        (COMPAT_PIXELS,PIXEL_SIZE),(0x2380394,0x170),(0x23806e0,8),(0x2268098,164))+CONSOLE_RANGES
# fopen's real unmounted error16 is observable inside each fixture generation.
# Return the caller's prior FS error on family exit, alongside the new font RAM.
OWNED_RANGES=RANGES+((0x2308aa0,4),)
REQUIRED=FONT_FUNCTIONS+('native_gui_font_GB2312Matches','native_gui_TextOutLen','native_gui_FillBox','native_gui_MoveWindow',
 'native_gui_DrawTextEx','native_gui_FillBoxWithBitmap','native_gui_gal_BytesPerPixel',
 'native_gui_gal_PutBox','native_gui_gal_PutBoxMask','native_gui_gal_ScaleBox',
 'native_gui_fb2_PutBox','native_gui_fb2_PutBoxMask',
 'native_gui_gc_FillRect','native_gui_fb2_DrawPixel','native_gui_fb2_ReadPixel','native_gui_fb2_DrawHLine',
 'native_gui_gal_SetClipping','native_gui_gal_GetFgColor','native_gui_gal_SetFgColor',
 'native_gui_gal_FillRect','native_gui_gal_DrawPixel','native_gui_gal_GetPixel',
 'native_heap_init','native_runtime_malloc','native_runtime_free','native_ros_twai_sem','native_ros_sig_sem','native_fs_fopen',
 'native_runtime_printf','native_runtime_fprintf','native_format_core','native_format_emit_packet')
REQUIRED+=('native_gui_gal_BitsPerPixel','native_gui_gal_DrawHLine','native_gui_gal_DrawVLine',
 'native_gui_gal_DrawLine','native_gui_gal_DrawRect','native_gui_fb2_DrawVLine')
REQUIRED+=('native_gui_GetSysCharWidth','native_gui_GetSysCharHeight')
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
U=lambda r,a:int.from_bytes(r.read(a,4),'little')

def contract(g,lookup):
    raw=getattr(g,'raw',g)
    context=getattr(raw,'text_rendering_inputs',None)
    if not isinstance(context,dict):raise ValueError('caller must supply actual text_rendering_inputs profile/module')
    spec=context['profile'];functions={f['name']:f for f in spec['functions']}
    if not set(REQUIRED)<=lookup.keys() or not set(REQUIRED)<=functions.keys():raise ValueError('incomplete real font/graphics provider closure')
    from typed_font_callbacks import catalog as font_catalog
    from typed_font_lifecycle_callbacks import catalog as lifecycle_catalog
    expected={row['address']:row for row in font_catalog()['slots']+lifecycle_catalog()['slots']}
    rows=spec.get('ROM_font_operation_slots',[])+spec.get('ROM_font_lifecycle_slots',[])
    if len(rows)!=32 or len(expected)!=32 or {r['address']for r in rows}!=set(expected):raise ValueError('exact Font29+matcher3 typed callback fields required')
    for row in rows:
        proven=expected[row['address']]
        if any(row.get(k)!=proven[k]for k in ('original_target','provider','kind','initialized_RAM_address')):raise ValueError('font typed selector differs from proven catalog')
        at=int(row['initialized_RAM_address'],16)
        if not 0x2380394<=at<0x2380504 or row['provider']not in lookup:raise ValueError('font initialized-field contract differs')
        if row['provider']not in functions or functions[row['provider']]['start']!=row['original_target']:raise ValueError('font selector provider is not actual recovered entry')
    require_console(spec,lookup,context['module'])
    module=context['module']
    for name in REQUIRED:
        expected=int((module['symbols'][name]if module else functions[name]['start']),16)
        if lookup[name]!=expected:raise ValueError('font provider identity differs: '+name)
    return spec,rows

def initialize(g,lookup,F,run):
    """Call once, immediately after a complete new component fixture input.

    This does not reinitialize the caller's heap. The prior generation is dead
    at the fixture boundary; no window or logical font crosses that boundary.
    Init allocates only raw/dev records in ARENA; neither is passed to free.
    Create/Destroy/SetHdcFont run later against the unchanged caller heap.
    """
    spec,rows=contract(g,lookup);r=g.remote
    heap_before=r.read(0x231a790,20)
    first,last=struct.unpack_from('<2I',heap_before)
    if first<ARENA+ARENA_SIZE and ARENA<last:
        raise ValueError('dedicated font input overlaps the live caller heap')
    # Exact original boot copy subrange, not the whole initialized RAM image.
    r.write(0x2380394,r.read(0x2252aa0,0x170))
    for row in rows:
        at=int(row['initialized_RAM_address'],16)
        before=U(r,at)
        assert before in (int(row['original_target'],16),lookup[row['provider']]),('typed font input source',hex(at),hex(before))
        r.write(at,W(lookup[row['provider']]))
    r.write(0x22930a0,bytes(76));r.write(0x23806e0,bytes(8))
    # Registry startup has an explicitly unmounted optional external-font
    # input. Restore READY/runtime errno; subsequent modal FS uses its genuine
    # input. The actual FS errno16 is retained until family-scope restoration.
    ready=(int(spec['fixed_RAM_objects']['native_boot_ram_storage']['address'],16)+16 if 'native_boot_ram_storage'in spec.get('fixed_RAM_objects',{})else int(spec['bindings']['native_fs_initialized'],16))
    saved=[(ready,r.read(ready,4)),(0x2268278,r.read(0x2268278,4))]
    r.write(ARENA,b'\x6a'*ARENA_SIZE)
    try:
        r.write(ready,W(0))
        value,events=run(g,lookup['native_heap_init'],[ARENA+0x100,ARENA+ARENA_SIZE-0x100])
        assert value==0 and not events
        prepare_console(r)
        value,events=run(g,lookup['native_gui_font_InitRawFonts'],[])
        assert value==1 and not events;assert_font_log(r)
        assert U(r,0x2380434)==12 and U(r,0x2380438)==3 and U(r,0x2380488)==0
        assert ARENA<=U(r,0x2380480)<ARENA+ARENA_SIZE and ARENA<=U(r,0x2380484)<ARENA+ARENA_SIZE
        g.actual_font_registry_heap=r.read(0x231a790,20).hex()
    finally:
        r.write(0x231a790,heap_before)
        for at,data in saved:r.write(at,data)
    assert r.read(0x231a790,20)==heap_before,'live caller allocator changed during registry startup'
    for at,data in saved:assert r.read(at,len(data))==data
    r.write(FRONT,b'\x1b'*PIXEL_SIZE);r.write(SHADOW,b'\x1b'*PIXEL_SIZE);r.write(COMPAT_PIXELS,b'\x1b'*PIXEL_SIZE)
    r.write(0x2268098,W(FRONT,SHADOW));r.write(0x22680a0,bytes(156))
    # Keep all fixture DCs on the actual statically owned system logfont.
    for dc in (F.SCREEN,*[F.CACHE+212*j for j in range(5)],F.DC):
        for off,value in ((20,0),(24,1),(32,3),(48,3),(80,3),(84,F.FONT)):r.write(dc+off,W(value))
    for window in (F.WIN,F.CHILD,F.SIB,F.GRAND,F.PARENT):r.write(window+44,W(0))
    colors=int(spec['fixed_RAM_objects']['native_gui_element_colors']['address'],16)
    r.write(colors,W(*(j&3 for j in range(37))))
    gc=bytearray(168);struct.pack_into('<18I',gc,0,160,240,160,240,1,2,40,PIXEL_SIZE,1,3,0,0,0,159,239,4,0,FRONT)
    r.write(F.GC,gc)
    fields=[(F.GC+104,'native_gui_gc_FillRect'),(F.GC+108,'native_gui_fb2_DrawPixel'),
      (F.GC+112,'native_gui_fb2_ReadPixel'),(F.GC+116,'native_gui_fb2_DrawHLine'),
      (F.GC+144,'native_gui_fb2_PutBox'),(F.GC+152,'native_gui_fb2_PutBoxMask'),
      (F.GAL+28,'native_gui_gal_BytesPerPixel'),
      (F.GAL+68,'native_gui_gal_SetClipping'),(F.GAL+84,'native_gui_gal_GetFgColor'),
      (F.GAL+88,'native_gui_gal_SetFgColor'),(F.GAL+124,'native_gui_gal_FillRect'),
      (F.GAL+128,'native_gui_gal_PutBox'),(F.GAL+136,'native_gui_gal_PutBoxMask'),(F.GAL+140,'native_gui_gal_ScaleBox'),
      (F.GAL+176,'native_gui_gal_DrawPixel'),(F.GAL+180,'native_gui_gal_GetPixel')]
    # Frame/outline drawing follows the real GAL and physical methods.
    fields +=[(F.GAL+32,'native_gui_gal_BitsPerPixel'),
      (F.GAL+152,'native_gui_gal_DrawHLine'),(F.GAL+164,'native_gui_gal_DrawVLine'),
      (F.GAL+188,'native_gui_gal_DrawLine'),(F.GAL+192,'native_gui_gal_DrawRect'),
      (F.GC+128,'native_gui_fb2_DrawVLine')]
    fields +=[(int(row['initialized_RAM_address'],16),row['provider'])for row in rows]
    for at,name in fields:r.write(at,W(lookup[name]))
    for j in range(17):r.write(F.PIXELS+4*j,W(j&3))
    # A synthetic expanded Bitmap28 replaces the old zero-sized placeholder.
    # This is fixture input, not a bitmap decoding/output implementation.
    r.write(F.BITMAP,W(0,8,8,8)+b'\x01\x08\0\0'+W(F.PIXBUF+128,0xffffffff))
    r.write(F.PIXBUF+128,bytes(j&3 for j in range(64)))
    g.actual_font_fields=fields
    g.actual_font_initializations=getattr(g,'actual_font_initializations',0)+1

def allocate_component_gc(g,lookup,F,arguments,output):
    """Explicit remaining GAL allocator boundary; valid private 2bpp storage.

    The component GC uses display-padded 40B rows and independently owned
    pixels. All drawing/bitmap/transfer methods execute real providers.
    No native AllocateGC result/body equivalence is claimed by this fixture.
    """
    r=g.remote;old_gc,width,height,_=arguments
    assert old_gc==F.GC and 0<=width<=160 and 0<=height<=240,('component GC domain',arguments)
    gc=bytearray(r.read(F.GC,168));width=width or 160;height=height or 240
    struct.pack_into('<8I',gc,0,width,height,160,240,1,2,40,PIXEL_SIZE)
    struct.pack_into('<5I',gc,40,0,0,0,width-1,height-1)
    struct.pack_into('<I',gc,68,COMPAT_PIXELS)
    target=F.BASE+0x1c00;r.write(target,gc);r.write(output,W(target))
    methods=[(target+(at-F.GC),name)for at,name in g.actual_font_fields if F.GC<=at<F.GC+168]
    for field in methods:
        if field not in g.actual_font_fields:g.actual_font_fields.append(field)
    return target

def normalize(g,lookup,original,at,data):
    data=bytearray(g.remote.normalize(at,data))
    for field,name in getattr(g,'actual_font_fields',()):
        if at<=field<=at+len(data)-4:
            assert U(g.remote,field)==lookup[name],('actual typed font/GAL field changed',hex(field),name)
            data[field-at:field-at+4]=W(original[name])
    return data

def state(g,lookup,original):
    return [{'address':hex(at),'bytes':normalize(g,lookup,original,at,g.remote.read(at,size)).hex()}for at,size in RANGES]

def initialize_copy_methods(g,lookup,F):
    """Time's genuine MoveWindow/BitBlt consumer needs these four methods."""
    spec,_=contract(g,lookup);raw=getattr(g,'raw',g)
    module=raw.text_rendering_inputs['module'];functions={f['name']:f for f in spec['functions']}
    fields=((F.GAL+144,'native_gui_gal_CopyBox'),(F.GAL+148,'native_gui_gal_CrossBlit'),
            (F.GC+140,'native_gui_fb2_Blit'),(F.GC+156,'native_gui_fb2_CopyBox'))
    for at,name in fields:
        assert name in functions and name in lookup,'partial real MoveWindow/BitBlt dependency'
        expected=int(module['symbols'][name]if module else functions[name]['start'],16)
        assert lookup[name]==expected,'wrong real copy-method provider'
        g.remote.write(at,W(expected))
    g.actual_font_fields+=list(fields)

def observe_system_metrics(g,lookup,handlers,observers,args):
    """Replace the two old constant boundaries with actual function entries.

    InitRawFonts has already produced the real default SBC record in this
    fixture generation. Observation leaves R4, PC and the font state untouched.
    """
    spec,_=contract(g,lookup)
    functions={row['name']:row for row in spec['functions']}
    entries=((0x20330b6,'native_gui_GetSysCharWidth','font-width'),
             (0x20330d2,'native_gui_GetSysCharHeight','font-height'))
    for original,name,label in entries:
        if int(functions[name]['start'],16)!=original or functions[name]['return']!='int':
            raise ValueError('system metric original C/ABI contract differs: '+name)
        if original not in handlers:raise ValueError('old system metric boundary missing: '+name)
        del handlers[original]
        def observe(remote,registers,name=name,label=label):
            if registers[16]!=lookup[name]:raise ValueError('system metric actual entry differs: '+name)
            if not hasattr(g,'actual_system_metric_entries'):g.actual_system_metric_entries=[]
            g.actual_system_metric_entries.append({'provider':name,'PC':hex(registers[16]),'result_or_PC_fixture':False})
            return {'backend':label,'args':args(registers,0)}
        observers[lookup[name]]=observe

@contextmanager
def input_scope(guests,lookup,out):
    """Own only new font RAM and actual packed automatic-object observers."""
    import json
    from pathlib import Path
    from test_gui_fillbox import frame_contracts
    from gui_bitmap_trace import BitmapRemote
    for g,n in zip(guests,lookup):contract(g,n)
    frames=frame_contracts(guests,lookup);saved=[];traces=[];primary=None
    try:
        for i,g in enumerate(guests):
            remote=g.remote;regions=[(at,remote.read(at,size))for at,size in OWNED_RANGES]
            traced=BitmapRemote(remote,lookup[i],frames[i],g.text_rendering_inputs['breakpoints']);traced.external.update(g.text_rendering_inputs['breakpoints'])
            for name in ('native_gui_DrawTextEx','native_gui_font_InitRawFonts','native_gui_CreateLogFont','native_gui_DestroyLogFont','native_gui_SetHdcFont','native_runtime_printf','native_format_emit_packet'):
                traced.positive[lookup[i][name]]=name;traced.add(lookup[i][name])
            saved.append((g,remote,traced,regions));g.remote=traced
        yield
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for g,remote,traced,regions in reversed(saved):
            traces.append({'frames':traced.frame,'retired':traced.retired,'DMA':traced.dmas,
              'normalizations':traced.raw_normalizations,'actual_entries':traced.real_entries})
            try:
                # A failed body may stop inside an automatic object. Remove
                # only observer-owned BPs; do not claim that object retired.
                if primary is None:traced.close()
                else:
                    for at in tuple(traced.owned):traced.unown(at)
                g.remote=remote
                for at,data in reversed(regions):remote.write(at,data)
                for at,data in regions:assert remote.read(at,len(data))==data
            except BaseException as error:errors.append(repr(error));g.remote=remote
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'actual-font-input-and-packed-lifetimes.json').write_text(json.dumps({
          'result':'PASS_RESTORED'if primary is None and not errors else'FAILED_BODY_CLEANED'if not errors else'RESTORATION_FAILURE',
          'primary_error':primary,'cleanup_errors':errors,'implementations':list(reversed(traces)),
          'registry_allocation_owner':'dedicated stopped-component arena; raw/dev records survive only this fixture generation',
          'logical_font_allocation_owner':'unchanged caller heap; genuine Create/Destroy bodies',
          'FontTerminate_in_scope':False,'hardware_or_full_backend_claimed':False},indent=2)+'\n',encoding='utf8')
        if errors and primary is None:raise RuntimeError(errors)
