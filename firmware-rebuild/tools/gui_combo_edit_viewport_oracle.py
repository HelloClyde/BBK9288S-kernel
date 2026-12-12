"""Combo/Edit frozen complete scenarios; caller owns guests/profile/provider lookup."""
import json, struct, itertools, hashlib, gzip, collections
BASE = 40632320
SIZE = 16384
WINDOW = BASE + 256
FONT = BASE + 2048
STATE = BASE + 4096
OTHER = BASE + 8704
TEXT = STATE + 1096
w = lambda x: struct.pack('<I', x & 4294967295)
words = lambda *ns: b''.join((w(n) for n in ns))
sha = lambda b: hashlib.sha256(b).hexdigest()

def exercise(gs, lookup, out):
    records = []
    counts = collections.Counter()

    def one(short, args, text=b'abcd', start=0, font=FONT, height=16, available=80, field12=0, boundary=0):
        name = 'native_gui_edit_' + short
        results = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(BASE, bytes([165]) * SIZE)
            r.write(WINDOW + 20, w(3))
            r.write(WINDOW + 28, w(available + 6))
            r.write(WINDOW + 112, w(STATE))
            fields = [0, 3000, len(text), field12, 0, start, 0, 0, 42, 1, 1, 2, 1, 0, 0, 0, 0, 1024]
            r.write(STATE, words(*fields))
            r.write(TEXT, text + b'\x00')
            r.write(STATE + 4096, w(font))
            r.write(FONT + 56, w(height))

            def metric(kind, value):

                def invoke(r, v):
                    return (value, {'kind': kind, 'return': value})
                return invoke

            def half(r, v):
                return (boundary & 4294967295, {'kind': 'IsHalfHz', 'text': v[6], 'offset': v[7], 'return': boundary & 4294967295})

            def reject(r, v):
                raise AssertionError(('old recovered entry', i, hex(v[16])))
            handlers = {33763510: metric('FontWidth', 5), 33763538: metric('FontHeight', 13), 33792008: half}
            if i:
                for guard_name in FAMILY_FUNCTIONS:
                    handlers[lookup[0][guard_name]] = reject
            (out / 'active-case.json').write_text(json.dumps({'sequence': len(records), 'function': name, 'implementation': i, 'args': args, 'text': text.hex(), 'height': height, 'available': available}) + '\n')
            value, events = g.run(lookup[i][name], [a & 4294967295 for a in args], handlers=handlers)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex()})
        label = short + '-' + str(len(records))
        if any((result != results[0] for result in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'args': args, 'label': label, 'text': text.hex(), 'start': start, 'font': font, 'height': height, 'available': available, 'field12': field12, 'boundary': boundary, 'results': results}, indent=2) + '\n')
            raise AssertionError(label)
        records.append({'function': name, 'label': label, 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts[name] += 1
        if len(records) % 100 == 0:
            print('Edit viewport strict', len(records), flush=True)
    for short, font, height in itertools.product(['font_width', 'font_height'], [0, FONT], [-31, -1, 0, 1, 8, 15, 16, 32]):
        one(short, [WINDOW], font=font, height=height)
    for width in [-20, 0, 1, 10, 40, 160, 2147483647]:
        one('client_width', [WINDOW], available=width)
    texts = [b'', b'abcd', bytes([129, 130, 65, 131, 68, 128, 254]), bytes([129])]
    for short, text, available, height in itertools.product(['tail_start', 'visible_bytes'], texts, [5, 20, 80], [8, 16]):
        for start in [0, len(text) // 2, len(text)]:
            one(short, [WINDOW, STATE] if short == 'tail_start' else [WINDOW], text=text, start=start, height=height, available=available)
    for text, height, x, field12 in itertools.product(texts, [8, 16], [-5, 0, 1, 3, 5, 10, 20, 80], [0, 1]):
        for start in [0, len(text) // 2, len(text)]:
            one('byte_from_x', [WINDOW, x], text=text, start=start, height=height, field12=field12)
    for text, end, available, height in itertools.product(texts, [0, 1, 3, 7], [5, 20, 80], [8, 16]):
        if end <= len(text) and (not (text == texts[2] and end == 1 and (available == 5) and (height == 16))):
            one('scroll_start', [WINDOW, STATE, end], text=text, height=height, available=available)
    for index, boundary in itertools.product([-3, 0, 1, 2, 3, 8], [-1, 0, 1, 2]):
        one('previous_is_second', [TEXT, index], boundary=boundary)
    for text in texts:
        for index in range(len(text) + 2):
            one('is_lead', [TEXT, len(text), index], text=text)
    assert set(counts) == {'native_gui_edit_tail_start', 'native_gui_edit_font_width', 'native_gui_edit_byte_from_x', 'native_gui_edit_previous_is_second', 'native_gui_edit_font_height', 'native_gui_edit_is_lead', 'native_gui_edit_client_width', 'native_gui_edit_visible_bytes', 'native_gui_edit_scroll_start'}
    return {'result': 'PASS_COMPONENT9_NOT_COMPLETE18', 'cases': records, 'per_function': dict(counts), 'case_count': len(records)}

FAMILY_FUNCTIONS=('native_gui_edit_font_width', 'native_gui_edit_font_height', 'native_gui_edit_client_width', 'native_gui_edit_tail_start', 'native_gui_edit_visible_bytes', 'native_gui_edit_byte_from_x', 'native_gui_edit_previous_is_second', 'native_gui_edit_is_lead', 'native_gui_edit_scroll_start', 'native_gui_edit_clear_background', 'native_gui_combobox_draw_button', 'native_gui_combobox_messages', 'native_gui_combobox_proc', 'native_gui_combobox_register', 'native_gui_combobox_unregister', 'native_gui_edit_register', 'native_gui_edit_unregister', 'native_gui_edit_proc')
