"""7956 special-ABI primitives plus 1190 real C-caller cases; no PC bridge.

Guest lifetime/module loading and transport belong to the orchestrator.
The special helper contract compares every architectural register, including
R5/ALR/AHR/PSR/R8/R9; the two real C callers use their existing normal C ABI.
"""
from integer_oracle_common import *
FAMILY_FUNCTIONS=tuple(n for n,a,b,s in ROWS)
VOID_CONTRACTS=()
EXTRA_EXERCISES=('exercise_actual_callers',)
EXPECTED_COUNTS={'exercise':{'cases':7956,'function_calls':7956},'exercise_actual_callers':{'cases':1190,'function_calls':1190}}
def _exercise_primitives(guests, lookup, out, quick=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(9288341)
    records = []
    counts = collections.Counter()
    boundary = [0, 1, 2, 3, 7, 8, 15, 16, 31, 32, 255, 256, 32767, 32768, 2147483647, 2147483648, 4294967294, 4294967295]
    inputs = [(a, b, 16, 'extreme-cross') for a in boundary for b in boundary]
    if not quick:
        inputs += [(a & 4294967295, b & 4294967295, 1823, 'signed-small') for a in range(-8, 9) for b in range(-8, 9)]
        inputs += [(rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(16), 'random') for _ in range(1024)]
        for bit in range(32):
            x = 1 << bit
            inputs += [(a & 4294967295, b & 4294967295, 127, 'power-boundary') for a, b in [(x, x), (x - 1, x), (x + 1, x), (-x, x), (x, -x), (x, 0), (x, 1), (x, -1)]]
        inputs += [(a & 4294967295, b & 4294967295, p, 'PSR-cross') for p in [0, 1, 2, 4, 8, 15, 64, 127, 16, 1823, 2047, 65535] for a, b in [(7, 3), (-7, 3), (7, -3), (-7, -3), (0, 0), (7, 0), (-7, 0), (2147483648, -1)]]
    for name, start, end, signed in ROWS:
        for number, (a, b, psr, label) in enumerate(inputs):
            values = [rng.getrandbits(32) for _ in range(21)]
            values[17] = psr
            expected = golden(name, a, b, values)
            results = [invoke(g, lookup[i][name], [a, b], values) for i, g in enumerate(guests)]
            if any((r != results[0] for r in results[1:])) or results[0]['registers'] != expected:
                (out / 'integer-first-difference.json').write_text(json.dumps({'name': name, 'index': number, 'label': label, 'a': hex(a), 'b': hex(b), 'PSR': hex(psr), 'before': list(map(hex, values)), 'expected': list(map(hex, expected)), 'results': results}, indent=2) + '\n')
                raise AssertionError(name + ' ' + str(number) + ' ' + label)
            counts[name] += 1
            records.append({'function': name, 'label': f'{label}-{number}', 'a': hex(a), 'b': hex(b), 'psr': hex(psr), 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
            if len(records) % 500 == 0:
                print('Integer full-register three-way PASS', len(records), flush=True)
    return {'per_function': dict(counts), 'cases': records, 'scope': {'all_21_registers_exact': True, 'R4_R5_ALR_AHR_PSR_and_R8_R9_exact': True, 'callee_saved_general_and_input_registers_exact': True, 'active_caller_stack_and_independent_RAM_canaries_exact': True, 'callee_inactive_stack_not_memory_output': True, 'callee_stack_bounded_below_256_bytes': True, 'zero_divisors_executed_without_traps': True, 'INT_MIN_minus_one_wrap_executed': True, 'Python_math_expected_results_independent_of_C': True, 'original_entry_fallback_guards_in_C_guests': True, 'NAND_opened': False, 'GUI_run': False, 'physical_device': False}}

BASE=0x2742000;SIZE=0x2000;POOL=BASE+0x200;ARENA=BASE+0x400;RING=BASE+0x800;QUEUE=0x2293138

def _exercise_edges(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    rng = random.Random(9288343)
    counts = collections.Counter()
    records = []

    def word(v):
        return struct.pack('<I', v & 4294967295)

    def one(name, args, label, writes):
        arena = bytes((rng.getrandbits(8) for _ in range(SIZE)))
        queue = bytes((rng.getrandbits(8) for _ in range(160)))
        results = []
        for i, g in enumerate(guests):
            r = g.remote
            r.write(BASE, arena)
            r.write(QUEUE, queue)
            for at, data in writes:
                r.write(at, data)
            value, events = g.run(lookup[i][name], args)
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'queue': r.read(QUEUE, 160).hex()})
        if not results[0] == results[1] == results[2]:
            (out / 'edge-first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'args': args, 'results': results}, indent=2) + '\n')
            raise AssertionError(label)
        counts[name] += 1
        records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
    for unit in [0, 1, 8, 12, 2147483648, 4294967295]:
        for cursor in [0, 1, 7, 2147483647, 2147483648, 4294967294, 4294967295]:
            for delta in [-64, 0, 64]:
                header = ARENA + delta
                one('native_gui_block_free', [POOL, header + 4], f'pool-unit-{unit:x}-cursor-{cursor:x}-delta-{delta}', [(POOL, word(unit) + word(3) + word(cursor) + word(ARENA)), (header, word(2))])
    for capacity in [0, 1, 2147483648, 4294967295]:
        for write in [0, 1, 2147483647, 2147483648, 4294967295]:
            for read in [0, 1, 4294967295]:
                one('native_gui_PostMessage', [0, 307, 305419896, 2309737967], f'queue-{capacity:x}-{read:x}-{write:x}', [(QUEUE, b''.join((word(v) for v in [287454020, 0, 0, 0, RING, capacity, read, write])))])
    return {'per_function': dict(counts), 'cases': records, 'scope': {'zero_divisors_and_negative_bit_patterns_reach_actual_recovered_C_helpers': True, 'legacy_signed_divide_name_keeps_unsigned_semantics': True, 'all_computed_ring_slots_remain_in_mapped_test_arena': True, 'full_arena_and_queue_bytes_exact': True, 'defined_return_events_and_callee_save_SP_exact': True, 'integer_bodies_not_trapped': True, 'C_guests_guard_original_integer_entries': True, 'no_shared_edits': True, 'NAND_opened': False, 'GUI_run': False}}

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    with integer_entry_guards(guests):result=_exercise_primitives(guests,lookup,out,quick=False)
    return finish(result,7956,{'acceptance_class':'special-ABI primitive equality','caller_owns_guests_and_loading':True,'no_PC_transfer_bridge':True})

def exercise_actual_callers(guests,lookup,out):
    from test_gui_dispatch import exercise as dispatch
    from test_gui_consumer import exercise as consumer
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    assert len(guests)==len(lookup)==3
    with integer_entry_guards(guests):
        groups={'PostMessage':dispatch(guests,lookup,out,only={'native_gui_PostMessage'}),
                'block_free':consumer(guests,lookup,out,only={'native_gui_block_free'}),
                'mapped_edges':_exercise_edges(guests,lookup,out)}
    counts=collections.Counter();records=[]
    for name,expected in [('PostMessage',938),('block_free',66),('mapped_edges',186)]:
        result=groups[name];assert len(result['cases'])==sum(result['per_function'].values())==expected
        counts.update(result['per_function']);records.extend({**r,'batch':name}for r in result['cases'])
    return finish({'per_function':dict(counts),'cases':records},1190,{'acceptance_class':'actual linked C callers','no_PC_transfer_bridge':True,'integer_algorithm_fixtures':False,'normal_C_ABI_checks_retained':True,'actual_linked_C_callers':['native_gui_PostMessage','native_gui_block_free']})
