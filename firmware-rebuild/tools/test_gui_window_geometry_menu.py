"""Three-way geometry differential; no NAND.

Normal scrollbar paths compare complete RAM, return values and callbacks.
Absent-scrollbar hits read uninitialized local rectangles in the factory;
the C implementation deterministically rejects these requests. All such
observations are retained separately and never counted as equality cases.
"""
from pathlib import Path
import collections, hashlib, json, random, struct
from test_c_recovery import ROOT, config, STACK, STOP

def _prepare(guests, lookup, out):
    """The caller owns guest lifetime, kernel/module loading and transport."""
    assert len(guests) == len(lookup) == 3, 'factory / linked C / relocated C required'
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for index, guest in enumerate(guests):
        guest.void_entries = set(getattr(guest, 'void_entries', set())) | {lookup[index][name] for name in VOID_CONTRACTS if name in lookup[index]}
    return out

def _finish(result):
    """Keep original records; expose separate record and logical-call counts."""
    for row in result['cases']:
        if 'function' not in row:
            row['function'] = row['name'] if 'name' in row else row['functions'][0]
        if 'label' not in row:
            row['label'] = 'order-' + '-'.join(map(str, row['order'])) + '-step-' + str(row['step'])
    result['case_count'] = len(result['cases'])
    result.setdefault('function_calls', sum(result['per_function'].values()))
    result.setdefault('scope', {})
    if isinstance(result['scope'], str):
        result['scope'] = {'description': result['scope']}
    result['scope']['transport'] = 'caller-provided standard OracleGuest transport; no private monkey-patch'
    result['scope']['caller_owns_guest_lifetime_and_loading'] = True
    return result
FAMILY_FUNCTIONS = ('native_gui_geometry_ChildAt', 'native_gui_geometry_Border', 'native_gui_geometry_VScrollRect', 'native_gui_geometry_HScrollRect', 'native_gui_geometry_HScrollHit', 'native_gui_geometry_VScrollHit', 'native_gui_geometry_ScrollPartGeometry', 'native_gui_geometry_CaptionPartGeometry', 'native_gui_geometry_UpdateThumb', 'native_gui_geometry_UpdateClient', 'native_gui_geometry_CopyOuter', 'native_gui_geometry_CopyClient', 'native_gui_geometry_OuterWidth', 'native_gui_geometry_OuterHeight', 'native_gui_geometry_NonClientHit', 'native_gui_default_20_5f')
VOID_CONTRACTS = ('native_gui_geometry_UpdateClient', 'native_gui_geometry_UpdateThumb')
EXPECTED_COUNTS = {'exercise': {'cases': 432, 'function_calls': 432, 'intentional_differences': 72}}
EXTRA_EXERCISES = ()
BASE = 41156608
SIZE = 12288
WIN = BASE
PARENT = BASE + 256
CHILD = [BASE + 512 + i * 256 for i in range(3)]
OUT = BASE + 2048
INPUT = BASE + 2304
RECT = BASE + 2560
CB = 41745920
METRIC = [16, 0, 2, 3, 1, 18, 12, 12, 16, 1, 2, 0, 0, 0, 11, 0, 0, 0, 0, 0, 0, 0, 12, 12, 2, 10, 10, 10, 10, 8, 10]
METRIC_ADDR = 33750508

def w(x):
    return struct.pack('<I', x & 4294967295)

def ws(*v):
    return b''.join((w(x) for x in v))

def exercise(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    look = lookup
    records = []
    invalid_observations = []
    counts = collections.Counter()
    rng = random.Random(9288214)
    state = None

    def fresh():
        raw = bytearray((rng.getrandbits(8) for _ in range(SIZE)))

        def put(at, b):
            assert BASE <= at <= BASE + SIZE - len(b)
            raw[at - BASE:at - BASE + len(b)] = b
        for at, kind in [(WIN, 17), (PARENT, 17), *[(c, 18) for c in CHILD]]:
            put(at, w(1 | kind << 16))
            put(at + 4, ws(10, 20, 210, 220))
            put(at + 20, ws(12, 40, 198, 208))
            put(at + 36, w(672071680))
            put(at + 40, w(0))
            put(at + 48, w(1))
            put(at + 52, w(1))
            put(at + 116, w(CB))
            put(at + 184, w(PARENT))
            put(at + 188, w(PARENT))
            put(at + 192, w(CHILD[0]))
            put(at + 196, w(CHILD[0]))
            put(at + 204, w(0))
            put(at + 208, w(0))
            put(at + 128, ws(0, 100, 30, 10, 35, 20, 0))
            put(at + 156, ws(0, 100, 30, 10, 35, 20, 0))
        for i, c in enumerate(CHILD):
            put(c + 208, w(CHILD[i + 1] if i < 2 else 0))
        put(INPUT, ws(11, 21, 111, 121))
        put(RECT, ws(0, 0, 180, 180))
        return (raw, put)

    def one(n, args, label, fix=None, metrics=None, mode=None, replies=None, reset=True,
            invalid_scrollbar=False, stack_poison=None):
        nonlocal state
        name = n if n.startswith('native_') else 'native_gui_geometry_' + n
        if reset:
            state, put = fresh()
            if fix:
                fix(put)
            for g in guests:
                g.remote.write(BASE, state)
        elif fix:
            for g in guests:
                fix(g.remote.write)
        results = []
        for i, g in enumerate(guests):
            if stack_poison is not None:
                g.remote.write(STACK - 0x600, bytes([stack_poison]) * 0x600)

            def metric(r, v):
                ident = v[6]
                assert ident < len(METRIC), ident
                val = metrics.get(ident, METRIC[ident]) if metrics else METRIC[ident]
                if mode == 'metric-mutates-window' and ident == 25:
                    r.write(WIN + 12, w(211))
                    r.write(WIN + 24, w(44))
                return (val & 4294967295, {'kind': 'metric', 'id': ident, 'return': val & 4294967295})

            def cb(r, v):
                win, msg, wp, lp = v[6:10]
                ret = (replies or {}).get(win, 12)
                event = {'kind': 'callback', 'args': [win, msg, wp, lp], 'parent-focus': r.read(PARENT + 196, 4).hex()}
                if mode == 'callback-mutates-focus' and msg == 51 and (wp == 0):
                    r.write(PARENT + 196, w(CHILD[2]))
                    r.write(CHILD[1] + 188, w(WIN))
                if mode == 'callback-hides-next':
                    r.write(CHILD[1] + 36, w(0))
                    r.write(CHILD[0] + 208, w(CHILD[2]))
                if mode == 'callback-alias-output':
                    r.write(OUT, w(2864434397))
                return (ret, event)
            handlers = {CB: cb, look[i].get('native_gui_messagebox_GetMainWinMetrics', METRIC_ADDR): metric}
            if i:

                def forbidden(r, v):
                    raise AssertionError('Original C provider executed ' + hex(v[16]))
                guard = set(FAMILY_FUNCTIONS) | {'native_gui_SendMessage', 'native_runtime_memcpy', 'native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc'}
                handlers.update({look[0][n]: forbidden for n in guard})
            value, events = g.run(look[i][name], [a & 4294967295 for a in args], handlers=handlers)
            if name in {'native_gui_geometry_UpdateClient', 'native_gui_geometry_UpdateThumb'}:
                value = None
            results.append({'return': value, 'events': events, 'memory': g.remote.read(BASE, SIZE).hex()})
        if invalid_scrollbar:
            expected = {'return': 0x80 if n in ('HScrollHit', 'VScrollHit') else 0,
                        'events': [], 'memory': state.hex()}
            assert results[1] == results[2] == expected, (label, 'invalid scrollbar must reject without side effects')
            invalid_observations.append({'function': name, 'label': label, 'args': args,
                'stack_poison': stack_poison, 'initial_memory': state.hex(), 'observations': results,
                'factory_happened_to_match': results[0] == expected,
                'contract': 'absent scrollbar: deterministic failure, no metrics or output writes; factory uninitialized stack is outside equality domain'})
            return
        if results[1:] != [results[0]] * 2:
            diff = []
            for i in [1, 2]:
                a, b = map(bytes.fromhex, [results[0]['memory'], results[i]['memory']])
                diff.extend(({'impl': i, 'address': hex(BASE + j), 'factory': a[j], 'C': b[j]} for j in range(SIZE) if a[j] != b[j]))
            (out / 'first-difference.json').write_text(json.dumps({'name': name, 'args': args, 'label': label, 'diff': diff[:80], 'results': results}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label + ' differs')
        counts[name] += 1
        records.append({'function': name, 'label': label, 'args': args, 'events': results[0]['events'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 50 == 0:
            print('Geometry PASS', len(records), flush=True)
    styles = [0, 1048576, 2097152, 4194304, 7340032, 524288, 262144, 786432, 536870912, 545193984, 4294967295]
    for s in styles:
        for metric in [None, {2: -1, 3: -2147483648, 4: 2147483647, 25: 11, 28: 13}]:
            fix = lambda put, s=s: put(WIN + 36, w(s))
            one('Border', [WIN], f'border-{s:x}-{metric}', fix=fix, metrics=metric)
            one('OuterWidth', [s, 2147483647], f'width-{s:x}-{metric}', metrics=metric)
            one('OuterHeight', [s, 2147483648, 1], f'height-{s:x}-{metric}', metrics=metric)
    for n in ['VScrollRect', 'HScrollRect']:
        for s in [0, 262144, 524288, 786432, 4980736]:
            for flags in [0, 1, 2, 3, 255]:

                def fix(put, s=s, f=flags):
                    put(WIN + 36, w(s))
                    put(WIN + 152, bytes([f]))
                    put(WIN + 180, bytes([f]))
                one(n, [WIN, OUT], f'rect-{s:x}-{flags}', fix=fix)
        for output in [WIN + 4, WIN + 12, WIN + 20, WIN + 24, WIN + 36, OUT]:
            one(n, [WIN, output], f'rect-alias-{output:x}')
        one(n, [WIN, OUT], 'metric-mutates-window', mode='metric-mutates-window')
    for n, coords in [('HScrollHit', [(x, 211) for x in [9, 11, 12, 20, 21, 22, 50, 56, 57, 76, 77, 190, 197, 198, 199, 210, 211]]), ('VScrollHit', [(201, y) for y in [19, 39, 40, 49, 50, 51, 84, 85, 86, 105, 106, 198, 207, 208, 209, 210, 211]])]:
        for x, y in coords:
            one(n, [WIN, x, y], f'hit-{x}-{y}')
        for flag in [1, 2, 3, 255]:
            one(n, [WIN, 100, 100], f'disabled-{flag}', fix=lambda put, f=flag: put(WIN + (180 if n[0] == 'H' else 152), bytes([f])))
    for hit in [0, 128, 129, 130, 131, 132, 133, 134, 135, 137, 4294967295]:
        one('ScrollPartGeometry', [WIN, hit, OUT, OUT + 4, OUT + 8, OUT + 12], f'scroll-sixargs-{hit:x}')
    for alias in [[OUT] * 4, [WIN + 4, WIN + 8, WIN + 12, WIN + 16], [OUT, OUT, OUT + 4, OUT + 4], [WIN + 36, OUT, OUT + 8, WIN + 36]]:
        for hit in [129, 130, 133, 134]:
            one('ScrollPartGeometry', [WIN, hit, *alias], f'scroll-output-alias-{hit:x}-{alias}')
    for s in [0, 536870912, 536936448, 537001984, 537067520, 541261824]:
        for hit in [0, 20, 21, 22, 23, 24, 129, 134]:
            one('CaptionPartGeometry', [WIN, hit, OUT, OUT + 4, OUT + 8, OUT + 12], f'caption-{s:x}-{hit:x}',
                fix=lambda put, s=s: put(WIN + 36, w(s)), invalid_scrollbar=hit in (0x81, 0x86))
    # Retain the old twelve absent-scrollbar observations above; also test
    # those twelve caption requests with both scrollbar styles present.
    for s in [0, 536870912, 536936448, 537001984, 537067520, 541261824]:
        for hit in [0x81, 0x86]:
            one('CaptionPartGeometry', [WIN, hit, OUT, OUT + 4, OUT + 8, OUT + 12],
                f'caption-present-{s:x}-{hit:x}', fix=lambda put, s=s: put(WIN + 36, w(s | 0xc0000)))
    for ex in [0, 536870912]:
        for aliases in [[OUT] * 4, [WIN + 4, WIN + 8, WIN + 12, WIN + 16], [OUT, OUT + 4, OUT, OUT + 4], [OUT, OUT, OUT + 8, OUT + 12]]:
            one('CaptionPartGeometry', [WIN, 23, *aliases], f'caption-alias-{ex:x}-{aliases}', fix=lambda put, e=ex: put(WIN + 40, w(e)))
    for metric in [{22: 24, 5: 18}, {22: 18, 5: 18}, {22: -1, 5: 18}]:
        one('CaptionPartGeometry', [WIN, 23, OUT, OUT + 4, OUT + 8, OUT + 12], f'caption-center-{metric}', metrics=metric)
    for aliases in [[WIN + 36, OUT, OUT + 8, OUT + 12], [OUT, WIN + 40, OUT + 8, OUT + 12], [OUT, OUT + 4, OUT + 8, WIN + 36], [WIN + 52, OUT, OUT + 8, OUT + 12]]:
        one('CaptionPartGeometry', [WIN, 23, *aliases], f'caption-output-window-fields-{aliases}')
    for horizontal in [0, 1]:
        for lo, hi, pos, page in [(0, 100, 30, 0), (0, 100, 30, 10), (0, 100, -5, 1), (0, 100, 105, 99), (5, 5, 5, 3), (-100, 100, 0, 1), (0, 2147483647, 2147483646, 1073741825), (0, 4294967295, 4294967294, 2147483648), (100, 0, 50, 10)]:

            def fix(put, h=horizontal, a=lo, b=hi, c=pos, d=page):
                put(WIN + 128 + 28 * h, ws(a, b, c, d, 305419896, 2271560481, 0))
            one('UpdateThumb', [WIN, horizontal, RECT], f'thumb-{horizontal}-{lo}-{hi}-{pos}-{page}', fix=fix)
        for rect in [(0, 0, 2, 2), (0, 0, 18, 18), (-2147483648, 0, 2147483647, 10)]:
            one('UpdateThumb', [WIN, horizontal, RECT], f'thumb-span-{horizontal}-{rect}', fix=lambda put, r=rect: put(RECT, ws(*r)))
    for n, offset in [('CopyOuter', 4), ('CopyClient', 20)]:
        for dest in [OUT, WIN + offset, WIN + offset + 4, WIN + offset - 4, WIN + 36]:
            one(n, [WIN, dest], f'copy-overlap-{dest:x}')
    for s in [0, 4194304, 536870912, 537657344, 541851648]:
        for proposed in [0, INPUT]:
            one('UpdateClient', [WIN, proposed, OUT], f'client-{s:x}-{proposed:x}', fix=lambda put, s=s: put(WIN + 36, w(s)))
    for arg in [(WIN + 20, WIN + 4), (WIN + 4, WIN + 20), (INPUT, WIN + 36), (WIN + 36, WIN + 4)]:
        one('UpdateClient', [WIN, *arg], f'client-alias-{arg}')
    for s in [0, 537067520, 542048256]:
        for x, y in [(11, 21), (12, 22), (22, 22), (150, 22), (168, 22), (180, 22), (195, 22), (207, 22), (100, 38), (100, 39), (100, 50), (201, 100), (100, 211), (0, 0), (210, 220)]:
            one('NonClientHit', [WIN, x, y], f'nonclient-{s:x}-{x}-{y}', fix=lambda put, s=s: put(WIN + 36, w(s)))
    for msg in list(range(32, 68)) + [0, 4294967295]:
        wp, lp = (20, 50) if msg == 33 else (0, OUT) if msg in [34, 35, 36] else (INPUT, OUT)
        one('native_gui_default_20_5f', [WIN, msg, wp, lp], f'default-{msg:x}')
    for child in [CHILD[0], CHILD[1]]:
        one('native_gui_default_20_5f', [child, 50, 0, 0], f'activate-{child:x}')
        one('native_gui_default_20_5f', [child, 50, 0, 0], f'activate-callback-mutate-{child:x}', mode='callback-mutates-focus')
    for style in [134217728, 201326592]:
        one('native_gui_default_20_5f', [CHILD[1], 50, 0, 0], f'activate-enabled-disabled-{style:x}', fix=lambda put, s=style: put(CHILD[1] + 36, w(s)))
    for capture in [0, CHILD[0]]:
        for nested in [0, CHILD[1]]:
            for reply in [1, 3, 12, 4294967295]:

                def fix(put, c=capture, n=nested):
                    put(WIN + 204, w(c))
                    put(CHILD[0] + 204, w(n))
                one('ChildAt', [WIN, 50, 60, OUT], f'child-{capture:x}-{nested:x}-{reply}', fix=fix, replies={c: reply for c in CHILD})
    one('ChildAt', [WIN, 50, 60, OUT], 'child-list-callback-mutation', mode='callback-hides-next', replies={CHILD[0]: 1})
    one('ChildAt', [WIN, 50, 60, CHILD[0] + 208], 'child-output-alias-sibling')
    for caller in ['native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc']:
        for msg in [33, 35, 36, 37, 48]:
            one(caller, [WIN, msg, INPUT if msg == 37 else 20, OUT if msg != 33 else 50], f'outer-{caller}-{msg:x}')
    one('UpdateClient', [WIN, INPUT, OUT], 'stateful-resize')
    one('native_gui_default_20_5f', [WIN, 33, 20, 50], 'stateful-hittest', reset=False)
    one('UpdateThumb', [WIN, 1, RECT], 'stateful-thumb', reset=False)
    one('native_gui_default_20_5f', [CHILD[1], 50, 0, 0], 'stateful-focus-change', reset=False)
    one('native_gui_default_20_5f', [WIN, 48, 0, 0], 'stateful-forward-focus', reset=False)
    # Poison inactive stack bytes: rejection must not depend on an earlier
    # family's residue. Preserve complete, unmasked factory observations.
    for horizontal in [False, True]:
        styles = [0, 0x80000 if horizontal else 0x40000]
        hits = [0x81, 0x82] if horizontal else [0x85, 0x86]
        for style in styles:
            for poison in [0, 0xa5, 0xff]:
                fix = lambda put, s=style: put(WIN + 36, w(s))
                for function in ['ScrollPartGeometry', 'CaptionPartGeometry']:
                    for hit in hits:
                        one(function, [WIN, hit, OUT, OUT + 4, OUT + 8, OUT + 12],
                            f'absent-{function}-{style:x}-{hit:x}-{poison:x}', fix=fix,
                            invalid_scrollbar=True, stack_poison=poison)
                function = 'HScrollHit' if horizontal else 'VScrollHit'
                one(function, [WIN, 100, 100], f'absent-{function}-{style:x}-{poison:x}',
                    fix=fix, invalid_scrollbar=True, stack_poison=poison)
    return _finish({'per_function': dict(counts), 'cases': records,
        'intentional_differences': invalid_observations,
        'scope': {'factory_image_all_three_guests': True, 'all_arena_bytes_events_and_defined_returns_equal': True, 'six_args_and_output_alias_order': True, 'stateful_sequence': True, 'actual_C_providers': ['SendMessage', 'memcpy', 'DefaultMainWinProc', 'DefaultControlProc', 'PtInRect'], 'actual_factory_dependencies': ['soft arithmetic routines'], 'metric_and_declared_window_callback_fixtures': True, 'normal_callee_registers_SP_checked': True, 'ordinary_CCR_not_public_output': True, 'NAND': False,
                  'invalid_scrollbar_requests': len(invalid_observations),
                  'invalid_observations_excluded_from_equality_counts': True}})
