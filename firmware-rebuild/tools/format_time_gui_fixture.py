"""Initialization only, extracted from accepted basic-controls fixture; no API handlers."""
import random, struct
BASE = 0x27a0000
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

def make_fixture(guests, lookup, short='', args=(), fix=(), label='', reset=True, tree=False, kind=18, depth=0, invalid=(), logical=(), effective=(), state_rects=((0, 0, 159, 239),), input_rect=(1, 2, 40, 50), region_rects=((0, 0, 40, 40),), normal=(PARENT,), topmost=(), menus=(), version=7, dimensions=(160, 240), hit=12, prehook=0, filter_result=1, fail_call=0, widget='button', style=1207959552, status=0, image=ICON, stack_zero=False, real_heap=False, heap_bytes=28672, malloc_fail=False, calloc_fail=False, callback_mode='', backend_mode='', bits=2, bytes_per_pixel=1):
    rng = random.Random(928831)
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
        put(CLASS, (b'BUTTON' if widget == 'button' else b'STATIC') + bytes(10))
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
