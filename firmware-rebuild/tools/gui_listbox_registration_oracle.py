"""ListBox frozen scenarios; caller supplies guests and provider mappings."""
import json, struct, hashlib
from test_c_recovery import STACK

def w(v):
    return struct.pack('<I', v & 4294967295)

def exercise(gs, lookup, out):
    records = []
    observations = []
    for tail in [0, 1, 305419896, 4294967295]:
        results = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(STACK - 4096, bytes(4096))
            r.write(STACK - 8, w(tail))
            r.write(36252100, b''.join((w(305397760 + j) for j in range(32))))

            def register(r, v):
                at = v[6]
                name, mask, style, bk, proc, extra = struct.unpack('<6I', r.read(at, 24))
                assert proc == lookup[i]['native_gui_listbox_proc']
                return (0, {'name': r.read(name, 8).hex(), 'style': style, 'background': bk, 'callback': 'native_gui_listbox_proc', 'additional': extra})
            value, events = g.run(lookup[i]['native_gui_listbox_register'], [], handlers={lookup[i]['native_gui_class_register']: register})
            assert value == 1 and len(events) == 1 and (events[0]['additional'] == (tail if i == 0 else 0))
            results.append({'return': value, 'events': events})
        assert results[1] == results[2]
        row = {'function': 'native_gui_listbox_register', 'label': f'registration-old-tail-{tail:08x}', 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()}
        if not tail:
            assert results[0] == results[1]
            records.append(row)
        else:
            assert results[0] != results[1]
            row.update(results=results, equality_claimed=False)
            observations.append(row)
    return {'result': 'PASS', 'cases': records, 'per_function': {'native_gui_listbox_register': 1}, 'input_domain_corrections': observations}
