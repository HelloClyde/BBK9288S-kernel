"""Private full DC lifecycle 3-way oracle, real rectangle/region/node providers.

Malloc/calloc/free and typed GAL methods are explicit back-end fixtures. All
DC/cache/GC-ownership/rectangle/region algorithms execute. AllocateGc's fifth
stack pointer is validated and written, not silently reduced to four args.
No production edits, physical device, NAND file, GUI or whole-system suite."""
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
FAMILY_FUNCTIONS = ('native_gui_GetSysPixelIndex', 'native_gui_internal_ControlByKind', 'native_gui_internal_WindowClipState', 'native_gui_internal_ResetDCCache', 'native_gui_internal_InitDCSystem', 'native_gui_internal_DestroyDCSystem', 'native_gui_GetGDCapability', 'native_gui_internal_InitCachedRegions', 'native_gui_internal_RefreshDCClip', 'native_gui_internal_InitializeWindowDC', 'native_gui_internal_InitScreenDC', 'native_gui_GetClientDC', 'native_gui_GetDC', 'native_gui_internal_CreateCompatibleDCWithBuffer', 'native_gui_ReleaseDC', 'native_gui_CreateCompatibleDC', 'native_gui_DeleteCompatibleDC', 'native_gui_internal_DeleteCompatibleDCWithBuffer', 'native_gui_CreatePrivateDC', 'native_gui_CreatePrivateClientDC', 'native_gui_DeletePrivateDC', 'native_gui_internal_ClipDCToParents')
VOID_CONTRACTS = ('native_gui_DeleteCompatibleDC', 'native_gui_DeletePrivateDC', 'native_gui_ReleaseDC', 'native_gui_internal_ClipDCToParents', 'native_gui_internal_DeleteCompatibleDCWithBuffer', 'native_gui_internal_DestroyDCSystem', 'native_gui_internal_InitCachedRegions', 'native_gui_internal_InitScreenDC', 'native_gui_internal_InitializeWindowDC', 'native_gui_internal_ResetDCCache')
EXPECTED_COUNTS = {'exercise': {'cases': 306, 'function_calls': 306}}
EXTRA_EXERCISES = ()
BASE = 41156608
SIZE = 24576
G = 36250880
GS = 4352
DC = BASE + 256
WIN = BASE + 1280
PARENT = BASE + 1792
HOST = BASE + 2304
STATE = BASE + 2816
GC = BASE + 4096
NEWGC = BASE + 4352
GAL = BASE + 5120
NODES = BASE + 6144
META = BASE + 24320
OLD_OUT = BASE + 20480
SCREEN = 36252168
CACHE = 36252380
HEAP = 36253440
SCREENSTATE = 36254248
GALPTR = 36251068
PIXELS = 36252100
FONT = 36253856
DESKTOP = 36253976
FAKE = 41615360
ROWS = [('GetSysPixelIndex', 33705724, 33705746), ('internal_ControlByKind', 33607490, 33607508), ('internal_WindowClipState', 33767314, 33767330), ('internal_ResetDCCache', 33705876, 33705896), ('internal_InitDCSystem', 33705896, 33705934), ('internal_DestroyDCSystem', 33705934, 33705948), ('GetGDCapability', 33706106, 33706236), ('internal_InitCachedRegions', 33706236, 33706330), ('internal_RefreshDCClip', 33706330, 33707142), ('internal_InitializeWindowDC', 33707142, 33707666), ('internal_InitScreenDC', 33707666, 33708046), ('GetClientDC', 33708046, 33708148), ('GetDC', 33708148, 33708250), ('internal_CreateCompatibleDCWithBuffer', 33708250, 33708518), ('ReleaseDC', 33708518, 33708678), ('CreateCompatibleDC', 33708678, 33708930), ('DeleteCompatibleDC', 33708930, 33708996), ('internal_DeleteCompatibleDCWithBuffer', 33708996, 33709070), ('CreatePrivateDC', 33709070, 33709166), ('CreatePrivateClientDC', 33709166, 33709260), ('DeletePrivateDC', 33709260, 33709310)]
VOID = {n for n, _, _ in ROWS if n.startswith(('Release', 'Delete', 'internal_Reset', 'internal_InitCached', 'internal_InitScreen', 'internal_InitializeWindow', 'internal_ClipDC', 'internal_Destroy', 'internal_Delete'))}
VOID.add('internal_ClipDCToParents')

def w(v):
    return struct.pack('<I', v & 4294967295)

def rect(v):
    return b''.join((w(x) for x in v))

def exercise(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    counts = collections.Counter()
    records = []
    rng = random.Random(928827)

    def one(short, args=(), fix=(), label='', reset=True, state_rects=((0, 0, 159, 239),), logical=(), effective=(), kind=17, malloc_fail=False, calloc_fail=False, gc_status=0, props=(2, 16, 160, 240, 4), gc_value=NEWGC, mutate_bytes=False, mutate_allocate=False, expected=None):
        name = 'native_gui_' + short
        if reset:
            arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
            glob = bytearray((rng.getrandbits(8) for _ in range(GS)))
            low = bytes(256)

            def put(a, b):
                target, start = (arena, BASE) if BASE <= a < BASE + SIZE else (glob, G)
                assert start <= a and a + len(b) <= start + len(target), (hex(a), len(b))
                target[a - start:a - start + len(b)] = b

            def word(a, v):
                put(a, w(v))
            put(META, w(BASE + 12288) + w(0))
            put(NODES, bytes(24 * 32))
            used = 0

            def region(at, items):
                nonlocal used
                nodes = []
                for coords in items:
                    n = NODES + used * 24
                    put(n, w(2) + rect(coords) + w(0))
                    nodes.append(n + 4)
                    used += 1
                for a, b in zip(nodes, nodes[1:]):
                    word(a + 16, b)
                bound = (min((r[0] for r in items)), min((r[1] for r in items)), max((r[2] for r in items)), max((r[3] for r in items))) if items else (0, 0, 0, 0)
                put(at, rect(bound) + w(nodes[0] if nodes else 0) + w(nodes[-1] if nodes else 0) + w(HEAP))
            for window, t in [(WIN, kind), (PARENT, 18), (HOST, 17)]:
                word(window, 1 | t << 16)
                put(window + 4, rect((-5, -6, 120, 100)))
                put(window + 20, rect((2, 3, 110, 90)))
                word(window + 36, 134217728)
                word(window + 40, 1073741824)
                word(window + 60, 0)
                word(window + 96, STATE)
                word(window + 184, 0)
                word(window + 188, 0)
                word(window + 192, 0)
            word(WIN + 184, PARENT)
            word(WIN + 188, PARENT)
            word(PARENT + 192, WIN)
            word(HOST + 192, PARENT)
            put(PARENT + 20, rect((10, 20, 200, 180)))
            put(HOST + 20, rect((100, 200, 400, 500)))
            word(GALPTR, GAL)
            put(GAL, b''.join((w(x) for x in [GC, *props[:4], props[4], 0])) + b''.join((w(FAKE + i * 16) for i in range(5))) + w(FAKE + 128) + w(FAKE + 144))
            put(GC, bytes(128))
            word(GC + 68, 3405691582)
            put(NEWGC, bytes(128))
            word(NEWGC + 68, 305441741)
            for i in range(17):
                word(PIXELS + 4 * i, 3736010752 + i)
            put(DESKTOP, rect((0, 0, 159, 239)))
            for dc in [SCREEN, *[CACHE + i * 212 for i in range(7)], DC]:
                word(dc, 8)
                word(dc + 4, 131)
                word(dc + 8, 0)
                word(dc + 12, WIN)
                word(dc + 16, GC)
                word(dc + 60, 1)
                put(dc + 64, rect((4, 5, 104, 85)))
                word(dc + 84, FONT)
                word(dc + 112, 0)
                word(dc + 116, 0)
                word(dc + 120, 0)
                word(dc + 124, 1)
                word(dc + 128, 1)
                word(dc + 132, 0)
                word(dc + 136, 0)
                word(dc + 140, 1)
                word(dc + 144, 1)
                region(dc + 148, ())
                region(dc + 176, ())
                word(dc + 204, STATE)
                word(dc + 208, 0)
            region(STATE, state_rects)
            word(STATE + 28, 7)
            region(SCREENSTATE, state_rects)
            word(SCREENSTATE + 28, 9)
            region(DC + 148, logical)
            region(DC + 176, effective)
            word(SCREEN + 12, 0)
            word(SCREEN + 204, SCREENSTATE)
            put(HEAP, w(24) + w(32) + w(used) + w(NODES))
            for a, b in fix:
                put(a, b)
            for guest in guests:
                guest.remote.write(BASE, arena)
                guest.remote.write(G, glob)
                guest.remote.write(0, low)
        elif fix:
            for guest in guests:
                for a, b in fix:
                    guest.remote.write(a, b)
        results = []
        for index, guest in enumerate(guests):
            remote = guest.remote

            def allocator(kind, zero):

                def invoke(r, regs):
                    rawargs = list(regs[6:8]) if zero else [regs[6]]
                    size = rawargs[0] * rawargs[1] if zero else rawargs[0]
                    bump, calls = struct.unpack('<2I', r.read(META, 8))
                    okay = not (calloc_fail if zero else malloc_fail) and size <= 4096 and (bump + size < META)
                    r.write(META + 4, w(calls + 1))
                    if okay:
                        r.write(bump, bytes(size) if zero else b'\xcc' * size)
                        r.write(META, w(bump + size + 15 & ~15))
                    return (bump if okay else 0, {'kind': kind, 'args': rawargs, 'result': bump if okay else 0})
                return invoke

            def free(r, regs):
                return (0, {'kind': 'runtime-free-fixture', 'args': [regs[6]]})

            def prop(i):

                def invoke(r, regs):
                    if i == 0 and mutate_bytes:
                        r.write(DC + 72, w(211))
                        r.write(DC + 16, w(GC + 128))
                    return (props[i] & 4294967295, {'kind': 'GAL-property-' + str(i), 'args': [regs[6]], 'return': props[i] & 4294967295})
                return invoke

            def allocate(r, regs):
                output = struct.unpack('<I', r.read(regs[18] + 4, 4))[0]
                assert STACK - 1024 <= output < STACK, (label, 'AllocateGc fifth stack output pointer', hex(output))
                r.write(output, w(gc_value))
                if mutate_allocate:
                    r.write(DC + 64, rect((8, 9, 88, 99)))
                return (gc_status & 4294967295, {'kind': 'GAL-AllocateGc', 'args': list(regs[6:10]), 'fifth_output_value': gc_value, 'return': gc_status & 4294967295})

            def release(r, regs):
                return (0, {'kind': 'GAL-FreeGc', 'args': [regs[6]], 'buffer_at_free': struct.unpack('<I', r.read(regs[6] + 68, 4))[0]})
            handlers = {lookup[index]['native_runtime_malloc']: allocator('malloc-fixture', False), lookup[index]['native_runtime_calloc']: allocator('calloc-fixture', True), lookup[index]['native_runtime_free']: free, FAKE + 128: allocate, FAKE + 144: release}
            handlers.update({FAKE + i * 16: prop(i) for i in range(5)})
            try:
                value, events = guest.run(lookup[index][name], [x & 4294967295 for x in args], handlers=handlers)
            except BaseException as error:
                (out / 'CPU-exception.json').write_text(json.dumps({'function': name, 'label': label, 'implementation': index, 'args': list(args), 'error': repr(error)}, indent=2) + '\n')
                raise
            if expected is not None:
                assert value == expected & 4294967295, (name, label, index, value, expected)
            results.append({'return': value, 'events': events, 'arena': remote.read(BASE, SIZE).hex(), 'globals': remote.read(G, GS).hex(), 'low': remote.read(0, 256).hex()})
        if any((v != results[0] for v in results[1:])):
            differences = []
            for index in [1, 2]:
                for region, start in [('arena', BASE), ('globals', G), ('low', 0)]:
                    a, b = map(bytes.fromhex, [results[0][region], results[index][region]])
                    differences.extend(({'implementation': index, 'address': hex(start + i), 'original': v, 'C': b[i]} for i, v in enumerate(a) if v != b[i]))
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'args': list(args), 'fix': [(hex(a), b.hex()) for a, b in fix], 'differences': differences, 'results': results}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label + '; see first-difference.json')
        counts[name] += 1
        records.append({'function': name, 'label': label, 'return': results[0]['return'], 'events': results[0]['events'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 50 == 0:
            print('DC three-way cases passed:', len(records), flush=True)
        return results[0]['return']
    for index in [0, 1, 15, 16, 17, -1, 2147483647, 2147483648]:
        one('GetSysPixelIndex', [index], label=f'pixel-index-{index}')
    for window in [0, WIN]:
        for tag in [0, 1, 2, 65535]:
            for kind in [0, 17, 18, 32786]:
                one('internal_ControlByKind', [window], [(WIN, struct.pack('<HH', tag, kind))], f'control-kind-{window}-{tag}-{kind}')
        one('internal_WindowClipState', [window], label=f'clip-state-{window}')
    for dc in [0, DC]:
        for index in list(range(8)) + [-1, 2147483647, 2147483648]:
            for values in [(2, 16, 160, 240, 4), (-1, -2147483648, 0, 2147483647, -1)]:
                one('GetGDCapability', [dc, index], label=f'capability-{dc}-{index}-{values}', props=values)
    one('internal_ResetDCCache', label='exact-0x424-cache-zero')
    one('internal_InitCachedRegions', label='exact-five-region-initializers')
    for dims in [(160, 240), (1, 1), (0, 0), (-1, -2)]:
        for short in ['internal_InitScreenDC', 'internal_InitDCSystem']:
            one(short, label=f'screen-init-{short}-{dims}', props=(2, 16, *dims, 4))
    one('internal_DestroyDCSystem', label='node-heap-destroy')
    one('internal_InitDCSystem', label='initial-node-arena-calloc-failure', calloc_fail=True)
    for short, args in [('CreateCompatibleDC', [DC]), ('CreatePrivateDC', [WIN]), ('CreatePrivateClientDC', [WIN])]:
        one(short, args, [(HEAP + 8, w(32))], label='dynamic-node-fallback-failure-' + short, calloc_fail=True)
    for window in [0, WIN]:
        for client in [0, 1, 2, 4294967295]:
            for kind in [17, 18]:
                one('internal_InitializeWindowDC', [DC, window, client], label=f'window-dc-init-{window}-{client}-{kind}', kind=kind)
        for short in ['GetDC', 'GetClientDC', 'CreatePrivateDC', 'CreatePrivateClientDC']:
            for failure in [False, True]:
                one(short, [window], label=f'window-acquire-{short}-{window}-{failure}', malloc_fail=failure)
    for short in ['GetDC', 'GetClientDC']:
        for taken in range(5):
            changes = [(CACHE + i * 212 + 8, w(int(i < taken))) for i in range(5)]
            one(short, [0], changes, f'cache-first-free-{short}-{taken}')
        for heap_cursor in [0, 1]:
            changes = [(CACHE + i * 212 + 8, w(1)) for i in range(5)] + [(HEAP + 8, w(heap_cursor))]
            one(short, [0], changes, f'cache-exhaustion-alias-heap-{short}-{heap_cursor}', state_rects=())
    for short in ['DeletePrivateDC', 'DeleteCompatibleDC', 'internal_DeleteCompatibleDCWithBuffer', 'ReleaseDC']:
        for dc in [0, DC]:
            for own in [False, True]:
                args = [dc, 2575857510] if short.endswith('WithBuffer') else [dc]
                one(short, args, [(WIN + 60, w(dc if own else 0))], f'dc-release-{short}-{dc}-{own}', logical=((2, 3, 20, 30),), effective=((4, 5, 15, 25),))
    for source in [0, DC]:
        for failure in [False, True]:
            for status in [0, 1, -1]:
                one('CreateCompatibleDC', [source], label=f'compatible-create-{source}-{failure}-{status}', malloc_fail=failure, gc_status=status)
                one('internal_CreateCompatibleDCWithBuffer', [source, 160, 240, 16, 41383799, OLD_OUT], label=f'buffer-compatible-create-{source}-{failure}-{status}', malloc_fail=failure, gc_status=status)
    for mutate_bytes, mutate_allocate in [(True, False), (False, True), (True, True)]:
        one('CreateCompatibleDC', [DC], label=f'backend-mutation-{mutate_bytes}-{mutate_allocate}', mutate_bytes=mutate_bytes, mutate_allocate=mutate_allocate)
    for width, height in [(0, 0), (1, 1), (-1, 7), (2147483647, -2147483648)]:
        one('internal_CreateCompatibleDCWithBuffer', [DC, width, height, 32, 41381888, OLD_OUT], label=f'buffer-six-args-{width}-{height}')
    for source in [0, DC]:
        for target in [NEWGC + 68, (SCREEN if not source else source) + 16, (SCREEN if not source else source) + 64, (SCREEN if not source else source) + 72, BASE + 12288]:
            one('internal_CreateCompatibleDCWithBuffer', [source, 40, 30, 16, 41381888, target], label=f'buffer-output-alias-{source}-{target}')
    for owner in [PARENT, HOST]:
        changes = [(WIN + 184, w(owner)), (WIN + 188, w(PARENT))]
        if owner == HOST:
            changes.extend([(PARENT + 188, w(HOST)), (PARENT + 184, w(HOST))])
        one('internal_ClipDCToParents', [DC + 176, WIN], changes, f'parent-clipping-{owner}', kind=18, effective=((0, 0, 800, 800),))
        one('internal_InitializeWindowDC', [DC, WIN, 1], changes + [(WIN + 40, w(0))], f'init-parent-clipping-{owner}', kind=18)
    for force in [0, 1]:
        for flags in [129, 130, 131]:
            for visible in [0, 134217728]:
                for version in [0, 7]:
                    one('internal_RefreshDCClip', [DC, force], [(DC + 4, w(flags)), (WIN + 36, w(visible)), (DC + 208, w(version))], f'refresh-gates-{force}-{flags}-{visible}-{version}', logical=((0, 0, 40, 40),), effective=((2, 2, 30, 30),))
    for client in [0, 1]:
        for logical in [(), ((0, 0, 40, 40),), ((-5, -5, 10, 10), (10, 10, 60, 60))]:
            for mode in [0, 1, 4294967295]:
                for scale, divisor in [(1, 1), (2, 3), (2147483647, 7)]:
                    changes = [(DC + 60, w(client)), (DC + 112, w(mode)), (DC + 124, w(scale)), (DC + 128, w(scale)), (DC + 140, w(divisor)), (DC + 144, w(divisor))]
                    one('internal_RefreshDCClip', [DC, 1], changes, f'refresh-map-{client}-{logical}-{mode}-{scale}-{divisor}', logical=logical)
    for host_style in [0, 134217728]:
        for version in [0, 7]:
            one('internal_RefreshDCClip', [DC, 0], [(DC + 4, w(130)), (PARENT + 36, w(host_style)), (DC + 208, w(version))], label=f'refresh-owner-visibility-{host_style}-{version}', logical=((0, 0, 40, 40),))
    for mode in [0, 1]:
        for source in [DC, SCREEN]:
            changes = [(source + 112, w(mode)), (source + 116, w(-11)), (source + 120, w(13)), (source + 132, w(-5)), (source + 136, w(7)), (source + 124, w(-3)), (source + 128, w(2)), (source + 140, w(7)), (source + 144, w(3))]
            one('internal_RefreshDCClip', [source, 2], changes, label=f'refresh-offsets-screen-map-{source}-{mode}', logical=((-5, -5, 10, 10),))
    for source in [0, DC]:
        created = one('CreateCompatibleDC', [source], label=f'ownership-sequence-create-{source}')
        one('DeleteCompatibleDC', [created], label='ownership-sequence-delete', reset=False)
        created = one('internal_CreateCompatibleDCWithBuffer', [source, 40, 30, 16, 665570799, OLD_OUT], label=f'buffer-sequence-create-{source}')
        one('internal_DeleteCompatibleDCWithBuffer', [created, 305441741], label='buffer-sequence-restore-before-free', reset=False)
    created = one('CreatePrivateClientDC', [WIN], label='private-lifetime-create')
    one('GetPrivateClientDC', [WIN], [(WIN + 60, w(created))], label='existing-C-private-client-getter', reset=False)
    one('ReleaseDC', [created], label='private-lifetime-release-retains-object', reset=False)
    one('DeletePrivateDC', [created], label='private-lifetime-delete-object', reset=False)
    return _finish({'per_function': dict(counts), 'cases': records})
