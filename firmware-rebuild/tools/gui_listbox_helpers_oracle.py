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

    def one(short, args, fields=None, nodes=(), position=0, malloc=ALLOC, fontheight=12, client=(0, 0, 159, 239), control_style=0, boundary=0, icon=ICON, needle=b'abc'):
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
            if short == 'find':
                r.write(FONT, needle + bytes(1))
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
            handlers = remap_receivers(handlers, scroll_bindings[i])
            if i:
                for name0, at in lookup[0].items():
                    if name0 in lookup[i] and lookup[i][name0] != at and (at not in handlers):
                        handlers[at] = reject
            value, events = g.run(lookup[i][name], [a & 4294967295 for a in args], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex()})
        label = short + '-' + str(len(records))
        assert results[0] == results[1] == results[2], failure(out, label, results)
        records.append({'function': name, 'label': label, 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts[name] += 1
        if len(records) % 100 == 0:
            print('Listbox helper strict', len(records), flush=True)

    def chain(n, at=ITEMS):
        return [(at + j * 20, bytes([97 + j]), j & 1, at + (j + 1) * 20 if j + 1 < n else 0) for j in range(n)]
    for capacity in [1, 2, 8, 17]:
        for success in [0, 1]:
            one('pool_init', [STATE, capacity], malloc=ALLOC if success else 0)
    for n in [0, 1, 3]:
        one('content_destroy', [STATE], {48: ITEMS if n else 0}, chain(n))
        one('content_destroy', [STATE], {48: POOL if n else 0}, chain(n, POOL))
        for capacity in [1, 2, 8]:
            one('content_reset', [STATE], {48: ITEMS if n else 0, 52: capacity, 60: POOL + (capacity - 1) * 20}, chain(n))
    for free in [0, POOL, POOL + 20]:
        for success in [0, 1]:
            one('item_allocate', [STATE], {64: free}, chain(3, POOL), malloc=ALLOC if success else 0)
    for item in [POOL - 20, POOL, POOL + 20, POOL + 7 * 20, POOL + 8 * 20]:
        one('item_release', [STATE, item], nodes=chain(8, POOL))
    for n, style, position in itertools.product([0, 1, 3], [0, 2, 8, 4294967295], [-1, 0, 1, 2, 10]):
        nodes = chain(n) + [(ALLOC, b'b', 119, 0)]
        one('item_insert', [style, STATE, ALLOC, position], {4: n, 48: ITEMS if n else 0}, nodes)
    for n, position in itertools.product([0, 1, 3, 5], [-10, -1, 0, 1, 2, 10]):
        one('item_remove', [STATE, POSITION], {4: n, 48: ITEMS if n else 0}, chain(n), position=position)
    for n, index in itertools.product([0, 1, 3, 5], [-1, 0, 1, 2, 10]):
        one('item_at', [STATE, index], {4: n, 48: ITEMS if n else 0}, chain(n))
    for n in [0, 1, 3]:
        for style in [0, 8, 4294967295]:
            for old in [-1, 0, max(0, n - 1)]:
                for index in range(max(1, n)):
                    one('select', [style, STATE, index], {4: n, 16: old, 48: ITEMS if n else 0}, chain(n))
    for style, n, height, client in itertools.product([0, 512, 4096, 8192, 12288, 4608, 8704, 12800], [0, 3], [0, 1, 12, 16, 32], [(0, 0, 159, 239), (3, 7, 40, 80), (-3, -7, 0, 1)]):
        one('metrics', [STATE, style, 0, 0, *client], {48: ITEMS if n else 0}, chain(n), fontheight=height)
    for style, first, last, cols in itertools.product([0, 512], [-1, 0, 1, 3, 10], [-1, 0, 1, 10], [1, 2, 3]):
        one('item_rect', [STATE, first, last, RECT, style], {8: 3, 24: cols})
    for index, erase in itertools.product([-1, 0, 2, 3, 4, 6, 7, 8, 10], [0, 1, 4294967295]):
        one('invalidate_item', [4660, STATE, index, erase], {8: 3, 12: 4})
    for index, style in itertools.product([-1, 0, 2, 3, 4, 6, 7, 8, 10], [0, 512]):
        one('invalidate_from', [4660, STATE, index, style], {8: 3, 12: 4, 24: 2})
    for n, start, needle, exact, success in itertools.product([0, 1, 4], [-1, 0, 1, 3, 10], [b'a', b'abc', b'x', b''], [0, 1], [0, 1]):
        nodes = [(ITEMS + j * 20, value, 0, ITEMS + (j + 1) * 20 if j + 1 < n else 0) for j, value in enumerate([b'abcd', b'abc', b'x', b'a'][:n])]
        one('find', [STATE, start, FONT, exact], {4: n, 48: ITEMS if n else 0}, nodes, malloc=ALLOC if success else 0, needle=needle)
    for n, top, visible in itertools.product([0, 1, 4], [-1, 0, 1, 3, 10], [-1, 0, 1, 3, 5]):
        one('max_visible_text', [STATE], {4: n, 8: top, 12: visible, 48: ITEMS if n else 0}, chain(n))
    for count, visible, top, redraw in itertools.product([0, 1, 4, 10], [0, 1, 4, 10], [0, 1, 3], [0, 1]):
        one('update_scrollbar', [4660, STATE, redraw], {4: count, 8: top, 12: visible})
    for style, old, new, top, nexttop in itertools.product([0, 1, 8, 9], [0, 1, 3], [0, 1, 3], [0, 1], [0, 1]):
        one('change_focus', [4660, new, nexttop], {4: 4, 8: top, 16: old, 48: ITEMS}, chain(4), control_style=style)
    for style, n, flags, font, boundary in itertools.product([0, 512, 4096, 8192, 12288, 4608, 8704, 12800], [0, 1, 3], [0, 1, 17, 33], [0, FONT], [0, 1, 2]):
        nodes = [(a, txt, flags, next) for a, txt, _, next in chain(n)]
        one('paint', [DC, style, STATE, 0, 0, 0, 159, 239], {4: n, 8: 0, 12: 3, 24: 2 if style & 512 else 1, 36: font, 48: ITEMS if n else 0, 68: boundary}, nodes, boundary=boundary)
    assert set(counts) == set(FAMILY_HELPERS)
    return {'status': 'WIP_18_HELPERS_ONLY_NOT_COMPLETE21', 'scroll_component_bindings': scroll_bindings, 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'scope': 'Controlled malloc/free/caption-free/default-font/GetClientRect/InvalidateRect receivers; actual original/C helper bodies, actual strcmp and integer C providers. Valid distinct state/node objects and allocated pool extents; malformed nonobjects not claimed.'}

def failure(out, label, values):
    (out / 'first-difference.json').write_text(json.dumps({'label': label, 'results': values}, indent=2) + '\n')
    return label

NATIVE_BACKENDS = {'native_gui_backend_BasicFillBox': 33673882, 'native_gui_backend_BasicPutSubImage': 33697360, 'native_gui_backend_BasicTextOutLen': 33715572}
FAMILY_HELPERS = ('native_gui_listbox_pool_init', 'native_gui_listbox_content_destroy', 'native_gui_listbox_content_reset', 'native_gui_listbox_item_allocate', 'native_gui_listbox_item_release', 'native_gui_listbox_item_insert', 'native_gui_listbox_item_remove', 'native_gui_listbox_item_at', 'native_gui_listbox_select', 'native_gui_listbox_metrics', 'native_gui_listbox_item_rect', 'native_gui_listbox_invalidate_item', 'native_gui_listbox_invalidate_from', 'native_gui_listbox_find', 'native_gui_listbox_max_visible_text', 'native_gui_listbox_paint', 'native_gui_listbox_update_scrollbar', 'native_gui_listbox_change_focus')
