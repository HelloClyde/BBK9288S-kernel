"""ListBox frozen scenarios; caller supplies guests and provider mappings."""
import json, struct, hashlib, collections, gzip, itertools
from gui_listbox_scroll_boundaries import bindings, remap_receivers
BASE = 40566784
SIZE = 32768
STATE = BASE + 256
ITEMS = BASE + 4096
POOL = BASE + 12288
ALLOC = BASE + 16384
TEXT = BASE + 20480
RECT = BASE + 24576
POSITION = BASE + 24832
FONT = BASE + 25088
CONTROL = BASE + 26624
PARENT = BASE + 26880
DC = BASE + 27136
ICON = BASE + 27648
w = lambda n: struct.pack('<I', n & 4294967295)
words = lambda *ns: b''.join((w(n) for n in ns))
sha = lambda b: hashlib.sha256(b).hexdigest()

def exercise(gs, lookup, out):
    scroll_bindings = [bindings(g, lookup[0], lookup[i]) for i, g in enumerate(gs)]
    records = []
    counts = collections.Counter()
    sequence = 0

    def one(short, args, fields=None, nodes=(), position=0, malloc=ALLOC, fontheight=12, client=(0, 0, 159, 239), control_style=0, boundary=0, icon=ICON, needle=b'abc'):
        nonlocal sequence
        sequence += 1
        name = 'native_gui_listbox_' + short
        results = []
        fields = fields or {}
        for i, g in enumerate(gs):
            r = g.remote
            r.write(BASE, bytes([165]) * SIZE)
            state = [0, 0, 0, 3, 0, 12, 1, 3, 64, 0, 2, 6, 0, 8, POOL, POOL + 7 * 20, POOL, 0, 0, 0]
            for field, value in fields.items():
                state[field // 4] = value
            r.write(STATE, words(*state))
            r.write(POSITION, w(position))
            r.write(RECT, words(11, 22, 33, 44))
            r.write(FONT + 56, w(fontheight))
            for at, txt, flags, next in nodes:
                address = TEXT + (at - ITEMS) // 20 * 32 if ITEMS <= at < ITEMS + 20 * 32 else TEXT + 4096 + (at - POOL) // 20 * 32
                r.write(address, txt + b'\x00')
                r.write(at, words(address, flags, icon if short == 'paint' else 305397760 + (at & 255), 1985229328, next))
            r.write(CONTROL + 36, w(control_style))
            r.write(CONTROL + 112, w(STATE))
            r.write(CONTROL + 124, struct.pack('<H', 4660))
            bitmap = bytearray(16)
            bitmap[5] = 2
            struct.pack_into('<HH', bitmap, 8, 32 if short == 'paint' and args[1] & 512 else 16, 64 if short == 'paint' and args[1] & 512 else 32)
            r.write(ICON, bitmap)
            r.write(36252100, words(*[256 + i * 17 for i in range(32)]))
            if short in ['find', 'proc']:
                r.write(FONT, needle + bytes(1))
            r.write(FONT + 128, words(0, FONT, 1, ICON))
            r.write(CONTROL + 152, bytes(1))
            events = []

            def memory(kind, n, reply=0):

                def f(r, v):
                    event = {'kind': kind, 'args': list(v[6:6 + n])}
                    return (reply, event)
                return f

            def alloc(r, v):
                return (malloc, {'kind': 'malloc', 'bytes': v[6]})

            def getrect(r, v):
                r.write(v[7], words(*client))
                return (1, {'kind': 'GetClientRect', 'window': v[6], 'rectangle': list(client)})

            def invalid(r, v):
                return (4660, {'kind': 'InvalidateRect', 'window': v[6], 'rectangle': None if not v[7] else r.read(v[7], 16).hex(), 'erase': v[8]})

            def font(r, v):
                return (fontheight, {'kind': 'default-font-height', 'return': fontheight})

            def extent(r, v):
                assert v[18] <= v[7] < 41934848
                r.write(v[7], words(10, 12))
                return (0, {'kind': 'text_extent', 'text': r.read(v[6], 32).split(bytes(1), 1)[0].hex()})

            def half(r, v):
                return (boundary, {'kind': 'half_character', 'text': r.read(v[6], 32).split(bytes(1), 1)[0].hex(), 'skip': v[7], 'return': boundary})

            def primitive(kind, n):

                def f(r, v):
                    values = list(v[6:6 + min(n, 4)])
                    values += list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, 4 * (n - 4)))) if n > 4 else []
                    return (0, {'kind': kind, 'args': values})
                return f

            def scroll_info(r, v):
                assert v[18] <= v[8] and v[8] + 28 <= 41934848
                values = list(struct.unpack('<5I', r.read(v[8] + 4, 20)))
                assert values[0] == 7
                return (1, {'kind': 'SetScrollInfo', 'window': v[6], 'bar': v[7], 'defined_mask_range_page_position': values, 'redraw': v[9]})

            def calloc(r, v):
                r.write(STATE, bytes(80))
                return (STATE, {'kind': 'calloc', 'count': v[6], 'size': v[7]})

            def capalloc(r, v):
                return (ALLOC + 512, {'kind': 'caption_alloc', 'length': v[6]})

            def reject(r, v):
                raise AssertionError(('old C provider fallback', i, hex(v[16])))
            handlers = {lookup[i]['native_runtime_malloc']: alloc, lookup[i]['native_runtime_free']: memory('free', 1), lookup[i]['native_gui_caption_free']: memory('caption_free', 1), lookup[i]['native_gui_GetClientRect']: getrect, lookup[i]['native_gui_InvalidateRect']: invalid, 33763538: font}
            for at, handler in [(33763552, extent), (33792008, half), (33751380, primitive('SetScrollPos', 3)), (33751166, primitive('EnableScrollBar', 3)), (33752334, primitive('ShowScrollBar', 3)), (33751906, scroll_info)]:
                handlers[at] = handler
            for target, kind, n in [('native_gui_backend_BasicFillBox', 'FillBox', 5), ('native_gui_backend_BasicPutSubImage', 'PutSubImage', 8), ('native_gui_backend_BasicTextOutLen', 'TextOutLen', 5)]:
                from basic_renderer_components import BASIC_DRAWING, basic_drawing_address
                assert NATIVE_BACKENDS[target] == BASIC_DRAWING[target][1]
                actual = basic_drawing_address(lookup[i], i, target)
                assert actual
                handlers[actual] = primitive(kind, n)
            handlers[lookup[i]['native_gui_internal_ControlByKind']] = memory('ControlByKind', 1, CONTROL)
            handlers[lookup[i]['native_gui_GetParent']] = memory('GetParent', 1, PARENT)
            handlers[lookup[i]['native_gui_SendNotifyMessage']] = primitive('SendNotifyMessage', 4)
            handlers[lookup[i]['native_gui_DefaultControlProc']] = primitive('DefaultControlProc', 4)
            handlers[lookup[i]['native_runtime_calloc']] = calloc
            handlers[lookup[i]['native_gui_caption_alloc']] = capalloc
            handlers[lookup[i]['native_gui_DestroyControl']] = primitive('DestroyControl', 1)
            handlers[lookup[i]['native_gui_BeginPaint']] = memory('BeginPaint', 1, DC)
            handlers[lookup[i]['native_gui_EndPaint']] = primitive('EndPaint', 2)
            handlers[lookup[i]['native_gui_GetClientDC']] = memory('GetClientDC', 1, DC)
            handlers[lookup[i]['native_gui_ReleaseDC']] = primitive('ReleaseDC', 1)
            handlers[33751066] = primitive('ScrollWindow', 3)
            handlers[33778506] = primitive('WaitPainted', 1)
            handlers[lookup[i].get('native_gui_GetSystemFont', 33711690)] = memory('GetSystemFont', 0, FONT)
            handlers[33763510] = font
            handlers[33696828] = primitive('DrawBitmap', 6)
            handlers = remap_receivers(handlers, scroll_bindings[i])
            if i:
                for name0, at in lookup[0].items():
                    if name0 in lookup[i] and lookup[i][name0] != at and (at not in handlers):
                        handlers[at] = reject
            value, events = g.run(lookup[i][name], [a & 4294967295 for a in args], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex()})
        label = short + '-' + str(sequence - 1)
        assert results[0] == results[1] == results[2], failure(out, label, results)
        records.append({'function': name, 'label': label, 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts[name] += 1
        if len(records) % 100 == 0:
            print('Listbox helper strict', len(records), flush=True)

    def chain(n, at=ITEMS):
        return [(at + j * 20, bytes([97 + j]), j & 1, at + (j + 1) * 20 if j + 1 < n else 0) for j in range(n)]

    def proc(message, wp=0, lp=0, style=0, n=5, top=0, current=1, visible=3, cols=1, extra=None, needle=b'ab', node_flags=None):
        fields = {4: n, 8: top, 12: visible, 16: current, 24: cols, 28: max(1, visible // cols), 48: ITEMS if n else 0, 64: 0, 68: 0}
        if extra:
            fields.update(extra)
        nodes = [(a, b'abcd' if j % 2 else b'xyz', flags if node_flags is None else node_flags, next) for j, (a, txt, flags, next) in enumerate(chain(n))]
        one('proc', [CONTROL, message, wp, lp], fields, nodes, control_style=style, needle=needle)
    for message in [4, 38, 66, 96, 100, 102, 290, 306, 307, 308, 304, 305, 177, 176, 61828, 61835, 61832, 61855, 61838, 61840, 61842, 61843, 61844, 61857, 61874, 57005]:
        for style, n in itertools.product([0, 1, 8, 4096, 8192, 12801], [0, 5]):
            proc(message, lp=FONT if message == 305 else 0, style=style, n=n, current=0 if not n else 1)
    for message in [61831, 61834, 61833, 61849, 61850, 61866, 61867, 61868, 61869, 61870, 61873, 61848]:
        for index, style in itertools.product([-1, 0, 2, 4, 5, 10], [0, 4096, 8192, 12288]):
            if message == 61873 and index >= 5 and style & 8192:
                continue
            if message == 61848:
                lp = RECT
            elif message in [61849, 61850]:
                lp = FONT + 128
            elif message in [61833, 61866]:
                lp = FONT
            else:
                lp = 2
            proc(message, index, lp, style=style)
    for message in [61824, 61825]:
        for position, style, n in itertools.product([-1, 0, 1, 10], [0, 2, 32768, 4096, 8192, 12288], [0, 3]):
            proc(message, position, FONT + 128 if style & 12288 else FONT, style=style, n=n, current=0)
    for message in [61826, 61830, 61854, 61847]:
        for index, n, style in itertools.product([-1, 0, 1, 2, 4, 10], [0, 1, 5], [0, 8, 32768]):
            if message == 61826 and (not n):
                continue
            proc(message, index, style=style, n=n, current=0 if n < 2 else 1)
    for message in [61829, 61841, 61839, 61858, 61856, 61875, 61876, 48, 49]:
        for value, style in itertools.product([0, 1, 4294967295], [0, 1, 8, 4096, 8192, 131072]):
            lp = FONT if message in [61839, 61858] else RECT if message == 61841 else value
            proc(message, value, lp, style=style)
    for command, position, style, top in itertools.product(range(0, 13), [0, 1, 3], [0, 1, 8, 512], [0, 2, 5]):
        proc(67, command, position, style=style, n=9, top=top, current=top, visible=4, cols=2 if style & 512 else 1)
    for key, style, top in itertools.product([1, 28, 102, 103, 104, 105, 106, 107, 108, 109, 119], [0, 1, 8, 4096, 20481, 131072, 131585], [0, 2]):
        proc(16, key, style=style, n=9, top=top, current=top + 1, visible=4, cols=2 if style & 512 else 1)
    for char, style in itertools.product([0, 32, ord('a'), ord('z'), 4660], [0, 1, 8, 4096, 20481, 65536]):
        proc(17, char, style=style)
    for x, y, style in itertools.product([-2, 0, 1, 5, 10, 15, 40, 75, 150], [-2, 0, 2, 5, 14, 16, 28, 50], [0, 1, 8, 4097, 20481, 512]):
        proc(1, 0, x & 65535 | (y & 65535) << 16, style=style, n=7, visible=6, cols=2 if style & 512 else 1)
    for message, flags in itertools.product([16, 17], [17, 33, 65, 81, 161]):
        proc(message, 28 if message == 16 else 32, style=20481, n=3, node_flags=flags)
    assert set(counts) == {'native_gui_listbox_proc'}
    return {'status': 'WIP_PROC_ONLY_NOT_COMPLETE21', 'scroll_component_bindings': scroll_bindings, 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'scope': 'Controlled malloc/free/caption-free/default-font/GetClientRect/InvalidateRect receivers; actual original/C helper bodies, actual strcmp and integer C providers. Valid distinct state/node objects and allocated pool extents; malformed nonobjects not claimed.'}

def failure(out, label, values):
    (out / 'first-difference.json').write_text(json.dumps({'label': label, 'results': values}, indent=2) + '\n')
    return label

NATIVE_BACKENDS = {'native_gui_backend_BasicFillBox': 33673882, 'native_gui_backend_BasicPutSubImage': 33697360, 'native_gui_backend_BasicTextOutLen': 33715572}
