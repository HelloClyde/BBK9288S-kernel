"""Combo/Edit frozen complete scenarios; caller owns guests/profile/provider lookup."""
import json, struct, hashlib, collections
from test_c_recovery import STACK
w = lambda v: struct.pack('<I', v & 4294967295)

def exercise(gs, lookup, out):
    records = []
    observations = []
    counts = collections.Counter()

    def one(name, tail=0, fail=0, reply=0):
        results = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(STACK - 4096, bytes(4096))
            r.write(STACK - 8, w(tail))
            r.write(36252100, b''.join((w(305397760 + j) for j in range(32))))
            calls = 0

            def register(r, v):
                nonlocal calls
                calls += 1
                at = v[6]
                namep, mask, style, bk, proc, extra = struct.unpack('<6I', r.read(at, 24))
                subject = 'native_gui_combobox_proc' if name == 'native_gui_combobox_register' else 'native_gui_edit_proc'
                assert proc == lookup[i][subject]
                return (4294967295 if calls == fail else 0, {'name': r.read(namep, 16).split(b'\x00')[0].hex(), 'mask': mask, 'style': style, 'background': bk, 'callback': subject, 'additional': extra})

            def unregister(r, v):
                return (reply, {'kind': 'unregister', 'name': r.read(v[6], 16).split(b'\x00')[0].hex()})
            value, events = g.run(lookup[i][name], [], handlers={lookup[i]['native_gui_class_register']: register, lookup[i]['native_gui_UnregisterWindowClass']: unregister})
            results.append({'return': value, 'events': events})
        assert results[1] == results[2]
        row = {'function': name, 'label': f'{name}-tail-{tail:x}-fail-{fail}-reply-{reply:x}', 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()}
        if tail:
            assert results[0] != results[1]
            row.update(results=results, equality_claimed=False)
            observations.append(row)
        else:
            assert results[0] == results[1]
            records.append(row)
            counts[name] += 1
    for name in ['native_gui_combobox_register', 'native_gui_edit_register']:
        for fail in range(3):
            one(name, fail=fail)
        for tail in [1, 305419896, 4294967295]:
            one(name, tail=tail)
    for reply in [0, 1, 4294967295]:
        one('native_gui_combobox_unregister', reply=reply)
    one('native_gui_edit_unregister')
    return {'result': 'PASS', 'cases': records, 'case_count': len(records), 'per_function': dict(counts), 'input_domain_corrections': observations}

FAMILY_FUNCTIONS=('native_gui_edit_font_width', 'native_gui_edit_font_height', 'native_gui_edit_client_width', 'native_gui_edit_tail_start', 'native_gui_edit_visible_bytes', 'native_gui_edit_byte_from_x', 'native_gui_edit_previous_is_second', 'native_gui_edit_is_lead', 'native_gui_edit_scroll_start', 'native_gui_edit_clear_background', 'native_gui_combobox_draw_button', 'native_gui_combobox_messages', 'native_gui_combobox_proc', 'native_gui_combobox_register', 'native_gui_combobox_unregister', 'native_gui_edit_register', 'native_gui_edit_unregister', 'native_gui_edit_proc')
