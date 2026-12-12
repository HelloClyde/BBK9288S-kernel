"""Original scrollbar frozen scenarios; caller supplies three guests and lookup."""
import json, gzip
SCROLL_FUNCTIONS = ('native_gui_ScrollWindow', 'native_gui_EnableScrollBar', 'native_gui_GetScrollPos', 'native_gui_GetScrollRange', 'native_gui_SetScrollPos', 'native_gui_SetScrollRange', 'native_gui_ShowScrollBar', 'native_gui_SetScrollInfo', 'native_gui_GetScrollInfo', 'native_gui_scroll_select')
import collections, hashlib, json, random, struct
from test_c_recovery import STACK, STOP
from test_system_c import RET
BASE = 41156608
SIZE = 65536
G = 36250880
GS = 8192
DC = BASE + 256
WIN = BASE + 1024
CHILD = BASE + 1536
SIB = BASE + 2048
GRAND = BASE + 2560
PARENT = BASE + 3072
STATE = BASE + 3584
CARET = BASE + 4096
ALT = BASE + 4224
BITMAP = BASE + 4352
GC = BASE + 4608
GAL = BASE + 5120
QUEUE = BASE + 5632
RECT = BASE + 6144
RECT2 = BASE + 6176
REGION = BASE + 6400
PIXBUF = BASE + 6656
XORBUF = BASE + 6912
NODES = BASE + 8192
META = BASE + 65280
SCREEN = 36252168
CACHE = 36252380
HEAP = 36253440
SCREENSTATE = 36254248
GALPTR = 36251068
PIXELS = 36252100
FONT = 36253856
DESKTOP = 36253976
INSTANT = 36254444
DISPLAY = 37226192
FAKE = 41619456
VISIBLE = 36253992
Z_NORMAL = 36254224
Z_TOPMOST = 36254236
MENU = 36254188
VHEAP = 36254208
WHEAP = 36254192
STATES = BASE + 12288
ZNODES = BASE + 13312
MENUS = BASE + 13824
SCREEN_NODES = BASE + 16384
DESKHOOK = 36254436
K = 37225728
KS = 1024
DEVICE = BASE + 14080
CLASS = BASE + 14592
CREATE = BASE + 14848
TEXT = BASE + 15104
DATA = BASE + 24576
ICON = BASE + 25600
FONTIN = BASE + 25856

def w(x):
    return struct.pack('<I', x & 4294967295)

def rect(v):
    return b''.join((w(x) for x in v))

def u32(r, a):
    return struct.unpack('<I', r.read(a, 4))[0]

def exercise(guests, lookup, out):
    counts = collections.Counter()
    records = []
    observations=[]
    rng = random.Random(928831)
    created_windows = [set() for _ in guests]

    def one(short, args=(), fix=(), label='', reset=True, tree=False, kind=18, depth=0, invalid=(), logical=(), effective=(), state_rects=((0, 0, 159, 239),), input_rect=(1, 2, 40, 50), region_rects=((0, 0, 40, 40),), normal=(PARENT,), topmost=(), menus=(), version=7, dimensions=(160, 240), hit=12, prehook=0, filter_result=1, fail_call=0, widget='button', style=1207959552, status=0, image=ICON, stack_zero=False, real_heap=False, heap_bytes=28672, malloc_fail=False, calloc_fail=False, callback_mode='', backend_mode='', bits=2, bytes_per_pixel=1):
        name = short
        if reset:
            arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
            glob = bytearray((rng.getrandbits(8) for _ in range(GS)))
            kernel = bytearray(KS)
            used = 0

            def put(a, b):
                target, start = (arena, BASE) if BASE <= a < BASE + SIZE else (kernel, K) if K <= a < K + KS else (glob, G)
                assert start <= a and a + len(b) <= start + len(target), (hex(a), len(b))
                target[a - start:a - start + len(b)] = b

            def word(a, v):
                put(a, w(v))
            put(META, w(BASE + 32768) + w(0))
            put(NODES, bytes(64 * 24))

            def region(at, items):
                nonlocal used
                nodes = []
                for coords in items:
                    n = NODES + used * 24
                    used += 1
                    put(n, w(2) + rect(coords) + w(0))
                    nodes.append(n + 4)
                for a, b in zip(nodes, nodes[1:]):
                    word(a + 16, b)
                bound = (min((x[0] for x in items)), min((x[1] for x in items)), max((x[2] for x in items)), max((x[3] for x in items))) if items else (0, 0, 0, 0)
                put(at, rect(bound) + w(nodes[0] if nodes else 0) + w(nodes[-1] if nodes else 0) + w(HEAP))
            for i, window in enumerate([WIN, CHILD, SIB, GRAND, PARENT]):
                word(window, 1 | (kind if window == WIN else 17) << 16)
                put(window + 4, rect((5, 15, 115, 125)))
                put(window + 20, rect((10, 20, 110, 120)))
                word(window + 36, 134217728)
                word(window + 40, 1073741824)
                word(window + 60, 0)
                region(window + 64, invalid if window == WIN else ())
                word(window + 92, depth if window == WIN else 0)
                word(window + 96, STATE)
                word(window + 104, 0)
                word(window + 116, FAKE + i * 16)
                word(window + 184, WIN)
                word(window + 188, 0)
                word(window + 192, 0)
                word(window + 196, 0)
                word(window + 200, 0)
                word(window + 204, 0)
                word(window + 208, 0)
                word(window + 212, 0)
                word(window + 216, 0)
                word(window + 220, QUEUE)
            word(WIN + 184, WIN)
            word(WIN + 188, PARENT)
            put(PARENT + 20, rect((3, 4, 160, 240)))
            for window, coords in [(CHILD, (20, 30, 50, 60)), (SIB, (65, 35, 95, 65)), (GRAND, (4, 5, 14, 15))]:
                put(window + 20, rect(coords))
                put(window + 4, rect((coords[0] - 2, coords[1] - 2, coords[2] + 2, coords[3] + 2)))
                word(window + 188, CHILD if window == GRAND else WIN)
            if tree:
                word(WIN + 192, CHILD)
                word(CHILD + 208, SIB)
                word(CHILD + 192, GRAND)
            put(QUEUE, bytes(164))
            word(QUEUE + 16, BASE + 15360)
            word(QUEUE + 20, 16)
            put(QUEUE + 160, b'\xff\xff')
            put(RECT, rect(input_rect))
            put(RECT2, rect((2, 3, 15, 17)))
            for caret in [CARET, ALT]:
                put(caret, b''.join((w(x) for x in [2, 3, PIXBUF, XORBUF, 0, 0, 0, 16, 4, 4, 1, 1, WIN])))
            put(BITMAP, bytes(32))
            word(BITMAP + 20, PIXBUF + 128)
            put(PIXBUF, bytes(range(64)) + bytes(64) + bytes((165 + i & 255 for i in range(64))))
            put(XORBUF, b'\xcc' * 256)
            word(GALPTR, GAL)
            put(GAL, b''.join((w(x) for x in [GC, bytes_per_pixel, bits, 160, 240, 4, 0])) + bytes(28))
            put(GC, bytes(128))
            for i in range(17):
                word(PIXELS + 4 * i, 3736010752 + i)
            put(DESKTOP, rect((0, 0, 159, 239)))
            word(INSTANT, 0)
            for dc in [SCREEN, *[CACHE + i * 212 for i in range(5)], DC]:
                word(dc, 8)
                word(dc + 4, 131 if dc == DC else 129 if dc == SCREEN else 130)
                word(dc + 8, 0)
                word(dc + 12, WIN if dc != SCREEN else 0)
                word(dc + 16, GC)
                word(dc + 60, 1)
                put(dc + 64, rect((4, 5, 104, 85)))
                word(dc + 84, FONT)
                for off, value in [(112, 0), (116, 0), (120, 0), (124, 1), (128, 1), (132, 0), (136, 0), (140, 1), (144, 1)]:
                    word(dc + off, value)
                region(dc + 148, logical if dc == DC else ())
                region(dc + 176, effective if dc == DC else ())
                word(dc + 204, STATE)
                word(dc + 208, 0)
            region(STATE, state_rects)
            word(STATE + 28, 7)
            region(SCREENSTATE, state_rects)
            word(SCREENSTATE + 28, 9)
            word(SCREEN + 204, SCREENSTATE)
            region(REGION, region_rects)
            put(HEAP, w(24) + w(64) + w(used) + w(NODES))
            for i, window in enumerate([WIN, CHILD, SIB, GRAND, PARENT]):
                region(STATES + i * 32, state_rects)
                word(STATES + i * 32 + 28, version)
                word(window + 96, STATES + i * 32)
            put(HEAP, w(24) + w(64) + w(used) + w(NODES))
            put(SCREEN_NODES, bytes(32 * 24))
            put(VHEAP, w(24) + w(32) + w(0) + w(SCREEN_NODES))
            put(WHEAP, w(24) + w(64) + w(used) + w(NODES))
            put(VISIBLE, rect((0, 0, 160, 240)))
            word(MENU, MENUS if menus else 0)
            for i, coords in enumerate(menus):
                put(MENUS + i * 64, rect(coords) + bytes(48))
                word(MENUS + i * 64 + 48, MENUS + (i + 1) * 64 if i + 1 < len(menus) else 0)
                word(MENUS + i * 64 + 44, MENUS + (i - 1) * 64 if i else 0)
                word(MENUS + i * 64 + 32, WIN)
            for header, sequence, base in [(Z_NORMAL, normal, ZNODES), (Z_TOPMOST, topmost, ZNODES + 128)]:
                put(header, w(len(sequence)) + w(0) + w(base if sequence else 0))
                for i, window in enumerate(sequence):
                    put(base + i * 8, w(window) + w(base + (i + 1) * 8 if i + 1 < len(sequence) else 0))
                    word(window + 100, base + i * 8)
            put(36254008, bytes(164))
            word(36254008 + 16, BASE + 15616)
            word(36254008 + 20, 16)
            put(36254008 + 160, b'\xff\xff')
            for address in [36254172, 36254176, 36254180, 36254184, 36254280, 36254284, 36255512]:
                word(address, 0)
            put(36254448, bytes(80))
            put(36255496, w(36) + w(64) + w(0) + w(BASE + 20480))
            put(BASE + 20480, bytes(64 * 36))
            put(36255516, bytes(64))
            word(K + 396, 4294967295)
            put(37226084, b'\xff')
            put(DEVICE, w(0) + w(FAKE + 256) + w(FAKE + 272))
            put(TEXT, b'Alpha\x00' + bytes(10))
            put(CLASS, w(TEXT) + w(0) + w(0) + w(287454020) + w(FAKE) + w(573785173))
            put(CREATE, bytes(60))
            word(CREATE, 0)
            word(CREATE + 4, 0)
            word(CREATE + 8, TEXT)
            word(CREATE + 12, 0)
            word(CREATE + 16, 0)
            word(CREATE + 20, 0)
            word(CREATE + 24, FAKE)
            put(CREATE + 28, rect((10, 20, 110, 120)))
            word(CREATE + 44, 66)
            word(CREATE + 48, 0)
            word(CREATE + 52, 0)
            word(37226196, 160)
            word(37226200, 240)
            put(36250912, bytes(104))
            word(DESKHOOK, FAKE + 240 if prehook else 0)
            word(GAL + 36, FAKE + 144)
            word(GAL + 40, FAKE + 160)
            word(GAL + 28, FAKE + 304)
            word(GAL + 32, FAKE + 320)
            word(GAL + 44, FAKE + 336)
            word(GAL + 48, FAKE + 384)
            word(GAL + 52, FAKE + 400)
            put(BASE + 7168, bytes(128))
            put(36251024, bytes(12))
            put(FONTIN, bytes((i * 3 & 255 for i in range(72))))
            put(CLASS, b'LISTBOX' + bytes(10))
            word(CLASS + 16, 0)
            word(CLASS + 20, 305419896)
            word(CLASS + 28, 0)
            word(CLASS + 32, 1)
            word(CLASS + 36, 0)
            put(ICON, w(12) + w(10) + bytes(120))
            put(TEXT, b'Alpha\x00' + bytes(10))
            for i, window in enumerate([WIN, CHILD, SIB, GRAND]):
                word(window, 1179649)
                word(window + 36, style)
                word(window + 40, 0)
                word(window + 108, 0)
                word(window + 112, DATA + i * 80)
                word(window + 120, TEXT)
                word(window + 124, 12 + i)
                word(window + 184, PARENT)
                word(window + 188, PARENT)
                word(window + 208, 0)
                word(window + 212, 0)
                word(window + 216, CLASS)
                put(DATA + i * 80, bytes(80))
                word(DATA + i * 80, status)
                word(DATA + i * 80 + 4, image)
            put(WIN + 4, rect((1, 2, 51, 22)))
            put(WIN + 20, rect((1, 2, 51, 22)))
            word(PARENT, 1114113)
            word(PARENT + 36, 134217728)
            word(PARENT + 40, 0)
            word(PARENT + 184, PARENT)
            word(PARENT + 188, 0)
            word(PARENT + 120, TEXT)
            word(PARENT + 192, 0)
            if widget == 'static' and style & 15 not in [0, 1, 2, 11, 12]:
                word(WIN + 112, image)
            word(36254172, PARENT)
            for i in range(6):
                word(36254672 + i * 4, BASE + 28672 + i * 512)
            put(36254652, b''.join((w(i) for i in [0, 1, 3, 7, 15])))
            put(36254620, b'\xff' * 31)
            put(BASE + 28672, b'\xcc' * (6 * 512))
            for a, b in fix:
                if a != DISPLAY:
                    put(a, b)
            for g in guests:
                g.remote.write(BASE, arena)
                g.remote.write(G, glob)
                g.remote.write(K, kernel)
                g.remote.write(37225032, bytes(16))
                g.remote.write(36077900, w(DEVICE))
                g.remote.write(0, bytes(256))
                g.remote.write(DISPLAY, w(1))
                for a, b in fix:
                    if a == DISPLAY:
                        g.remote.write(a, b)
        elif fix:
            for g in guests:
                for a, b in fix:
                    g.remote.write(a, b)
        results = []
        for implementation, g in enumerate(guests):
            r = g.remote
            mutation_count = 0
            nested_count = 0
            put_count = 0

            def alloc(kind, zero):

                def invoke(r, v):
                    a = list(v[6:8]) if zero else [v[6]]
                    size = a[0] * a[1] if zero else a[0]
                    bump, calls = struct.unpack('<2I', r.read(META, 8))
                    okay = not (calloc_fail if zero else malloc_fail) and (not fail_call or calls + 1 != fail_call) and (size <= 4096) and (bump + size < META)
                    r.write(META + 4, w(calls + 1))
                    if okay:
                        r.write(bump, bytes(size) if zero else b'\xcc' * size)
                        r.write(META, w(bump + size + 15 & ~15))
                    return (bump if okay else 0, {'kind': kind, 'args': a, 'result': bump if okay else 0})
                return invoke

            def free(r, v):
                return (0, {'kind': 'runtime-free', 'args': [v[6]]})

            def nested_call(address, arguments, outer):
                v = list(outer)
                sp = outer[18] - 512
                v[6:10] = list(arguments) + [0] * (4 - len(arguments))
                v[16] = address
                v[18] = sp
                r.write(sp, w(STOP))
                r.setregs(v)
                events = []
                while True:
                    response = r.command('c')
                    assert response.startswith(('T05', 'S05')), response
                    got = r.regs()
                    if got[16] == STOP:
                        break
                    assert got[16] in handlers, (label, hex(got[16]))
                    value, event = handlers[got[16]](r, got)
                    events.append(event)
                    got[4] = value & 4294967295
                    got[16] = RET
                    r.setregs(got)
                assert got[:4] == v[:4] and got[18] == sp + 4 and (got[15] == 0)
                r.setregs(outer)
                return {'return': None if address in g.void_entries else got[4], 'events': events}

            def callback(r, v):
                nonlocal mutation_count, nested_count
                a = list(v[6:10])
                event = {'kind': 'window-callback', 'window': a[0], 'message': a[1], 'wp': a[2], 'lp': list(struct.unpack('<4i', r.read(a[3], 16))) if a[3] and a[1] in (176, 178) else a[3], 'paint_depth': u32(r, a[0] + 92), 'invalid_bound': list(struct.unpack('<4i', r.read(a[0] + 64, 16)))}
                if a[1] == 38:
                    event['wp'] = list(struct.unpack('<4i', r.read(a[2], 16)))
                    event['lp'] = list(struct.unpack('<4i', r.read(a[3], 16)))
                    event['output_delta'] = a[3] - a[2]
                if callback_mode == 'desktop-reenter' and (not nested_count) and (a[1] == 179):
                    nested_count += 1
                    event['nested_desktop'] = nested_call(lookup[implementation]['native_gui_desktop_proc'], [0, 248, a[0], 0], v)
                if callback_mode == 'move' and (not mutation_count) and (a[1] == 178):
                    mutation_count += 1
                    r.write(a[0] + 20, rect((1, 2, 30, 40)))
                    r.write(RECT, rect((3, 4, 55, 66)))
                if callback_mode == 'unlink' and (not mutation_count) and (a[1] == 176):
                    mutation_count += 1
                    r.write(CHILD + 208, w(0))
                    r.write(CHILD + 192, w(0))
                if callback_mode == 'nested' and (not nested_count) and (a[1] == 176):
                    nested_count += 1
                    event['nested'] = nested_call(lookup[implementation]['native_gui_InvalidateRect'], [WIN, RECT2, 0], v)
                if a[1] == 33 and callback_mode != 'geometry':
                    return (hit, event)
                if callback_mode == 'geometry' and a[1] in (33, 34, 37):
                    result = nested_call(lookup[implementation]['native_gui_default_20_5f'], a, v)
                    event['geometry'] = result
                    return (result['return'], event)
                return (0, event)

            def save(r, v):
                buffer = u32(r, v[18] + 4)
                a = list(v[6:10]) + [buffer]
                size = v[8] * v[9] * u32(r, GAL + 4) & 4294967295
                assert size <= 4096, (label, size)
                r.write(buffer, bytes((48 + i & 255 for i in range(size))))
                if backend_mode == 'save-mutate':
                    r.write(CARET + 16, w(BITMAP))
                    r.write(CARET + 28, w(7))
                return (0, {'kind': 'SaveScreenBox-backend', 'args': a, 'paint_depth': u32(r, WIN + 92), 'instant': u32(r, INSTANT)})

            def put_saved(r, v):
                nonlocal put_count
                extra = list(struct.unpack('<2I', r.read(v[18] + 4, 8)))
                a = list(v[6:10]) + extra
                put_count += 1
                event = {'kind': 'PutSavedBoxOnDC-backend', 'args': a, 'bytes': r.read(extra[1], 16).hex(), 'paint_depth': u32(r, WIN + 92), 'instant': u32(r, INSTANT)}
                if backend_mode == 'put-mutate' and put_count == 1:
                    r.write(WIN + 104, w(ALT))
                    r.write(ALT + 0, w(7))
                return (0, event)

            def submit(r, v):
                return (0, {'kind': 'MemToScreen-backend', 'args': list(v[6:10]), 'instant': u32(r, INSTANT)})
            handlers = {lookup[implementation]['native_runtime_malloc']: alloc('malloc-fixture', False), lookup[implementation]['native_runtime_calloc']: alloc('calloc-fixture', True), lookup[implementation]['native_runtime_free']: free, 33713946: save, 33676004: put_saved, 33583396: submit}

            def property_value(which):

                def invoke(r, v):
                    if backend_mode == 'property-mutate':
                        r.write(DESKTOP, w(23))
                    return (dimensions[which] & 4294967295, {'kind': 'GAL-dimension', 'index': which, 'GC': v[6], 'return': dimensions[which] & 4294967295})
                return invoke

            def desktop_hook(r, v):
                event = {'kind': 'factory-desktop-prehook', 'args': list(v[6:10]), 'desktop': list(struct.unpack('<4i', r.read(VISIBLE, 16))), 'screen_version': u32(r, SCREENSTATE + 28)}
                if callback_mode == 'nested':
                    event['nested'] = nested_call(lookup[implementation]['native_gui_internal_RebuildAllVisible'], [], v)
                return (0 if prehook == 2 else 1, event)

            def backend(r, v):
                pc = boundary_original.get(v[16], v[16])
                n = {33676798: 9, 33739348: 4, 33780356: 0, 34173294: 1}[pc]
                a = list(v[6:10]) + list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, (n - 4) * 4))) if n > 4 else list(v[6:6 + n])
                return (0, {'kind': 'declared-final-backend', 'address': hex(pc), 'args': a})

            def position(axis):

                def invoke(r, v):
                    return ((11, 22)[axis], {'kind': 'physical-position', 'axis': axis})
                return invoke

            def filter_callback(r, v):
                return (filter_result, {'kind': 'filter-callback', 'args': list(v[6:10]), 'result': filter_result})
            handlers.update({33739348: backend, 33780356: backend, 34173294: backend})

            def metric(r, v):
                return (5, {'kind': 'resource-metric', 'index': v[6], 'result': 5})
            handlers[33750508] = metric

            def bitmap_name(r, v):
                return (TEXT, {'kind': 'resource-desktop-bitmap-name', 'result': TEXT})
            handlers[33763020] = bitmap_name

            def gc_property(value):

                def invoke(r, v):
                    return (value, {'kind': 'GAL-GC-property', 'args': [v[6]], 'result': value})
                return invoke

            def gc_allocate(r, v):
                output = u32(r, v[18] + 4)
                assert STACK - 2048 <= output < STACK, (label, 'GC fifth parameter', hex(output))
                r.write(output, w(BASE + 7168))
                return (0, {'kind': 'GAL-AllocateGC', 'args': list(v[6:10]), 'fifth_pointer_written': BASE + 7168})

            def gc_release(r, v):
                return (0, {'kind': 'GAL-FreeGC', 'args': [v[6]]})
            handlers.update({FAKE + 304: gc_property(1), FAKE + 320: gc_property(2), FAKE + 336: gc_property(4), FAKE + 384: gc_allocate, FAKE + 400: gc_release})
            handlers.update({FAKE + 256: position(0), FAKE + 272: position(1), FAKE + 288: filter_callback})
            handlers.update({FAKE + i * 16: callback for i in range(5)})
            handlers.update({FAKE + 144: property_value(0), FAKE + 160: property_value(1), FAKE + 240: desktop_hook})
            procedure = 'native_gui_listbox_proc'
            for window in [WIN, CHILD, SIB, GRAND]:
                r.write(window + 116, w(lookup[implementation][procedure]))
            r.write(CLASS + 24, w(lookup[implementation][procedure]))
            if stack_zero:
                r.write(STACK - 4096, bytes(4096))
            if reset:
                r.write(BASE+0x10000,bytes((i*13+7)&255 for i in range(9600)))
                r.write(BASE+0x14000,bytes(9600))
                raw_gc=bytearray(168);struct.pack_into('<8i',raw_gc,0,160,240,160,240,1,2,40,9600)
                struct.pack_into('<6i',raw_gc,40,0,0,0,159,239,4);struct.pack_into('<I',raw_gc,68,BASE+0x10000);r.write(GC,raw_gc)
                r.write(0x23806d4,w(160));r.write(0x226809c,w(BASE+0x14000))
                r.write(0x229376c,bytes(140))
            new_fields=[(GC+140,'native_gui_fb2_Blit'),(GC+156,'native_gui_fb2_CopyBox'),(GAL+68,'native_gui_gal_SetClipping'),(GAL+144,'native_gui_gal_CopyBox'),(GAL+148,'native_gui_gal_CrossBlit'),(GC+104,'native_gui_gc_FillRect'),(GC+108,'native_gui_fb2_DrawPixel'),(GC+116,'native_gui_fb2_DrawHLine'),(GAL+84,'native_gui_gal_GetFgColor'),(GAL+88,'native_gui_gal_SetFgColor'),(GAL+124,'native_gui_gal_FillRect')]
            for field,provider in new_fields:r.write(field,w(lookup[implementation][provider]))

            primitives = {33607508: ('Draw3DControlFrame', 7), 33688008: ('Rectangle', 5), 33688528: ('FocusRect', 5), 33674460: ('FillBoxWithBitmap', 6), 33710218: ('DrawIcon', 6), 33716026: ('DrawTextEx', 6), 33715572: ('TextOutLen', 5), 33697360: ('PutSubImageArea', 8), 33786524: ('Draw3DDownFrame', 6), 33787170: ('Draw3DBorder', 5), 33786262: ('Draw3DUpFrame', 6), 33673882: ('FillBox', 5), 33696828: ('PutImageArea', 6)}

            primitives.pop(0x201d29a) # actual FillBox/GAL/GC/packed C now executes

            def primitive(r, v):
                nonlocal mutation_count
                kind, n = primitives[v[16]]
                a = list(v[6:10]) + list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, 4 * (n - 4))))
                event = {'kind': 'final-' + kind, 'args': a, 'DC_state': r.read(a[0] or SCREEN, 148).hex()}
                if kind == 'DrawTextEx':
                    event['rectangle_before'] = list(struct.unpack('<4i', r.read(a[3], 16)))
                    event['text'] = r.read(a[1], 16).hex() if a[1] else ''
                    event['args'] = a[:3] + ['rectangle-pointer', *a[4:]]
                    if a[5] & 1024:
                        q = event['rectangle_before']
                        r.write(a[3], rect((q[0], q[1], q[0] + 32, q[1] + 12)))
                    return (12, event)
                if kind == 'TextOutLen':
                    event['text'] = r.read(a[3], 16).hex() if a[3] else ''
                if backend_mode == 'mutate-status' and mutation_count == 0:
                    mutation_count += 1
                    r.write(DATA, w(status ^ 4))
                if backend_mode == 'nested-state' and mutation_count == 0:
                    mutation_count += 1
                    event['nested'] = nested_call(lookup[implementation]['native_gui_SendMessage'], [WIN, 61683, 1, 0], v)
                return (0, event)
            handlers.update({pc: primitive for pc in primitives})

            def font_metric(which):

                def invoke(r, v):
                    return ((8, 16)[which], {'kind': 'font-metric-resource', 'axis': which, 'return': (8, 16)[which]})
                return invoke
            handlers.update({33763510: font_metric(0), 33763538: font_metric(1)})

            def restore_screen(r, v):
                buffer = u32(r, v[18] + 4)
                return (0, {'kind': 'PutSavedBoxOnScreen-backend', 'args': list(v[6:10]) + [buffer], 'buffer_prefix': r.read(buffer, 16).hex()})
            handlers[33714058] = restore_screen

            def fixed_boundary(kind, n, reply=0):

                def invoke(r, v):
                    values = list(v[6:6 + min(4, n)])
                    if n > 4:
                        values += list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, 4 * (n - 4))))
                    return (reply, {'kind': kind, 'args': values})
                return invoke

            def text_extent(r, v):
                r.write(v[7], rect((0, 0))[:8])
                return (0, {'kind': 'text-extent', 'text': r.read(v[6], 16).hex()})

            def scroll_info(r, v):
                values = list(struct.unpack('<5I', r.read(v[8] + 4, 20)))
                assert values[0] == 7
                return (1, {'kind': 'scroll-info', 'window': v[6], 'bar': v[7], 'defined_fields': values, 'redraw': v[9]})
            handlers.update({33763552: text_extent, 33792008: fixed_boundary('character-boundary', 2), 33751380: fixed_boundary('scroll-position', 3, 1), 33751166: fixed_boundary('enable-scroll', 3, 1), 33752334: fixed_boundary('show-scroll', 3, 1), 33751906: scroll_info, 33751066: fixed_boundary('scroll-window', 3), 33778506: fixed_boundary('wait-painted', 1)})
            for old in [33751066, 33751166, 33751380, 33751906, 33752334]:
                handlers.pop(old, None)
            by_start = {address:name for name,address in lookup[0].items()}
            boundary_original = {lookup[implementation][by_start[at]] if at in by_start else at: at for at in handlers}
            primitives.update({actual: primitives[old] for actual, old in boundary_original.items() if old in primitives})
            handlers = {lookup[implementation][by_start[at]] if at in by_start else at: receiver for at, receiver in handlers.items()}
            if implementation:

                def reject_old(r, v):
                    raise AssertionError(('old restored scroll service', hex(v[16])))
                for name10 in SCROLL_FUNCTIONS:
                    handlers[lookup[0][name10]] = reject_old
            if real_heap:
                for malloc_name in ['native_runtime_malloc', 'native_runtime_calloc', 'native_runtime_free']:
                    handlers.pop(lookup[implementation][malloc_name])
                if reset:
                    cb = 36806340 + 4 * 12
                    r.write(cb, w(cb) + w(cb) + b'\x01\x01\x00\x00')
                    r.write(36806144, b'\x00\x00')
                    init_result, _ = g.run(lookup[implementation]['native_heap_init'], [BASE + 32768, BASE + 32768 + heap_bytes])
                    assert init_result == 0
            try:
                value, events = g.run(lookup[implementation][name], [x & 4294967295 for x in args], handlers=handlers)
            except BaseException as error:
                diagnostic = {}
                if isinstance(error, TimeoutError):
                    r.sock.sendall(b'\x03')
                    while r.recv_exact(1) != b'$':
                        pass
                    payload = bytearray()
                    while (byte := r.recv_exact(1)) != b'#':
                        payload.extend(byte)
                    assert int(r.recv_exact(2), 16) == sum(payload) & 255
                    r.sock.sendall(b'+')
                    registers = r.regs()
                    diagnostic = {'interrupted_stop': payload.decode(), 'registers': registers, 'PC': hex(registers[16]), 'stack': r.read(registers[18], 256).hex(), 'arena': r.read(BASE, SIZE).hex(), 'globals': r.read(G, GS).hex()}
                (out / 'CPU-exception.json').write_text(json.dumps({'function': name, 'label': label, 'implementation': implementation, 'args': list(args), 'error': repr(error), 'diagnostic': diagnostic}, indent=2) + '\n')
                raise
            callback_fields = []
            records_by_pointer = {CLASS: 'listbox'}
            for bucket in range(26):
                node = u32(r, 36250912 + bucket * 4)
                seen = set()
                while node:
                    assert node not in seen and len(seen) < 64
                    seen.add(node)
                    title = r.read(node, 16).split(b'\x00')[0]
                    if title == b'LISTBOX':
                        records_by_pointer[node] = 'listbox'
                    node = u32(r, node + 36)
            for record, control_kind in records_by_pointer.items():
                proc = 'native_gui_' + control_kind + '_proc'
                actual = u32(r, record + 24)
                expected = lookup[implementation][proc]
                assert actual == expected, (label, 'typed class callback', hex(record), hex(actual), hex(expected))
                callback_fields.append((record + 24, lookup[0][proc]))
            if reset:
                created_windows[implementation].clear()
            if name == 'native_gui_CreateWindowEx' and value not in [0, 4294967295]:
                created_windows[implementation].add(value)
            windows = [WIN, CHILD, SIB, GRAND] + list(created_windows[implementation]) + [e['result'] for e in events if e.get('kind') == 'calloc-fixture' and e['args'] == [220, 1] and e['result']]
            for window in windows:
                record = u32(r, window + 216)
                if record not in records_by_pointer:
                    continue
                proc = 'native_gui_' + records_by_pointer[record] + '_proc'
                actual = u32(r, window + 116)
                expected = lookup[implementation][proc]
                assert actual == expected, (label, 'typed control callback', hex(window), hex(actual), hex(expected))
                callback_fields.append((window + 116, lookup[0][proc]))
            for field,provider in new_fields:
                assert u32(r,field)==lookup[implementation][provider],('typed pixel method field',hex(field),provider)
                callback_fields.append((field,lookup[0][provider]))
            arena_after = bytearray(r.read(BASE, SIZE))
            glob_after = r.normalize(G,r.read(G,GS))
            for field, original in callback_fields:
                target, start = (arena_after, BASE) if BASE <= field < BASE + SIZE else (glob_after, G)
                target[field - start:field - start + 4] = w(original)
            results.append({'return': value, 'events': events, 'arena': arena_after.hex(), 'globals': glob_after.hex(), 'display': r.read(DISPLAY, 4).hex(), 'low': r.read(0, 256).hex(), 'kernel': r.read(K, KS).hex(), 'forwarded': r.read(37225032, 16).hex(), 'pixels':r.read(BASE+0x10000,9600).hex(),'shadow':r.read(BASE+0x14000,9600).hex(),'heap': r.read(36808592, 20).hex(), 'errno': r.read(36078200, 4).hex(), 'sem4': r.read(36806340 + 48, 12).hex()})
        if any((x != results[0] for x in results[1:])):
            diffs = []
            for i in [1, 2]:
                for key, start in [('arena', BASE), ('globals', G), ('display', DISPLAY), ('low', 0), ('kernel', K), ('forwarded', 37225032), ('heap', 36808592), ('errno', 36078200), ('sem4', 36806340 + 48)]:
                    a, b = map(bytes.fromhex, [results[0][key], results[i][key]])
                    diffs.extend(({'implementation': i, 'address': hex(start + j), 'original': x, 'C': b[j]} for j, x in enumerate(a) if x != b[j]))
            # A defined-C safety difference: original automatic packed guard
            # bytes can survive in inactive ROW_STATE scratch after a valid
            # offscreen copy. This is NOT an ordinary equality record.
            states=[bytes.fromhex(row['globals'])[0x229376c-G:0x229376c-G+140]for row in results]
            controls=[struct.unpack_from('<12i',state,8)for state in states]
            assert controls[1:]==[controls[0]]*2,('row policy state differs',label)
            last=struct.unpack_from('<i',states[0],16)[0]
            length=struct.unpack_from('<i',states[0],40)[0]
            # scratch starts56; exact native CopyRow inactive tail is after
            # its final output byte through the extra copied guard bytes.
            dead={0x229376c+56+i for i in range(last+1,length+1)}
            assert 0<=last<length<64 and diffs and all(int(d['address'],0)in dead for d in diffs),(label,'not a proved inactive packed guard',diffs[:8],last,length)
            for row in results[1:]:
                assert {k:v for k,v in row.items()if k!='globals'}=={k:v for k,v in results[0].items()if k!='globals'},'ordinary visible/object/heap/event difference'
            observations.append({'function':name,'label':label,'kind':'deterministic-zero-packed-guard','normal_reachable':True,'differences':diffs,'inactive_scratch_after_index':last,'copied_guard_through_index':length,'results':results})
            (out/'safe-padding-observations.json').write_text(json.dumps(observations,indent=2))
            return results[0]['return']
        counts[name] += 1
        records.append({'function': name, 'label': label, 'return': results[0]['return'], 'events': results[0]['events'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 50 == 0:
            print('basic controls three-way PASS', len(records), flush=True)
        return results[0]['return']
    for flags in [0x80000,0xc0000]:
        tag=f'move-listbox-{flags:x}'
        one('native_gui_listbox_register',stack_zero=True,real_heap=True,label='register-'+tag)
        one('native_gui_caption_pool_init',reset=False,real_heap=True,label='captions-'+tag)
        created=one('native_gui_CreateWindowEx',[0x2099808,TEXT,0x48000000|flags,0,12,1,2,141,70,PARENT,0],reset=False,real_heap=True,label='create-'+tag)
        assert created not in [0,0xffffffff]
        for j,text in enumerate([b'Alpha',b'Beta',b'Charlie',b'Delta',b'Echo',b'Foxtrot']):
            one('native_gui_SendMessage',[created,0xf180,0,TEXT],fix=[(TEXT,text+b'\0'+bytes(16-len(text)))],reset=False,real_heap=True,label=f'add-{j}-'+tag)
        for n,(x,y,wid,hei,paint)in enumerate([(1,2,141,70,0),(5,6,141,70,0),(9,10,129,62,0),(-3,-2,133,66,0),(20,30,129,70,0),(5,6,141,70,1)]):
            one('native_gui_MoveWindow',[created,x,y,wid,hei,paint],reset=False,real_heap=True,stack_zero=True,label=f'move-{n}-'+tag)
        one('native_gui_DestroyControl',[created],reset=False,real_heap=True,label='destroy-'+tag)
        one('native_gui_listbox_unregister',reset=False,real_heap=True,label='unregister-'+tag)
    return {'result':'PASS','cases':records,'per_function':dict(counts),'input_domain_observations':observations}
