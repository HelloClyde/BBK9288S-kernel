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
    observations = []

    def one(message, wp=0, lp=0, style=0, text=b'abcdef', caret=0, start=0, flags=0, limit=-1, width=80, font=0, malloc=True, create_caret=True, focused=True, mapping=0, caption=None, correction=False, negative_capacity=False, skip_factory=False):
        results = []
        for i, g in enumerate(gs):
            if skip_factory and i == 0:
                continue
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
            if negative_capacity:

                def observe_copy(r, v):
                    return (v[6], {'kind': 'bounded-native-copy-request-not-executed', 'destination': v[6], 'source': v[7], 'count': v[8]})
                handlers[lookup[i]['native_runtime_memcpy']] = observe_copy
            if i:
                for guard_name in FAMILY_FUNCTIONS:
                    handlers[lookup[0][guard_name]] = reject
            (out / 'active-case.json').write_text(json.dumps({'sequence': len(records), 'implementation': i, 'message': hex(message), 'wp': wp, 'lp': lp, 'style': hex(style), 'text': text.hex(), 'caret': caret, 'start': start, 'flags': flags, 'width': width, 'font': font}) + '\n')
            prepare_console(r);remove_console_handlers(handlers,lookup[i])
            value, events = g.run(lookup[i]['native_gui_edit_proc'], [WIN, message, wp & 4294967295, lp & 4294967295], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'instant': r.read(36254444, 4).hex()})
            results[-1]['actual_console']=console_snapshot(r)
        if correction:
            assert results[1] == results[2] and results[0] != results[1]
            observations.append({'function': 'native_gui_edit_proc', 'label': 'safety-' + str(len(observations)), 'message': hex(message), 'results': results, 'equality_claimed': False, 'native_copy_was_bounded_observation': negative_capacity})
            return
        if skip_factory:
            assert len(results) == 2 and results[0] == results[1]
            observations.append({'function': 'native_gui_edit_proc', 'label': 'reachable-mid-DBCS-MOVECARET', 'message': hex(message), 'results': results, 'equality_claimed': False, 'native_reference': 'movecaret-native-bounded/validation.json'})
            return
        if any((x != results[0] for x in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'sequence': len(records), 'message': hex(message), 'results': results}, indent=2) + '\n')
            raise AssertionError(('edit-proc', len(records), hex(message)))
        records.append({'function': 'native_gui_edit_proc', 'label': 'message-' + hex(message) + '-' + str(len(records)), 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts['native_gui_edit_proc'] += 1
        if len(records) % 100 == 0:
            print('Edit strict', len(records), flush=True)
    for length in [3001, 4096]:
        one(96, caption=b'A' * length, correction=True)
    one(307, 4294967295, BUF, negative_capacity=True, correction=True)
    one(61658, 1, text=bytes([129, 130, 65, 131, 68, 128, 254]), width=8, skip_factory=True, font=FONT)
    return {'result': 'PASS', 'cases': records, 'per_function': dict(counts), 'input_domain_corrections': observations, 'ordinary_equal_records': 0}

FAMILY_FUNCTIONS=('native_gui_edit_font_width', 'native_gui_edit_font_height', 'native_gui_edit_client_width', 'native_gui_edit_tail_start', 'native_gui_edit_visible_bytes', 'native_gui_edit_byte_from_x', 'native_gui_edit_previous_is_second', 'native_gui_edit_is_lead', 'native_gui_edit_scroll_start', 'native_gui_edit_clear_background', 'native_gui_combobox_draw_button', 'native_gui_combobox_messages', 'native_gui_combobox_proc', 'native_gui_combobox_register', 'native_gui_combobox_unregister', 'native_gui_edit_register', 'native_gui_edit_unregister', 'native_gui_edit_proc')
