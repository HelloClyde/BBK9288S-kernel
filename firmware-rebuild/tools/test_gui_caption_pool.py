"""Private three-way complete caption-pool lifetime oracle.

All pool algorithms and reused C string bodies execute. malloc/free are
observable fixtures in the pool microcases; separate real-heap cases may
be added without weakening those comparisons. No GUI, NAND or device.
Internal caption_free/terminate have no asserted scratch-R4 contract."""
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
FAMILY_FUNCTIONS = ('native_gui_caption_pool_init', 'native_gui_caption_pool_terminate', 'native_gui_caption_alloc', 'native_gui_caption_free')
VOID_CONTRACTS = ('native_gui_caption_free', 'native_gui_caption_pool_terminate', 'native_runtime_free')
EXPECTED_COUNTS = {'exercise': {'cases': 1351, 'function_calls': 1627}, 'exercise_real_heap': {'cases': 66, 'function_calls': 66}}
EXTRA_EXERCISES = ('exercise_real_heap',)
BASE = 41156608
SIZE = 16384
POOL = BASE + 4096
HEAP = BASE + 12288
G = 36254592
GS = 144
BITS = 36254620
OFFSETS = 36254652
BASES = 36254672
LENGTHS = [32, 16, 8, 4, 1]
STRIDES = [64, 32, 16, 8, 4]
BYTE_OFFSETS = [0, 1, 3, 7, 15]

def w(n):
    return struct.pack('<I', n & 4294967295)

def exercise(guests, lookup, out, only=None):
    out = _prepare(guests, lookup, out)
    rng = random.Random(9288205)
    counts = collections.Counter()
    records = []
    observations = {}

    def case(actions, fix=(), label='', malloc_reply=None, init_tables=True):
        if only and (not any((n in only for n, a in actions))):
            return
        arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
        glob = bytearray((rng.getrandbits(8) for _ in range(GS)))

        def put(at, data):
            region, start = (arena, BASE) if BASE <= at < BASE + SIZE else (glob, G)
            assert start <= at <= start + len(region) - len(data), (hex(at), len(data))
            region[at - start:at - start + len(data)] = data
        if init_tables:
            put(BASES, b''.join((w(POOL + 512 * i) for i in range(6))))
            put(OFFSETS, b''.join((w(i) for i in BYTE_OFFSETS)))
            put(BITS, b'\xff' * 31)
        for at, data in fix:
            put(at, data)
        results = []
        for index, g in enumerate(guests):
            r = g.remote
            r.write(BASE, arena)
            r.write(G, glob)
            events = []
            returns = []

            def malloc(remote, regs):
                reply = malloc_reply if malloc_reply is not None else POOL if regs[6] == 2560 else HEAP
                return (reply, {'kind': 'malloc-fixture', 'size': regs[6], 'return': hex(reply)})

            def free(remote, regs):
                return (305419896, {'kind': 'free-fixture', 'argument': hex(regs[6])})
            handlers = {lookup[index]['native_runtime_malloc']: malloc, lookup[index]['native_runtime_free']: free}
            states = []
            for name, args in actions:
                if name == 'write':
                    r.write(args[0], args[1])
                    returns.append(None)
                    continue
                value, calls = g.run(lookup[index][name], [a & 4294967295 for a in args], handlers=handlers)
                if name in ('native_gui_caption_free', 'native_gui_caption_pool_terminate'):
                    value = None
                returns.append(value)
                events += calls
                states.append({'return': value, 'events': calls, 'arena': r.read(BASE, SIZE).hex(), 'globals': r.read(G, GS).hex()})
            results.append({'returns': returns, 'events': events, 'states': states})
        if any((r != results[0] for r in results[1:])):
            report = {'label': label, 'actions': [(n, [a.hex() if isinstance(a, bytes) else a for a in args]) for n, args in actions], 'fix': [(hex(a), b.hex()) for a, b in fix], 'results': results}
            (out / 'first-difference.json').write_text(json.dumps(report, indent=2) + '\n')
            raise AssertionError(label)
        for name, args in actions:
            if name != 'write':
                counts[name] += 1
        records.append({'label': label, 'functions': [n for n, a in actions if n != 'write'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if label.startswith(('sequence-', 'quirk-', 'validation-')):
            observations[label] = {'returns': results[0]['returns'], 'events': results[0]['events']}
        if len(records) % 200 == 0:
            print('Caption cases passed', len(records), flush=True)

    def one(short, args, fix=(), label='', **kw):
        return case([('native_gui_' + short, args)], fix, label, **kw)
    for reply in [0, POOL, POOL + 4, BASE + 2048]:
        one('caption_pool_init', [], label=f'validation-init-{reply:x}', malloc_reply=reply, init_tables=False)
    for first in [0, POOL, HEAP, 4294967295]:
        one('caption_pool_terminate', [], [(BASES, w(first))], f'quirk-terminate-no-reset-{first:x}')
    for n in [-2147483648, -2, -1, 0, 1, 2, 3, 4, 7, 8, 15, 16, 31, 32, 63, 64, 65, 255, 2147483647]:
        for bitmap in [b'\x00' * 31, b'\xff' * 31]:
            for reply in [0, HEAP]:
                one('caption_alloc', [n], [(BITS, bitmap)], f'length-{n}-bits-{bitmap[0]}-reply-{reply:x}', malloc_reply=reply)
    for value in range(256):
        one('caption_alloc', [32], [(BITS, bytes([value]) + b'\x00' * 30)], f'bitmap-all-byte-values-{value:02x}')
    for group, stride in enumerate(STRIDES):
        blocks = 512 // stride
        length = LENGTHS[group]
        offset = BYTE_OFFSETS[group]
        for block in range(blocks):
            bitmap = bytearray(31)
            bitmap[offset + block // 8] = 128 >> block % 8
            one('caption_alloc', [length], [(BITS, bytes(bitmap))], f'all-blocks-alloc-{group}-{block}')
            for first in [0, 1, 255]:
                one('caption_free', [POOL + 512 * group + stride * block], [(BITS, bytes(31)), (POOL + 512 * group + stride * block, bytes([first]))], f'all-blocks-free-{group}-{block}-{first}')
    for address in [BASE + 256, POOL - 1, POOL + 2560, HEAP]:
        for first in [0, 1, 255]:
            one('caption_free', [address], [(address, bytes([first]))], f'quirk-heap-free-first-byte-{address:x}-{first}')
    one('caption_free', [34403276], label='quirk-empty-ROM-caption-free-noop')
    for group, stride in enumerate(STRIDES):
        count = 512 // stride
        length = LENGTHS[group]
        actions = [('native_gui_caption_pool_init', [])]
        actions += [('native_gui_caption_alloc', [length]) for _ in range(count + 1)]
        pointer = POOL + 512 * group + count // 2 * stride
        actions += [('write', [pointer, b'A\x00']), ('native_gui_caption_free', [pointer]), ('native_gui_caption_alloc', [length]), ('native_gui_caption_pool_terminate', [])]
        case(actions, label=f'sequence-exhaust-reuse-{group}')
    actions = [('native_gui_caption_pool_init', []), ('native_gui_caption_alloc', [0]), ('native_gui_caption_free', [34403276]), ('native_gui_caption_alloc', [1]), ('write', [POOL + 2048, b'a\x00']), ('native_gui_caption_free', [POOL + 2048]), ('native_gui_caption_alloc', [64]), ('write', [HEAP, b'b\x00']), ('native_gui_caption_free', [HEAP]), ('native_gui_caption_pool_terminate', []), ('native_gui_caption_pool_terminate', [])]
    case(actions, label='sequence-complete-lifetime-empty-pool-heap-repeat-termination')
    return _finish({'per_function': dict(counts), 'sequences_or_microcases': len(records), 'function_calls': sum(counts.values()), 'cases': records, 'observations': observations, 'scope': {'description': __doc__, 'allocator_fixture': True, 'all_arena_and_caption_globals_exact': True, 'C33_callee_saved_registers_SP_exact': True, 'internal_void_R4_not_asserted': ['native_gui_caption_free', 'native_gui_caption_pool_terminate'], 'invalid_NULL_unmapped_and_interior_pointer_hangs_not_executed': True, 'well_formed_pool_tables': True, 'new_safety_policy_changes': False, 'physical_device': False, 'NAND_opened': False, 'GUI_run': False}})
DATA = BASE + 256
HIGH = BASE + 15872
HEAP_GLOBALS = 36808592
ERRNO = 36078200

def exercise_real_heap(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    records = []
    sequences = []
    for order in [list(range(9)), list(reversed(range(9)))]:
        for g in guests:
            g.remote.write(BASE, b'\xa5' * SIZE)
            g.remote.write(G, b'Z' * GS)
            g.remote.write(HEAP_GLOBALS, bytes(20))
            g.remote.write(ERRNO, w(2779096485))
        allocated = []
        sequence = []

        def call(short, args):
            name = short if short.startswith('native_') else 'native_gui_' + short
            results = []
            for i, g in enumerate(guests):

                def wait(remote, regs):
                    return (0, {'kind': 'ROS-wait-fixture', 'args': list(regs[6:8])})

                def signal(remote, regs):
                    return (0, {'kind': 'ROS-signal-fixture', 'id': regs[6]})
                value, events = g.run(lookup[i][name], args, handlers={lookup[i]['native_ros_twai_sem']: wait, lookup[i]['native_ros_sig_sem']: signal})
                if name in ('native_gui_caption_free', 'native_gui_caption_pool_terminate', 'native_runtime_free'):
                    value = None
                results.append({'return': value, 'events': events, 'arena': g.remote.read(BASE, SIZE).hex(), 'caption_globals': g.remote.read(G, GS).hex(), 'heap_globals': g.remote.read(HEAP_GLOBALS, 20).hex(), 'errno': g.remote.read(ERRNO, 4).hex()})
            if not results[0] == results[1] == results[2]:
                (out / 'first-difference.json').write_text(json.dumps({'name': name, 'args': args, 'prior': sequence, 'results': results}, indent=2) + '\n')
                raise AssertionError(name)
            sequence.append({'name': name, 'args': args, 'return': results[0]['return'], 'events': results[0]['events']})
            records.append({'name': name, 'order': order, 'step': len(sequence) - 1, 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
            return results[0]['return']
        assert call('native_heap_init', [DATA, HIGH]) == 0
        assert call('caption_pool_init', []) == 1
        for n in [1, 4, 8, 16, 32, 63, 64, 65, 500]:
            pointer = call('caption_alloc', [n])
            assert pointer
            for g in guests:
                g.remote.write(BASE + 32, b'x\x00')
            assert call('native_runtime_strcpy', [pointer, BASE + 32]) == pointer
            allocated.append(pointer)
        for index in order:
            call('caption_free', [allocated[index]])
        empty = call('caption_alloc', [100])
        assert empty
        for g in guests:
            g.remote.write(empty, b'\x00')
        before = [g.remote.read(HEAP_GLOBALS, 20) for g in guests]
        call('caption_free', [empty])
        assert all((g.remote.read(HEAP_GLOBALS, 20) == old for g, old in zip(guests, before)))
        call('native_runtime_free', [empty])
        call('caption_pool_terminate', [])
        final = struct.unpack('<5I', guests[0].remote.read(HEAP_GLOBALS, 20))
        assert final == (DATA, HIGH, DATA, HIGH - 8, 0), final
        sequences.append({'order': order, 'calls': sequence, 'all_real_heap_allocations_released': True, 'empty_caption_free_preserved_heap_until_explicit_free': True})
    return _finish({'result': 'PASS', 'cases': records, 'per_function': dict(collections.Counter((r['name'] for r in records))), 'actions': len(records), 'sequences': sequences, 'factory_and_two_C_addresses_exact': True, 'actual_malloc_free_heap_split_coalesce_strings': True, 'allocator_fixture': False, 'string_fixture': False, 'ROS_semaphore_wait_signal_only_fixtures': True, 'all_heap_caption_arena_bytes_exact': True, 'internal_void_R4_not_asserted': True, 'scope': {'NAND_opened': False, 'GUI_run': False, 'physical_device': False, 'actual_heap_and_strings': True, 'boundary_fixtures': ['native_ros_twai_sem', 'native_ros_sig_sem']}})
