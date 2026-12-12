"""Private full-family original/image-C/relocated-C differential.

Real original/recovered rectangle, region, node BlockDataAlloc/Free algorithms.
Only underlying calloc/free are fixtures, with named failure points and raw
call arguments. No region/node/geometry traps, NAND, GUI or production edits."""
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
FAMILY_FUNCTIONS = ('native_gui_SetRect', 'native_gui_SetRectEmpty', 'native_gui_CopyRect', 'native_gui_IsRectEmpty', 'native_gui_EqualRect', 'native_gui_NormalizeRect', 'native_gui_IsCovered', 'native_gui_IntersectRect', 'native_gui_DoesIntersect', 'native_gui_UnionRect', 'native_gui_GetBoundRect', 'native_gui_SubtractRect', 'native_gui_OffsetRect', 'native_gui_InflateRect', 'native_gui_InflateRectToPt', 'native_gui_PtInRect', 'native_gui_InitBlockDataHeap', 'native_gui_DestroyBlockDataHeap', 'native_gui_internal_RecomputeClipBound', 'native_gui_InitClipRgn', 'native_gui_GetClipRgnBoundRect', 'native_gui_SetClipRgn', 'native_gui_IsEmptyClipRgn', 'native_gui_EmptyClipRgn', 'native_gui_ClipRgnCopy', 'native_gui_ClipRgnIntersect', 'native_gui_AddClipRect', 'native_gui_IntersectClipRect', 'native_gui_SubtractClipRect', 'native_gui_block_alloc', 'native_gui_block_free')
VOID_CONTRACTS = ('native_gui_CopyRect', 'native_gui_DestroyBlockDataHeap', 'native_gui_EmptyClipRgn', 'native_gui_GetBoundRect', 'native_gui_GetClipRgnBoundRect', 'native_gui_InflateRect', 'native_gui_InflateRectToPt', 'native_gui_InitBlockDataHeap', 'native_gui_InitClipRgn', 'native_gui_NormalizeRect', 'native_gui_OffsetRect', 'native_gui_SetRect', 'native_gui_SetRectEmpty', 'native_gui_block_free', 'native_gui_internal_RecomputeClipBound')
EXPECTED_COUNTS = {'exercise': {'cases': 1229, 'function_calls': 1229}}
EXTRA_EXERCISES = ()
BASE = 41156608
SIZE = 8192
A = BASE + 256
B = BASE + 320
OUT = BASE + 512
REGIONS = [BASE + 1024 + i * 64 for i in range(3)]
HEAP = BASE + 1536
NODES = BASE + 2048
META = BASE + 7936
CALLOC = 34173658
FREE = 34174228
RECT_NAMES = ['SetRect', 'SetRectEmpty', 'CopyRect', 'IsRectEmpty', 'EqualRect', 'NormalizeRect', 'IsCovered', 'IntersectRect', 'DoesIntersect', 'UnionRect', 'GetBoundRect', 'SubtractRect', 'OffsetRect', 'InflateRect', 'InflateRectToPt', 'PtInRect']
RECT_STARTS = [33712780, 33712798, 33712810, 33712820, 33712850, 33712904, 33712942, 33712996, 33713088, 33713154, 33713442, 33713552, 33713774, 33713820, 33713858, 33713904]
RECT_ENDS = [33712798, 33712810, 33712820, 33712850, 33712904, 33712942, 33712996, 33713088, 33713154, 33713442, 33713552, 33713774, 33713820, 33713858, 33713904, 33713946]
REGION_ROWS = [('InitBlockDataHeap', 33764604, 33764620), ('DestroyBlockDataHeap', 33764912, 33764924), ('internal_RecomputeClipBound', 33764924, 33765124), ('InitClipRgn', 33765124, 33765154), ('GetClipRgnBoundRect', 33765154, 33765170), ('SetClipRgn', 33765170, 33765276), ('IsEmptyClipRgn', 33765276, 33765290), ('EmptyClipRgn', 33765290, 33765344), ('ClipRgnCopy', 33765344, 33765470), ('ClipRgnIntersect', 33765470, 33765656), ('AddClipRect', 33765656, 33765762), ('IntersectClipRect', 33765762, 33765858), ('SubtractClipRect', 33765858, 33766330)]
VOID = {'SetRect', 'SetRectEmpty', 'CopyRect', 'NormalizeRect', 'GetBoundRect', 'OffsetRect', 'InflateRect', 'InflateRectToPt', 'InitBlockDataHeap', 'DestroyBlockDataHeap', 'internal_RecomputeClipBound', 'InitClipRgn', 'GetClipRgnBoundRect', 'EmptyClipRgn'}

def w(v):
    return struct.pack('<I', v & 4294967295)

def rect(v):
    return b''.join((w(x) for x in v))

def exercise(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    counts = collections.Counter()
    records = []
    rng = random.Random(928826)
    state = None

    def one(short, args=(), fix=(), label='', lists=((), (), ()), reset=True, fail_after=-1, slots=32, lazy=False, expected=None):
        nonlocal state
        name = 'native_gui_' + short
        if reset:
            arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))

            def put(a, b):
                arena[a - BASE:a - BASE + len(b)] = b
            put(A, rect((0, 0, 20, 20)))
            put(B, rect((4, 4, 12, 12)))
            put(META, w(BASE + 4096) + w(0))
            put(NODES, bytes(24 * 32))
            used = 0
            for at, items in zip(REGIONS, lists):
                nodes = []
                for coordinates in items:
                    n = NODES + used * 24
                    put(n, w(2 if slots else 1))
                    put(n + 4, rect(coordinates) + w(0))
                    nodes.append(n + 4)
                    used += 1
                for a, b in zip(nodes, nodes[1:]):
                    put(a + 16, w(b))
                if items:
                    bound = (min((r[0] for r in items)), min((r[1] for r in items)), max((r[2] for r in items)), max((r[3] for r in items)))
                else:
                    bound = (71, 72, 73, 74)
                put(at, rect(bound) + w(nodes[0] if nodes else 0) + w(nodes[-1] if nodes else 0) + w(HEAP))
            put(HEAP, w(24) + w(slots) + w(used) + w(0 if lazy else NODES))
            for a, b in fix:
                put(a, b)
            state = arena
            for g in guests:
                g.remote.write(BASE, arena)
                g.remote.write(0, bytes(32))
        elif fix:
            for g in guests:
                for a, b in fix:
                    g.remote.write(a, b)
        results = []
        for index, g in enumerate(guests):
            r = g.remote

            def calloc(remote, regs):
                n, size = regs[6:8]
                bump, calls = struct.unpack('<2I', remote.read(META, 8))
                total = n * size
                okay = (fail_after < 0 or calls < fail_after) and total <= 1024 and (bump + total <= META)
                remote.write(META + 4, w(calls + 1))
                if okay:
                    remote.write(bump, bytes(total))
                    remote.write(META, w(bump + total + 15 & ~15))
                return (bump if okay else 0, {'kind': 'calloc-fixture', 'args': [n, size], 'result': bump if okay else 0})

            def free(remote, regs):
                return (0, {'kind': 'free-fixture', 'args': [regs[6]]})
            try:
                value, events = g.run(lookup[index][name], [x & 4294967295 for x in args], handlers={lookup[index].get('native_runtime_calloc', CALLOC): calloc, lookup[index].get('native_runtime_free', FREE): free})
            except BaseException as error:
                (out / 'CPU-exception.json').write_text(json.dumps({'function': name, 'label': label, 'implementation': index, 'args': list(args), 'entry': hex(lookup[index][name]), 'error': repr(error)}, indent=2) + '\n')
                print(name, label, index, repr(error), flush=True)
                raise
            if expected is not None:
                assert value == expected & 4294967295, (short, label, index, value, expected)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'low_null_output': r.read(0, 32).hex()})
        if any((v != results[0] for v in results[1:])):
            differences = []
            for index in [1, 2]:
                for region, start in [('arena', BASE), ('low_null_output', 0)]:
                    a, b = map(bytes.fromhex, [results[0][region], results[index][region]])
                    differences.extend(({'implementation': index, 'address': hex(start + i), 'original': v, 'C': b[i]} for i, v in enumerate(a) if v != b[i]))
            path = out / 'first-difference.json'
            path.write_text(json.dumps({'function': name, 'label': label, 'args': list(args), 'differences': differences, 'results': results}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label + '; see ' + str(path))
        observed = bytes.fromhex(results[0]['arena'])
        counts[name] += 1
        records.append({'function': name, 'label': label, 'return': results[0]['return'], 'allocation_events': results[0]['events'], 'region_bytes': [observed[a - BASE:a - BASE + 28].hex() for a in REGIONS], 'heap_bytes': observed[HEAP - BASE:HEAP - BASE + 16].hex(), 'null_output': results[0]['low_null_output'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 100 == 0:
            print('Clip-family three-way cases passed:', len(records), flush=True)
    fixtures = [(0, 0, 20, 20), (5, 5, 10, 10), (20, 0, 30, 20), (21, 0, 30, 20), (0, 20, 20, 30), (0, 0, 0, 10), (20, 20, 0, 0), (-10, -5, 10, 5), (-2147483648, -1, 2147483647, 1), (1, 2, 1, 2)]
    for i, a in enumerate(fixtures):
        for j, b in enumerate(fixtures):
            fix = [(A, rect(a)), (B, rect(b))]
            for short in ['EqualRect', 'IsCovered', 'DoesIntersect']:
                one(short, [A, B], fix, f'relation-{i}-{j}')
            for short in ['IntersectRect', 'UnionRect', 'GetBoundRect', 'SubtractRect']:
                one(short, [OUT, A, B], fix, f'operation-{i}-{j}')
        for short in ['SetRectEmpty', 'IsRectEmpty', 'NormalizeRect']:
            one(short, [A], [(A, rect(a))], f'unary-{i}')
        for x, y in [(0, 0), (1, -1), (2147483647, -2147483648)]:
            one('SetRect', [OUT, a[0], a[1], x, y], label=f'set-five-args-{i}-{x}-{y}')
            for short in ['OffsetRect', 'InflateRect', 'InflateRectToPt', 'PtInRect']:
                one(short, [A, x, y], [(A, rect(a))], f'point-{short}-{i}-{x}-{y}')
    for short in ['CopyRect', 'IntersectRect', 'UnionRect', 'GetBoundRect', 'SubtractRect']:
        for dest in [A, A + 4, A + 8, B, B + 4, OUT]:
            for a, b in [(fixtures[0], fixtures[1]), (fixtures[6], fixtures[7])]:
                args = [dest, A] if short == 'CopyRect' else [dest, A, B]
                one(short, args, [(A, rect(a)), (B, rect(b))], f'alias-{short}-{dest:x}-{a}-{b}')
    for size in [0, 1, 20, 4294967292, 4294967295]:
        for count in [-1, 0, 1, 32]:
            one('InitBlockDataHeap', [HEAP, size, count], label=f'heap-init-{size}-{count}')
    one('DestroyBlockDataHeap', [HEAP], label='heap-destroy-preserves-state')
    for initial in [(), (fixtures[0],), (fixtures[0], fixtures[1], fixtures[2])]:
        lists = (initial, (), ())
        for short, args in [('InitClipRgn', [REGIONS[0], HEAP]), ('GetClipRgnBoundRect', [REGIONS[0], OUT]), ('IsEmptyClipRgn', [REGIONS[0]]), ('EmptyClipRgn', [REGIONS[0]]), ('internal_RecomputeClipBound', [REGIONS[0]])]:
            one(short, args, label=f'region-lifecycle-{short}-{len(initial)}', lists=lists)
        for coords in fixtures:
            for short in ['SetClipRgn', 'AddClipRect', 'IntersectClipRect', 'SubtractClipRect']:
                one(short, [REGIONS[0], A], [(A, rect(coords))], f'region-rect-{short}-{len(initial)}-{coords}', lists=lists)
    for a in [(), (fixtures[0],), (fixtures[0], fixtures[1], fixtures[2])]:
        for b in [(), (fixtures[1],), (fixtures[3], fixtures[4])]:
            for dest in [(), (fixtures[7],)]:
                one('ClipRgnCopy', [REGIONS[0], REGIONS[1]], label=f'region-copy-{a}-{b}-{dest}', lists=(dest, a, b))
                one('ClipRgnIntersect', [REGIONS[0], REGIONS[1], REGIONS[2]], label=f'region-intersect-{a}-{b}-{dest}', lists=(dest, a, b))
    for fail in [0, 1, 2, 3, 8]:
        for short, args in [('ClipRgnCopy', [REGIONS[0], REGIONS[1]]), ('ClipRgnIntersect', [REGIONS[0], REGIONS[1], REGIONS[2]]), ('AddClipRect', [REGIONS[0], A]), ('SubtractClipRect', [REGIONS[1], B]), ('SetClipRgn', [REGIONS[0], A])]:
            one(short, args, label=f'allocation-failure-{short}-{fail}', lists=((), (fixtures[0], fixtures[2]), (fixtures[1],)), slots=0, fail_after=fail)
    for items in [(fixtures[5],), (fixtures[5], fixtures[0]), (fixtures[0], fixtures[5]), (fixtures[5], fixtures[5]), (fixtures[5], fixtures[0], fixtures[5]), (fixtures[0], fixtures[5], fixtures[1])]:
        one('internal_RecomputeClipBound', [REGIONS[0]], label=f'prune-order-{items}', lists=(items, (), ()))
    for short in ['SetClipRgn', 'AddClipRect', 'IntersectClipRect', 'SubtractClipRect']:
        one(short, [REGIONS[0], REGIONS[0]], label=f'region-bound-input-alias-{short}', lists=((fixtures[0],), (), ()))
    for at in [REGIONS[0], REGIONS[0] + 4, REGIONS[0] + 8, OUT]:
        one('GetClipRgnBoundRect', [REGIONS[0], at], label=f'bound-output-alias-{at:x}', lists=((fixtures[0],), (), ()))
    for coords in fixtures:
        for point in [(coords[2], coords[3]), (coords[0], coords[1])]:
            one('PtInRect', [A, *point], [(A, rect(coords))], label=f'point-on-native-boundary-{coords}-{point}')
    for items in [(), (fixtures[0],)]:
        one('ClipRgnCopy', [REGIONS[0], REGIONS[0]], label=f'copy-self-{items}', lists=(items, (), ()))
        for other in [REGIONS[0], REGIONS[1]]:
            one('ClipRgnIntersect', [REGIONS[0], REGIONS[0], other], label=f'intersect-source-dest-alias-{items}-{other:x}', lists=(items, (), ()))
    for stale_next in [0, NODES + 4]:
        one('ClipRgnIntersect', [REGIONS[0], REGIONS[1], REGIONS[2]], [(NODES + 3 * 24 + 4, rect((70, 70, 80, 80)) + w(stale_next))], label=f'intersection-unused-node-stale-payload-{stale_next:x}', lists=((), (fixtures[0],), (fixtures[1],)))
    for lazy, slots in [(True, 16), (False, 0), (False, 2)]:
        one('InitClipRgn', [REGIONS[0], HEAP], label=f'sequence-init-{lazy}-{slots}', lazy=lazy, slots=slots)
        one('SetClipRgn', [REGIONS[0], A], label='sequence-set', reset=False)
        for coords in [fixtures[1], fixtures[2]]:
            one('AddClipRect', [REGIONS[0], A], [(A, rect(coords))], label='sequence-add', reset=False)
        one('IntersectClipRect', [REGIONS[0], B], label='sequence-intersect', reset=False)
        one('SubtractClipRect', [REGIONS[0], A], [(A, rect((6, 6, 8, 8)))], label='sequence-subtract', reset=False)
        one('EmptyClipRgn', [REGIONS[0]], label='sequence-empty', reset=False)
        one('SetClipRgn', [REGIONS[0], B], label='sequence-reuse', reset=False)
        one('EmptyClipRgn', [REGIONS[0]], label='sequence-final-empty', reset=False)
        one('DestroyBlockDataHeap', [HEAP], label='sequence-destroy', reset=False)
    return _finish({'per_function': dict(counts), 'cases': records})
