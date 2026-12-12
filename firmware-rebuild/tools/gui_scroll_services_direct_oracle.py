"""Original scrollbar frozen scenarios; caller supplies three guests and lookup."""
import json, struct, itertools, hashlib, gzip, collections, random
from test_c_recovery import STACK
BASE = 40566784
SIZE = 16384
WIN = BASE + 256
INFO = BASE + 2048
OUT = BASE + 2304
w = lambda x: struct.pack('<I', x & 4294967295)
words = lambda *xs: b''.join((w(x) for x in xs))
sha = lambda x: hashlib.sha256(x).hexdigest()

def exercise(gs, lookup, out):
    records = []
    counts = collections.Counter()
    rng = random.Random(3001)

    def one(short, args, style=786432, state=(0, 20, 3, 4, 2, 7, 0), info=(28, 7, -2, 30, 5, 6, 0), info_at=INFO, mutation=False, metrics=(3, 4)):
        name = 'native_gui_' + short
        results = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(BASE, bytes([165]) * SIZE)
            r.write(WIN, words(1114113, 10, 20, 160, 240, 12, 22, 148, 228, style) + bytes(184))
            for offset in [128, 156]:
                r.write(WIN + offset, words(*state[:6]) + bytes([state[6] & 255, 165, 90, 17]))
            r.write(info_at, words(*info))
            metric_count = 0

            def rectangle(horizontal):

                def handler(r, v):
                    result = [10, 218, 150, 228] if horizontal else [138, 20, 148, 220]
                    r.write(v[7], words(*result))
                    return (1, {'kind': 'HScrollRect' if horizontal else 'VScrollRect', 'window': v[6], 'output': result})
                return handler

            def thumb(r, v):
                return (0, {'kind': 'UpdateThumb', 'window': v[6], 'horizontal': v[7], 'rectangle': r.read(v[8], 16).hex()})

            def metric(r, v):
                nonlocal metric_count
                answer = metrics[metric_count % len(metrics)]
                metric_count += 1
                return (answer, {'kind': 'Metric', 'index': v[6], 'return': answer})

            def send(r, v):
                window, message, wp, lp = v[6:10]
                event = {'kind': 'SendMessage', 'window': window, 'message': message, 'wp': wp, 'lp': lp}
                if lp and message in [178, 253]:
                    assert STACK - 2048 <= lp < STACK
                    event['lp'] = 'owned-stack-rectangle' if message == 178 else 'owned-stack-offsets'
                    event['data'] = r.read(lp, 16 if message == 178 else 8).hex()
                if mutation and message == 34:
                    r.write(WIN + 20, words(14, 25, 145, 210))
                    event['client_mutation'] = [14, 25, 145, 210]
                return (305419896, event)

            def update(r, v):
                if mutation:
                    r.write(WIN + 20, words(16, 28, 140, 205))
                return (1, {'kind': 'UpdateClientState', 'window': v[6], 'mutates_client': mutation})

            def caret(label):

                def invoke(r, v):
                    return (1, {'kind': label, 'window': v[6]})
                return invoke

            def reject(r, v):
                raise AssertionError(('old scroll provider', hex(v[16])))
            handlers = {lookup[i]['native_gui_geometry_HScrollRect']: rectangle(True), lookup[i]['native_gui_geometry_VScrollRect']: rectangle(False), lookup[i]['native_gui_geometry_UpdateThumb']: thumb, lookup[i]['native_gui_SendMessage']: send, lookup[i]['native_gui_update_client_state']: update, 33750508: metric, 33722800: caret('HideCaret'), 33723260: caret('ShowCaret')}

            def invalidate(r, v):
                return (0, {'kind': 'InvalidateRect', 'window': v[6], 'rectangle': r.read(v[7], 16).hex(), 'erase': v[8]})
            handlers[lookup[i]['native_gui_InvalidateRect']] = invalidate
            if i:
                for guard_name in FAMILY_FUNCTIONS:
                    handlers[lookup[0][guard_name]] = reject
            (out / 'active-case.json').write_text(json.dumps({'sequence': len(records), 'function': name, 'implementation': i, 'args': args, 'style': hex(style), 'state': state, 'info': info, 'info_at': hex(info_at)}) + '\n')
            result, events = g.run(lookup[i][name], [x & 4294967295 for x in args], handlers=handlers)
            results.append({'return': result, 'events': events, 'arena': r.read(BASE, SIZE).hex()})
        if any((x != results[0] for x in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'sequence': len(records), 'args': args, 'results': results}, indent=2) + '\n')
            raise AssertionError((name, len(records)))
        records.append({'function': name, 'label': short + '-' + str(len(records)), 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
        counts[name] += 1
        if len(records) % 200 == 0:
            print('Scroll10 strict', len(records), flush=True)
    for bar, style in itertools.product([-1, 0, 1, 2, 3], [0, 262144, 524288, 786432]):
        one('scroll_select', [WIN, bar], style=style)
        for short, args in [('EnableScrollBar', [WIN, bar, 1]), ('GetScrollPos', [WIN, bar, OUT]), ('GetScrollRange', [WIN, bar, OUT, OUT + 4]), ('SetScrollPos', [WIN, bar, 5]), ('SetScrollRange', [WIN, bar, 0, 20]), ('SetScrollInfo', [WIN, bar, INFO, 1]), ('GetScrollInfo', [WIN, bar, INFO]), ('ShowScrollBar', [WIN, bar, 1])]:
            one(short, args, style=style)
    for dx, dy in itertools.product([0, 1, -1, 2147483647, -2147483648], [0, 2, -2]):
        one('ScrollWindow', [WIN, dx, dy])
    for short, bar, value, flags in itertools.product(['EnableScrollBar', 'ShowScrollBar'], [1, 2], [0, 1, 2, 4294967295], [0, 1, 2, 3, 165, 255]):
        one(short, [WIN, bar, value], state=(0, 20, 3, 4, 2, 7, flags), mutation=True)
    for bar, minimum, maximum, position, page, new in itertools.product([1, 2], [-5, 0], [0, 5], [0, 5], [-1, 0, 1, 2, 10], [-10, 0, 7, 50]):
        one('SetScrollPos', [WIN, bar, new], state=(minimum, maximum, position, page, 2, 7, 0))
    for bar, a, b, page in itertools.product([1, 2], [-5, 0, 10], [0, 5, 10], [-1, 0, 1, 2, 10]):
        one('SetScrollRange', [WIN, bar, a, b], state=(0, 20, 12, page, 2, 7, 0))
    for bar, mask, redraw in itertools.product([1, 2], range(32), [0, 1]):
        one('SetScrollInfo', [WIN, bar, INFO, redraw], info=(3735928559, mask, 12, -5, 4294967295, 30, 305419896))
    for bar, mask in itertools.product([1, 2], range(32)):
        one('GetScrollInfo', [WIN, bar, INFO], info=(3735928559, mask, 12, -5, 4294967295, 30, 305419896))
    for _ in range(128):
        vals = [rng.getrandbits(32) for _ in range(8)]
        signed = lambda x: x - (1 << 32) if x >> 31 else x
        one('SetScrollRange', [WIN, 1, signed(vals[0]), signed(vals[1])], state=tuple((signed(x) for x in vals[2:8])) + (vals[0] & 255,))
    for bar in [1, 2]:
        addr = WIN + (156 if bar == 1 else 128)
        for a, b in itertools.product([0, 4, 8, 12], [0, 4, 8, 12]):
            one('GetScrollRange', [WIN, bar, addr + a, addr + b])
        for offset in [-16, -12, -8, -4, 0, 4, 8, 12, 16, 20]:
            one('SetScrollInfo', [WIN, bar, addr + offset, 0], info_at=addr + offset, info=(28, 7, -3, 9, 2, 4, 0))
            one('GetScrollInfo', [WIN, bar, addr + offset], info_at=addr + offset, info=(28, 7, -3, 9, 2, 4, 0))
    assert set(counts) == {'native_gui_scroll_select', 'native_gui_GetScrollPos', 'native_gui_EnableScrollBar', 'native_gui_ShowScrollBar', 'native_gui_GetScrollRange', 'native_gui_SetScrollRange', 'native_gui_SetScrollInfo', 'native_gui_GetScrollInfo', 'native_gui_ScrollWindow', 'native_gui_SetScrollPos'}
    return {'result': 'PASS', 'cases': records, 'case_count': len(records), 'per_function': dict(counts), 'scope': 'all10 real provider bodies, strict return/callee-save/SP/arena/events; geometry/thumb/owner/caret are explicit typed receivers; no case skipped or native code emulated'}

FAMILY_FUNCTIONS=('native_gui_ScrollWindow', 'native_gui_EnableScrollBar', 'native_gui_GetScrollPos', 'native_gui_GetScrollRange', 'native_gui_SetScrollPos', 'native_gui_SetScrollRange', 'native_gui_ShowScrollBar', 'native_gui_SetScrollInfo', 'native_gui_GetScrollInfo', 'native_gui_scroll_select')
