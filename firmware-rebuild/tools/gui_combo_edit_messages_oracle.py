"""Combo/Edit frozen complete scenarios; caller owns guests/profile/provider lookup."""
import json, struct, itertools, hashlib, gzip, collections
from test_c_recovery import STACK
from console_state import prepare as prepare_console,snapshot as console_snapshot,remove_console_handlers
BASE = 40697856
SIZE = 65536
WIN = BASE + 256
PARENT = BASE + 1024
STATE = BASE + 4096
DC = BASE + 12288
ALLOC = BASE + 16384
BUF = BASE + 24576
FONT = BASE + 32768
w = lambda x: struct.pack('<I', x & 4294967295)
words = lambda *xs: b''.join((w(x) for x in xs))
sha = lambda x: hashlib.sha256(x).hexdigest()

def exercise(gs, lookup, out):
    records = []
    counts = collections.Counter()

    def one(message, wp=0, lp=0, style=0, text=b'abcdef', caret=0, start=0, flags=0, limit=-1, width=80, font=0, malloc=True, create_caret=True, focused=True, mapping=0, caption=None):
        results = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(BASE, bytes([165]) * SIZE)
            for at in [WIN, PARENT]:
                r.write(at, bytes(240))
                r.write(at, w(1179649))
                r.write(at + 188, w(PARENT))
                r.write(at + 184, w(PARENT))
                r.write(at + 36, w(134217728))
                r.write(at + 20, words(0, 0, width, 24))
            r.write(WIN + 36, w(style))
            r.write(WIN + 112, w(STATE))
            r.write(WIN + 120, w(BUF))
            r.write(WIN + 124, w(12))
            r.write(STATE, words(flags, 3000, len(text), caret, caret - start, start, 0, 0, 42, 1, 1, 2, 1, limit, 0, 0, 0, 1024))
            r.write(STATE + 72, b'\x00')
            r.write(STATE + 1096, text)
            r.write(STATE + 4096, w(font))
            r.write(FONT + 56, w(16))
            r.write(BUF, (text if caption is None else caption) + b'\x00' + bytes(32))
            r.write(DC, bytes(200))
            r.write(DC + 64, words(3, 4))
            r.write(DC + 112, words(mapping, 2, 3, 100, 100, 0, 0, 100, 100))
            r.write(36252100, words(*[256 + j * 17 for j in range(32)]))
            r.write(36254444, w(0))

            def direct(kind, n, value=0):

                def handler(r, v):
                    args = list(v[6:6 + min(n, 4)])
                    if n > 4:
                        args += list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, 4 * (n - 4))))
                    return (value, {'kind': kind, 'args': args})
                return handler

            def rectangle(r, v):
                r.write(v[7], words(0, 0, width, 24))
                return (1, {'kind': 'GetClientRect', 'window': v[6]})

            def invalid(r, v):
                return (0, {'kind': 'InvalidateRect', 'window': v[6], 'erase': v[8], 'rectangle': r.read(v[7], 16).hex() if v[7] else None})

            def allocation(r, v):
                return (ALLOC if malloc else 0, {'kind': 'malloc', 'size': v[6], 'return': ALLOC if malloc else 0})

            def clip(r, v):
                return (0, {'kind': 'ClipRectIntersect', 'dc': v[6], 'rectangle': r.read(v[7], 16).hex()})

            def textout(r, v):
                n = struct.unpack('<I', r.read(v[18] + 4, 4))[0]
                b = r.read(v[9], 256).split(b'\x00')[0]
                return (len(b), {'kind': 'TextOutLen', 'args': list(v[6:9]), 'text': b.hex(), 'length': n})

            def printf(r, v):
                return (0, {'kind': 'printf', 'format': struct.unpack('<I', r.read(v[18] + 4, 4))[0]})

            def reject(r, v):
                raise AssertionError(('old restored body', i, hex(v[16])))
            handlers = {lookup[i]['native_gui_internal_ControlByKind']: direct('ControlByKind', 1, WIN), lookup[i]['native_gui_DefaultControlProc']: direct('DefaultControlProc', 4, 4660), lookup[i]['native_gui_GetClientRect']: rectangle, lookup[i]['native_runtime_malloc']: allocation, lookup[i]['native_runtime_free']: direct('free', 1), lookup[i]['native_gui_GetDC']: direct('GetDC', 1, DC), lookup[i]['native_gui_GetClientDC']: direct('GetClientDC', 1, DC), lookup[i]['native_gui_ReleaseDC']: direct('ReleaseDC', 1), lookup[i]['native_gui_BeginPaint']: direct('BeginPaint', 1, DC), lookup[i]['native_gui_EndPaint']: direct('EndPaint', 2), lookup[i]['native_gui_GetFocus']: direct('GetFocus', 0, WIN if focused else 0), lookup[i]['native_gui_GetParent']: direct('GetParent', 1, PARENT), lookup[i]['native_gui_SendNotifyMessage']: direct('SendNotifyMessage', 4), lookup[i]['native_gui_InvalidateRect']: invalid, lookup[i]['native_gui_PostMessage']: direct('PostMessage', 4, 1), lookup[i]['native_gui_SelectFont']: direct('SelectFont', 2), lookup[i]['native_gui_SetBrushColor']: direct('SetBrushColor', 2), lookup[i]['native_gui_SetBkColor']: direct('SetBkColor', 2), lookup[i]['native_gui_SetBkMode']: direct('SetBkMode', 2), lookup[i]['native_gui_SetTextColor']: direct('SetTextColor', 2), 33750508: direct('Metric', 1, 2), 33763510: direct('FontWidth', 0, 8), 33763538: direct('FontHeight', 0, 16), 34169458: printf, 33683810: clip, 33715572: textout, 33673882: direct('FillBox', 5), 33679960: direct('DrawHVDotLine', 5)}
            for address, n, label, value in [(33722340, 4, 'CreateCaret', int(create_caret)), (33723756, 3, 'ChangeCaretSize', 1), (33722630, 1, 'ActiveCaret', 1), (33722662, 1, 'DestroyCaret', 1), (33722800, 1, 'HideCaret', 1), (33723260, 1, 'ShowCaret', 1), (33723392, 3, 'SetCaretPos', 1), (33722752, 2, 'SetCaretBlinkTime', 1)]:
                handlers[address] = direct(label, n, value)
            # This component oracle supplies opaque DC handles. Preserve only
            # its existing TextOutLen/FillBox boundaries at the exact provider.
            # Dedicated Font143/Fill429 pixel oracles execute those full bodies.
            from basic_renderer_components import CONTRACTS,renderer_component_endpoint
            for factory in CONTRACTS:
                if factory not in handlers:continue
                endpoint=renderer_component_endpoint(lookup[i],i,factory)
                if endpoint!=factory:
                    handlers[endpoint]=handlers.pop(factory)
                    handlers[factory]=reject
            if i:
                for guard_name in FAMILY_FUNCTIONS:
                    handlers[lookup[0][guard_name]] = reject
            (out / 'active-case.json').write_text(json.dumps({'sequence': len(records), 'implementation': i, 'message': hex(message), 'wp': wp, 'lp': lp, 'style': hex(style), 'text': text.hex(), 'caret': caret, 'start': start, 'flags': flags, 'width': width, 'font': font}) + '\n')
            prepare_console(r);remove_console_handlers(handlers,lookup[i])
            value, events = g.run(lookup[i]['native_gui_edit_proc'], [WIN, message, wp & 4294967295, lp & 4294967295], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'instant': r.read(36254444, 4).hex()})
            results[-1]['actual_console']=console_snapshot(r)
        if any((x != results[0] for x in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'sequence': len(records), 'message': hex(message), 'results': results}, indent=2) + '\n')
            raise AssertionError(('edit-proc', len(records), hex(message)))
        records.append({'function': 'native_gui_edit_proc', 'label': 'message-' + hex(message) + '-' + str(len(records)), 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts['native_gui_edit_proc'] += 1
        if len(records) % 100 == 0:
            print('Edit strict', len(records), flush=True)
    for style, malloc, cc, mapmode, caption in itertools.product([0, 2048, 4194304], [False, True], [False, True], [0, 1], [b'', b'abc', bytes([129, 130, 65])]):
        one(96, style=style, malloc=malloc, create_caret=cc, mapping=mapmode, caption=caption)
    for message, style, flags in itertools.product([100, 48, 49, 290, 178, 57005], [0, 2048, 786432], [0, 1, 8, 9]):
        one(message, style=style, flags=flags)
    for style, wp in itertools.product([0, 67108864, 2048], [0, 1, 4294967295]):
        one(309, wp, style=style)
    for style, font in itertools.product([0, 2048], [0, FONT]):
        one(305, 0, font, style=style)
        one(304, style=style, font=font)
    for message, wp, style in itertools.product([61647, 61637, 61644], [0, 1, 10, 3000, 3001, 4294967295], [0, 32, 2048]):
        one(message, wp, style=style)
    one(61650, lp=BUF)
    one(61660, caret=3)
    one(306)
    for wp in [0, 1, 5, 6, 7, 100]:
        one(307, wp, BUF)
    for limit, text in itertools.product([-1, 0, 3, 6], [b'', b'abc', b'abcdefgh']):
        one(308, 0, BUF, limit=limit, text=text)
    for style, font, flags, malloc, focused, text, width in itertools.product([0, 134217728, 201326624], [0, FONT], [0], [False, True], [False, True], [b'', b'abcdef', b'\x81\x82AB'], [20, 80]):
        one(177, style=style, font=font, flags=flags, malloc=malloc, focused=focused, text=text, width=width)
    for style, text, caret, start, key in itertools.product([0, 2048], [b'abcdef', b'\x81\x82AB\x83\x84'], [0, 2, 4, 6], [0], [28, 14, 111, 110, 102, 107, 105, 106, 1]):
        one(16, key, style=style, text=text, caret=caret, start=start, width=30)
    for style, flags, text, caret, code, limit in itertools.product([0, 2048], [0, 8], [b'abcdef', b'\x81\x82AB\x83\x84'], [0, 2, 6], [0, 7, 27, 65, 128, 33409], [-1, 6]):
        one(17, code, style=style, flags=flags, text=text, caret=caret, limit=limit, width=30)
    for wp, width, style, text in itertools.product([0, 1, 2, 3, 6, 20], [30, 80], [0, 2048], [b'abcdef', b'\x81\x82AB\x83\x84']):
        if width == 30 and text[0] > 128 and (wp in [1, 3]):
            continue
        one(61658, wp, style=style, text=text, width=width)
    for x, style in itertools.product([0, 1, 7, 8, 15, 79, 65535], [0, 2048]):
        one(1, 0, x, style=style, caret=2)
        one(3, style=style)
    return {'result': 'PASS', 'case_count': len(records), 'per_function': dict(counts), 'cases': records, 'scope': 'Original/linked/alternate EditProc real algorithm; typed external GUI/GDI/caret fixtures, whole scratch arena/event/return equality. Constructor captions <=3000 and nonnegative GETTEXT; DBCS nonfinite scan separately observed.'}

FAMILY_FUNCTIONS=('native_gui_edit_font_width', 'native_gui_edit_font_height', 'native_gui_edit_client_width', 'native_gui_edit_tail_start', 'native_gui_edit_visible_bytes', 'native_gui_edit_byte_from_x', 'native_gui_edit_previous_is_second', 'native_gui_edit_is_lead', 'native_gui_edit_scroll_start', 'native_gui_edit_clear_background', 'native_gui_combobox_draw_button', 'native_gui_combobox_messages', 'native_gui_combobox_proc', 'native_gui_combobox_register', 'native_gui_combobox_unregister', 'native_gui_edit_register', 'native_gui_edit_unregister', 'native_gui_edit_proc')
