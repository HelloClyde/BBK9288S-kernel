"""ListBox frozen scenarios; caller supplies guests and provider mappings."""
import json, struct, hashlib, collections, gzip, itertools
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
            r.write(0, bytes([165]) * 32)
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
                actual = lookup[i].get(target, NATIVE_BACKENDS.get(target, 0))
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
            if i:
                for name0, at in lookup[0].items():
                    if name0 in lookup[i] and lookup[i][name0] != at and (at not in handlers):
                        handlers[at] = reject
            value, events = g.run(lookup[i][name], [a & 4294967295 for a in args], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'low': r.read(0, 32).hex()})
        label = short + '-' + str(sequence - 1)
        assert results[1] == results[2]
        assert results[0] != results[1]
        oldlow = bytes.fromhex(results[0]['low'])
        newlow = bytes.fromhex(results[1]['low'])
        if args[1] == 61824:
            assert oldlow[:4] == bytes(4) and newlow[:4] == bytes([165]) * 4
            assert [v['return'] for v in results] == [4294967294] * 3
        else:
            assert oldlow[8:12] == w(305419896) and newlow[8:12] == bytes([165]) * 4
            assert [v['return'] for v in results] == [0, 4294967295, 4294967295]
        records.append({'function': name, 'label': label, 'inputs': args, 'results': results, 'equality_claimed': False})
        counts[name] += 1

    def chain(n, at=ITEMS):
        return [(at + j * 20, bytes([97 + j]), j & 1, at + (j + 1) * 20 if j + 1 < n else 0) for j in range(n)]
    one('proc', [CONTROL, 61824, 0, FONT], {4: 0, 48: 0, 64: 0}, malloc=0)
    one('proc', [CONTROL, 61873, 99, 305419896], {4: 3, 48: ITEMS}, chain(3), control_style=8192)
    assert len(records) == 2
    return {'status': 'EXPLICIT_INPUT_DOMAIN_CORRECTIONS', 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'scope': 'Controlled malloc/free/caption-free/default-font/GetClientRect/InvalidateRect receivers; actual original/C helper bodies, actual strcmp and integer C providers. Valid distinct state/node objects and allocated pool extents; malformed nonobjects not claimed.'}

def failure(out, label, values):
    (out / 'first-difference.json').write_text(json.dumps({'label': label, 'results': values}, indent=2) + '\n')
    return label

NATIVE_BACKENDS = {'native_gui_backend_BasicFillBox': 33673882, 'native_gui_backend_BasicPutSubImage': 33697360, 'native_gui_backend_BasicTextOutLen': 33715572}
