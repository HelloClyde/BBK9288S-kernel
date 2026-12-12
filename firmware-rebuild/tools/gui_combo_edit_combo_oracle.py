"""Combo/Edit frozen complete scenarios; caller owns guests/profile/provider lookup."""
import json, struct, itertools, hashlib, gzip, collections
from test_c_recovery import STACK
from console_state import prepare as prepare_console,snapshot as console_snapshot,remove_console_handlers
BASE = 40697856
SIZE = 32768
WIN = BASE + 256
EDIT = BASE + 1024
LIST = BASE + 1792
PARENT = BASE + 2560
STATE = BASE + 4096
DC = BASE + 8192
ALLOC = BASE + 10240
BUF = BASE + 12288
RECT = BASE + 13312
FONT = BASE + 14336
ESTATE = BASE + 16384
w = lambda x: struct.pack('<I', x & 4294967295)
words = lambda *xs: b''.join((w(x) for x in xs))
sha = lambda x: hashlib.sha256(x).hexdigest()

def exercise(gs, lookup, out):
    records = []
    counts = collections.Counter()

    def one(short, args, style=0, flags=0, selected=1, length=3, reply=0, malloc=True, extra=0, client=(2, 3, 150, 25), bottom=239, text=b'abc', font=0, clip=False):
        name = 'native_gui_' + short
        results = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(BASE, bytes([165]) * SIZE)
            for at in [WIN, EDIT, LIST, PARENT]:
                r.write(at, bytes(240))
                r.write(at, w(1114113 if at == PARENT else 1179649))
                r.write(at + 188, w(PARENT))
                r.write(at + 184, w(PARENT))
            r.write(WIN + 36, w(style))
            r.write(WIN + 108, w(extra))
            r.write(WIN + 112, w(ESTATE if short == 'edit_clear_background' else STATE))
            r.write(WIN + 124, struct.pack('<H', 12))
            r.write(WIN + 20, words(*client))
            r.write(STATE, words(flags, 0, 0, EDIT, LIST, FONT, 120, 3, 150, 19, 2, 20, 150, 80, 0, 7))
            r.write(ESTATE, words(0, 3000, 3, 0, 0, 0, 0, 0, 42, 1, 1, 2, 1, 0, 0, 0, 0, 1024))
            r.write(ESTATE + 4096, w(font))
            r.write(FONT + 56, w(16))
            r.write(BUF, text + b'\x00' + bytes(32))
            r.write(RECT, words(1, 2, 30, 40))
            r.write(36252100, words(*[256 + j * 17 for j in range(32)]))
            r.write(36250908, w(17476))
            r.write(36253988, w(bottom))
            r.write(36078192, w(305419896))

            def direct(kind, n, value=0):

                def handler(r, v):
                    values = list(v[6:6 + min(n, 4)])
                    if n > 4:
                        values += list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, 4 * (n - 4))))
                    return (value, {'kind': kind, 'args': values})
                return handler

            def control(r, v):
                return (v[6], {'kind': 'ControlByKind', 'window': v[6]})

            def rectangle(r, v):
                r.write(v[7], words(*client))
                return (1, {'kind': 'GetClientRect', 'window': v[6], 'rect': list(client)})

            def allocation(r, v):
                return (ALLOC if malloc else 0, {'kind': 'malloc', 'size': v[6], 'return': ALLOC if malloc else 0})

            def metric(r, v):
                return ({6: 12, 7: 12}.get(v[6], 5), {'kind': 'Metric', 'index': v[6]})

            def screen(r, v):
                x, y = (struct.unpack('<i', r.read(v[7], 4))[0], struct.unpack('<i', r.read(v[8], 4))[0])
                r.write(v[7], w(x + 100))
                r.write(v[8], w(y + 20))
                return (0, {'kind': 'ClientToScreen', 'window': v[6], 'input': [x, y], 'output': [x + 100, y + 20]})
            creates = 0

            def create(r, v):
                nonlocal creates
                creates += 1
                values = list(v[6:10]) + list(struct.unpack('<7I', r.read(v[18] + 4, 28)))
                return (EDIT if creates == 1 else LIST, {'kind': 'CreateWindowEx', 'args': values, 'return': EDIT if creates == 1 else LIST})

            def send(r, v):
                window, message, wp, lp = v[6:10]
                event = {'kind': 'SendMessage', 'args': [window, message, wp, lp]}
                value = reply
                if window == LIST:
                    if message in [61832, 61839, 61858]:
                        value = selected & 4294967295
                    elif message == 61834:
                        value = length & 4294967295
                    elif message == 61833:
                        r.write(lp, text + b'\x00')
                    if message == 61839 and (not BASE <= lp < BASE + SIZE):
                        assert STACK - 4096 <= lp < STACK
                        event['args'][3] = 'stack-text'
                        event['text'] = r.read(lp, 20).hex()
                if window == EDIT and message == 307 and (wp == 20):
                    r.write(lp, (text + b'\x00' + bytes(20))[:20])
                    event['args'][3] = 'stack-text'
                    event['text'] = (text + b'\x00' + bytes(20))[:20].hex()
                    value = len(text)
                return (value & 4294967295, event)

            def clip_rect(r, v):
                return (0, {'kind': 'SelectClipRect', 'dc': v[6], 'rect': r.read(v[7], 16).hex()})

            def fprintf(r, v):
                fmt = struct.unpack('<I', r.read(v[18] + 4, 4))[0]
                assert fmt == 34182380
                return (0, {'kind': 'fprintf-native-two-fixed', 'stream': v[6], 'format': fmt})

            def reject(r, v):
                raise AssertionError(('old new-family body', i, hex(v[16])))
            handlers = {lookup[i]['native_gui_internal_ControlByKind']: control, lookup[i]['native_gui_GetClientRect']: rectangle, lookup[i]['native_runtime_malloc']: allocation, lookup[i]['native_runtime_free']: direct('free', 1), lookup[i]['native_gui_SendMessage']: send, lookup[i]['native_gui_DefaultControlProc']: direct('DefaultControlProc', 4, 4660), lookup[i]['native_gui_CreateWindowEx']: create, lookup[i]['native_gui_ClientToScreen']: screen, lookup[i]['native_gui_EnableWindow']: direct('EnableWindow', 2, 1), lookup[i]['native_gui_ShowWindow']: direct('ShowWindow', 2, 1), lookup[i]['native_gui_SetWindowBkColor']: direct('SetWindowBkColor', 2, 30583), lookup[i]['native_gui_InvalidateRect']: direct('InvalidateRect', 3), lookup[i]['native_gui_DestroyAllControls']: direct('DestroyAllControls', 1), lookup[i]['native_gui_GetParent']: direct('GetParent', 1, PARENT), lookup[i]['native_gui_SendNotifyMessage']: direct('SendNotifyMessage', 4), lookup[i]['native_gui_BeginPaint']: direct('BeginPaint', 1, DC), lookup[i]['native_gui_EndPaint']: direct('EndPaint', 2), lookup[i]['native_gui_GetClientDC']: direct('GetClientDC', 1, DC), lookup[i]['native_gui_ReleaseDC']: direct('ReleaseDC', 1), 33754450: direct('GetAdditionalData2', 1, ESTATE), 33750508: metric, 34169482: fprintf, 33696828: direct('PutImageArea', 6), 33673882: direct('FillBox', 5), 33679960: direct('DrawHVDotLine', 5), 33683810: clip_rect, 33763510: direct('FontWidth', 0, 8), 33763538: direct('FontHeight', 0, 16)}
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
            (out / 'active-case.json').write_text(json.dumps({'function': name, 'sequence': len(records), 'implementation': i, 'args': args, 'style': style, 'flags': flags, 'selected': selected, 'length': length, 'reply': reply, 'malloc': malloc}) + '\n')
            prepare_console(r);remove_console_handlers(handlers,lookup[i])
            value, events = g.run(lookup[i][name], [x & 4294967295 for x in args], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'globals': r.read(36250908, 4).hex()})
            results[-1]['actual_console']=console_snapshot(r)
        if any((v != results[0] for v in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'sequence': len(records), 'args': args, 'style': style, 'flags': flags, 'selected': selected, 'length': length, 'reply': reply, 'malloc': malloc, 'results': results}, indent=2) + '\n')
            raise AssertionError((short, len(records)))
        records.append({'function': name, 'label': short + '-' + str(len(records)), 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts[name] += 1
        if len(records) % 100 == 0:
            print('Composite partial strict', len(records), flush=True)
    for message in [*range(61760, 61795), 306, 307, 308, 57005]:
        for selected, length, malloc in itertools.product([-1, 1], [0, 3], [False, True]):
            one('combobox_messages', [WIN, message, 2, BUF], selected=selected, length=length, malloc=malloc)
    for flags, dc in itertools.product([0, 1, 32, 65535], [0, DC]):
        one('combobox_draw_button', [WIN, dc], flags=flags)
    for style, dc, clip, font in itertools.product([0, 4096, 67108864, 67112960], [0, DC], [0, RECT], [0, FONT]):
        one('edit_clear_background', [WIN, style, dc, clip], style=style, font=font)
    for style, extra, bottom, malloc in itertools.product([0, 1, 2, 3, 32768, 138444800], [0, 40], [50, 239], [False, True]):
        one('combobox_proc', [WIN, 96, 0, 0], style=style, extra=extra, bottom=bottom, malloc=malloc)
    for message in [100, 52, 48, 49, 290, 177, 57005]:
        for flags in [0, 1, 32, 65535]:
            one('combobox_proc', [WIN, message, 0, 0], flags=flags)
    for rect in [(1, 2, 30, 40), (-3, -4, 10, 20)]:
        one('combobox_proc', [WIN, 37, RECT, BUF], client=rect)
    for x, y, flags in itertools.product([0, 120, 130, 150, 151], [0, 3, 10, 19, 20], [0, 32]):
        one('combobox_proc', [WIN, 1, 0, x & 65535 | (y & 65535) << 16], flags=flags)
    for key, style, flags in itertools.product([1, 28, 103, 104, 108, 109, 119], [0, 1, 2], [0, 32]):
        one('combobox_proc', [WIN, 16, key, 0], style=style, flags=flags)
    for child, code, selected, length, malloc in itertools.product([100, 101, 102], [1, 5, 7, 768, 1281], [-1, 1], [0, 3], [False, True]):
        one('combobox_proc', [WIN, 288, child | code << 16, EDIT], selected=selected, length=length, malloc=malloc)
    return {'result': 'PASS_COMPONENT13_NOT_COMPLETE18', 'cases': records, 'per_function': dict(counts), 'case_count': len(records)}

FAMILY_FUNCTIONS=('native_gui_edit_font_width', 'native_gui_edit_font_height', 'native_gui_edit_client_width', 'native_gui_edit_tail_start', 'native_gui_edit_visible_bytes', 'native_gui_edit_byte_from_x', 'native_gui_edit_previous_is_second', 'native_gui_edit_is_lead', 'native_gui_edit_scroll_start', 'native_gui_edit_clear_background', 'native_gui_combobox_draw_button', 'native_gui_combobox_messages', 'native_gui_combobox_proc', 'native_gui_combobox_register', 'native_gui_combobox_unregister', 'native_gui_edit_register', 'native_gui_edit_unregister', 'native_gui_edit_proc')
