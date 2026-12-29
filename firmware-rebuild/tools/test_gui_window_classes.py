"""Private complete class-family oracle: factory / linked C / relocated C.

Class policy and string/ctype helpers execute. Allocator and widget bootstrap
bodies are explicit fixtures. Public wrappers execute real SendMessage and
their real registry backend through a narrow desktop-message tail bridge.
Inactive caller-stack scratch is initialized to zero, not compared; this
provides the factory's otherwise uninitialized byte after strncpy(...,15).
The 15-byte name case therefore has this explicit stack input restriction."""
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
FAMILY_FUNCTIONS = ('native_gui_class_family_init', 'native_gui_class_family_terminate', 'native_gui_class_lookup', 'native_gui_class_info', 'native_gui_class_register', 'native_gui_class_unregister', 'native_gui_class_clear_all', 'native_gui_GetClassName', 'native_gui_RegisterWindowClass', 'native_gui_UnregisterWindowClass', 'native_runtime_toupper')
VOID_CONTRACTS = ()
EXPECTED_COUNTS = {'exercise': {'cases': 770, 'function_calls': 770}, 'exercise_safe_termination': {'cases': 186, 'function_calls': 186, 'intentional_differences': 2}, 'exercise_registration_length': {'cases': 6, 'function_calls': 6}}
EXTRA_EXERCISES = ('exercise_safe_termination', 'exercise_registration_length')
BASE = 41156608
SIZE = 12288
G = 36250880
GS = 256
BUCKETS = 36250912
NAME = BASE + 256
DESC = BASE + 512
WINDOW = BASE + 768
NODES = [BASE + 1536 + 64 * i for i in range(6)]
NEW = BASE + 4096

def w(n):
    return struct.pack('<I', n & 4294967295)

def _bootstrap_targets(mapping, stage, native_table):
    """Prefer the exact registered C function. Legacy partial profiles may have aliases."""
    kinds=('static','button','edit','progressbar','listbox','multiedit','toolbar','combobox','treeview','gif')
    action={'init':'register','end':'unregister'}[stage]
    if len(native_table)!=len(kinds):
        raise ValueError('window class fixture count')
    result=[]
    for i,(kind,native) in enumerate(zip(kinds,native_table)):
        name='native_gui_'+kind+'_'+action
        alias='native_gui_class_widget_'+stage+'_'+str(i)
        if alias in mapping and name in mapping and mapping[alias]!=mapping[name]:
            raise ValueError('inconsistent class binding '+name)
        result.append(mapping.get(name,mapping.get(alias,native)))
    return result

def cstr(s):
    return s.encode('latin1') + b'\x00'
from test_system_c import RET
from contextlib import contextmanager

@contextmanager
def _preserve_stack_inputs(guests):
    sentinel = object()
    saved = [(g, getattr(g, 'stack_fill', sentinel), getattr(g, 'stack_patches', sentinel)) for g in guests]
    try:
        yield
    finally:
        for g, fill, patches in saved:
            for key, value in [('stack_fill', fill), ('stack_patches', patches)]:
                if value is sentinel:
                    if hasattr(g, key):
                        delattr(g, key)
                else:
                    setattr(g, key, value)

def _invoke_registry(self, address, args, handlers):
    r = self.remote
    r.write(STACK - 2048, bytes([getattr(self, 'stack_fill', 0)]) * 3072)
    for offset, data in getattr(self, 'stack_patches', []):
        r.write(STACK + offset, data)
    v = [324508639 ^ i * 16843009 for i in range(21)]
    v[6:10] = list(args) + [0] * (4 - len(args))
    v[15] = 0
    v[16] = address
    v[17] = 0
    v[18] = STACK
    r.write(STACK, w(STOP))
    r.write(RET, bytes.fromhex('4006'))
    r.setregs(v)
    for at in handlers:
        assert r.command(f'Z0,{at:x},2') == 'OK'
    events = []
    try:
        for _ in range(300):
            result = r.command('c')
            assert result.startswith(('T05', 'S05')), result
            after = r.regs()
            if after[16] == STOP:
                break
            assert after[16] in handlers, ('unexpected stop', hex(after[16]))
            reply, event = handlers[after[16]](r, after)
            events.append(event)
            if isinstance(reply, dict):
                after[16] = reply['tail']
                after[6:10] = reply['args'] + [0] * (4 - len(reply['args']))
            else:
                after[4] = reply & 4294967295
                after[16] = RET
            r.setregs(after)
        else:
            raise AssertionError('fixture event budget exceeded')
    finally:
        for at in handlers:
            assert r.command(f'z0,{at:x},2') == 'OK'
    assert after[16] == STOP
    assert after[:4] == v[:4] and after[15] == 0 and (after[18] == STACK + 4), 'C33 saved-register/SP ABI'
    return (after[4], events)

def exercise(guests, lookup, out, only=None, supplement_only=False):
    out = _prepare(guests, lookup, out)
    counts = collections.Counter()
    records = []
    rng = random.Random(9288201)
    phase = 'baseline'
    quirks = {}
    bootstrap_tables = {'init': [33644834, 33597856, 33608696, 33643314, 33613702, 33623208, 33646698, 33603868, 33649020, 33793186], 'end': [33644894, 33597916, 33608798, 33643372, 33613760, 33623310, 33646758, 33603926, 33649078, 33793246]}

    def case(actions, fix=(), label='', malloc_fail=False, malloc_at=NEW, poison_free=False, init_failure=None, widget_reply=1):
        if supplement_only and phase != 'supplement':
            return
        if only and (not any((n in only for n, args in actions))):
            return
        arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
        glob = bytearray((rng.getrandbits(8) for _ in range(GS)))

        def put(at, data):
            a, start = (arena, BASE) if BASE <= at < BASE + SIZE else (glob, G)
            assert start <= at <= start + len(a) - len(data), (hex(at), len(data))
            a[at - start:at - start + len(data)] = data
        put(BUCKETS, bytes(104))
        put(NAME, cstr('Alpha'))
        put(DESC, w(NAME) + w(31) + w(305419896) + w(2271560481) + w(33606398) + w(2864434397))
        for node in NODES:
            put(node, bytes(40))
        for at, data in fix:
            put(at, data)
        all_results = []
        for index, g in enumerate(guests):
            r = g.remote
            r.write(BASE, arena)
            r.write(G, glob)
            allocations = [0]

            def malloc(remote, regs):
                at = 0 if malloc_fail else malloc_at + allocations[0] * 64
                allocations[0] += 1
                return (at, {'kind': 'malloc-fixture', 'size': regs[6], 'return': hex(at)})

            def free(remote, regs):
                at = regs[6]
                if poison_free and at:
                    remote.write(at + 36, w(0))
                return (0, {'kind': 'free-fixture', 'argument': hex(at), 'poisoned_next': bool(poison_free and at)})

            def bridge(remote, regs):
                hwnd, msg, wp, lp = regs[6:10]
                assert hwnd == 0, (hwnd, msg)
                routes = {359: ('class_register', [lp]), 360: ('class_unregister', [lp]), 363: ('class_lookup', [lp]), 364: ('class_info', [wp, lp])}
                short, args = routes[msg]
                return ({'tail': lookup[index]['native_gui_' + short], 'args': args}, {'kind': 'desktop-class-tail-bridge', 'message': hex(msg), 'WP': wp, 'LP': hex(lp)})
            handlers = {lookup[index]['native_runtime_malloc']: malloc, lookup[index]['native_runtime_free']: free, lookup[index].get('native_gui_desktop_proc', 33776920): bridge}
            for stage, table in bootstrap_tables.items():
                for no, at in enumerate(_bootstrap_targets(lookup[index], stage, table)):

                    def widget(remote, regs, stage=stage, no=no):
                        heads = struct.unpack('<26I', remote.read(BUCKETS, 104))
                        reply = 0 if stage == 'init' and init_failure == no else widget_reply
                        return (reply & 4294967295, {'kind': 'widget-bootstrap-fixture', 'stage': stage, 'index': no, 'return': reply, 'roots_zero': not any(heads)})
                    handlers[at] = widget
            result = []
            for name, args in actions:
                value, events = _invoke_registry(g, lookup[index][name], [a & 4294967295 for a in args], handlers)
                result.append({'function': name, 'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'globals': r.read(G, GS).hex()})
            all_results.append(result)
        if any((result != all_results[0] for result in all_results[1:])):
            report = {'label': label, 'actions': actions, 'fix': [(hex(a), b.hex()) for a, b in fix], 'options': {'malloc_fail': malloc_fail, 'malloc_at': hex(malloc_at), 'poison_free': poison_free, 'init_failure': init_failure, 'widget_reply': widget_reply}, 'results': all_results}
            (out / 'first-difference.json').write_text(json.dumps(report, indent=2) + '\n')
            raise AssertionError(label + '; see first-difference.json')
        for (name, args), result in zip(actions, all_results[0]):
            counts[name] += 1
            records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()})
        if label.startswith('quirk-'):
            quirks[label] = [{'return': r['return'], 'events': r['events'], 'bucket_A': r['globals'][(BUCKETS - G) * 2:(BUCKETS - G + 4) * 2]} for r in all_results[0]]
        if sum(counts.values()) % 100 == 0:
            print('Class cases passed', sum(counts.values()), flush=True)

    def one(short, args, fix=(), label='', **kw):
        return case([('native_gui_' + short, args)], fix, label, **kw)

    def node(at, name, next_=0, count=0):
        return (at, cstr(name).ljust(16, b'\x00') + w(286331153) + w(572662306) + w(33585015) + w(1145324612) + w(count) + w(next_))
    for value in list(range(256)) + [-2147483648, -257, -256, -1, 256, 511, 2147483647]:
        case([('native_runtime_toupper', [value])], label=f'toupper-{value}')
    for text in ['', '1BAD', '_BAD', 'ALPHA', 'alpha', 'AlPhA', 'ALP', 'A' * 14, 'A' * 15, 'A' * 16, 'Zebra', 'ÿBAD']:
        for nodes in [[], [('ALPHA', 0)], [('ALPHA', 0), ('AZURE', 0)]]:
            fix = [(NAME, cstr(text))]
            if nodes:
                fix.append((BUCKETS, w(NODES[0])))
            for i, (name, count) in enumerate(nodes):
                fix.append(node(NODES[i], name, NODES[i + 1] if i + 1 < len(nodes) else 0, count))
            if len(text) <= 15:
                one('class_lookup', [NAME], fix, f"lookup-{text.encode('latin1').hex()}-{len(nodes)}")
                one('class_unregister', [NAME], fix, f"unregister-{text.encode('latin1').hex()}-{len(nodes)}")
            for fail in [False, True]:
                one('class_register', [DESC], fix, f"register-{text.encode('latin1').hex()}-{len(nodes)}-{fail}", malloc_fail=fail)
    one('class_lookup', [0], label='lookup-null')
    one('class_unregister', [0], label='unregister-null')
    for names in [('ALPHA',), ('AZURE',), ('ALPHA', 'AZURE'), ('AZURE', 'ALPHA'), ('ALPHA', 'ALPHA'), ('ALPHA', 'ALPHA', 'AZURE')]:
        for count in [0, 1, 4294967295]:
            fix = [(BUCKETS, w(NODES[0]))]
            for i, name in enumerate(names):
                fix.append(node(NODES[i], name, NODES[i + 1] if i + 1 < len(names) else 0, count))
            one('class_unregister', [NAME], fix, 'quirk-unregister-' + ','.join(names) + '-' + str(count))
    for operation in [0, 1, 2, 3, 4294967295]:
        for mask in range(32):
            one('class_info', [operation, DESC], [(BUCKETS, w(NODES[0])), node(NODES[0], 'ALPHA'), (DESC + 4, w(mask))], f'info-{operation}-{mask}')
    one('class_info', [1, DESC], label='info-missing')
    for offset in [8, 12, 16, 20]:
        for operation in [1, 2]:
            for mask in [1, 4, 8, 16, 31]:
                at = NODES[0] + offset
                one('class_info', [operation, at], [(BUCKETS, w(NODES[0])), node(NODES[0], 'ALPHA'), (at, w(NAME) + w(mask) + w(273) + w(546) + w(819) + w(1092))], f'info-alias-{offset}-{operation}-{mask}')
    one('class_register', [DESC], label='register-output-alias-descriptor', malloc_at=DESC)
    for size in range(5):
        for poison in [False, True]:
            fix = []
            if size:
                fix.append((BUCKETS, w(NODES[0])))
            for i in range(size):
                fix.append(node(NODES[i], 'ALPHA', NODES[i + 1] if i + 1 < size else 0))
            one('class_clear_all', [], fix, f'quirk-clear-{size}-{poison}', poison_free=poison)
    for failure in [None] + list(range(10)):
        for reply in [1, -1, 2147483648]:
            one('class_family_init', [], [(BUCKETS, b'\xff' * 104)], f'bootstrap-init-{failure}-{reply}', init_failure=failure, widget_reply=reply)
    for reply in [0, 1, -1]:
        one('class_family_terminate', [], label=f'bootstrap-end-{reply}', widget_reply=reply)
    for kind in [0, 17, 18, 19, 32768, 65535]:
        one('GetClassName', [WINDOW], [(WINDOW + 2, struct.pack('<H', kind)), (WINDOW + 216, w(NODES[0]))], f'classname-kind-{kind}')
    one('GetClassName', [0], label='classname-desktop')
    for public in ['RegisterWindowClass', 'UnregisterWindowClass', 'GetWindowClassInfo', 'SetWindowClassInfo']:
        for present in [False, True]:
            fix = [(BUCKETS, w(NODES[0])), node(NODES[0], 'ALPHA')] if present else []
            one(public, [NAME if public == 'UnregisterWindowClass' else DESC], fix, f'public-through-backend-{public}-{present}')
    actions = [('native_gui_class_register', [DESC]), ('native_gui_class_lookup', [NAME]), ('native_gui_GetWindowClassInfo', [DESC]), ('native_gui_SetWindowClassInfo', [DESC]), ('native_gui_class_unregister', [NAME]), ('native_gui_class_clear_all', [])]
    case(actions, label='stateful-register-query-set-unregister-clear')
    phase = 'supplement'
    for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
        text = letter + 'lpha'
        stored = letter + 'LPHA'
        other = letter + 'ZURE'
        bucket = BUCKETS + 4 * (ord(letter) - 65)
        one('class_register', [DESC], [(NAME, cstr(text))], f'all-buckets-register-{letter}')
        one('class_lookup', [NAME], [(NAME, cstr(text)), (bucket, w(NODES[0])), node(NODES[0], stored)], f'all-buckets-lookup-{letter}')
        one('UnregisterWindowClass', [NAME], [(NAME, cstr(text)), (bucket, w(NODES[0])), node(NODES[0], other)], f'all-buckets-public-unregister-success-{letter}')
    for poison in [False, True]:
        fix = []
        for i, letter in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            at = BASE + 1536 + 64 * i
            fix.extend([(BUCKETS + 4 * i, w(at)), node(at, letter + 'LPHA')])
        one('class_clear_all', [], fix, f'all-buckets-clear-{poison}', poison_free=poison)
    scope = {'description': __doc__, 'allocator_fixture': True, 'widget_constructor_destructor_fixture': True, 'public_SendMessage_executed': True, 'desktop_class_messages_tail_bridge': True, 'class_backends_not_fixtures': True, 'string_and_ctype_algorithms_real': True, 'all_arena_and_bucket_global_bytes_exact': True, 'callee_saved_registers_SP_exact': True, 'inactive_stack_input': 'zeroed before every invocation; native copy[15] has no explicit terminator', 'names_longer_than_15_tested_only_for_register': True, 'arbitrary_uninitialized_stack_for_15byte_lookup_not_proven': True, 'physical_device': False, 'NAND_opened': False, 'GUI_run': False, 'complete_system_recovered': False}
    return _finish({'per_function': dict(counts), 'cases': records, 'scope': scope, 'quirk_observations': quirks})

def exercise_safe_termination(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    records = []
    differences = []

    def one(short, length, fill=0, factory_tail=0, expected_equal=True):
        text = 'A' + 'a' * (length - 1) if length else ''
        arena = bytearray(b'\xa5' * SIZE)
        glob = bytearray(b'Z' * GS)

        def put(at, data):
            a, start = (arena, BASE) if BASE <= at < BASE + SIZE else (glob, G)
            a[at - start:at - start + len(data)] = data
        put(BUCKETS, bytes(104))
        put(BUCKETS, w(NODES[0]))
        put(NAME, cstr(text))
        put(DESC, w(NAME) + w(31) + w(1) + w(2) + w(3) + w(4))
        for node, name, next_ in [(NODES[0], text.upper(), NODES[1]), (NODES[1], 'AZZZ', 0)]:
            put(node, cstr(name).ljust(16, b'\x00') + w(17) + w(34) + w(33585015) + w(68) + w(0) + w(next_))
        args = [NAME] if short in ('class_lookup', 'class_unregister', 'UnregisterWindowClass') else [1, DESC] if short == 'class_info' else [DESC]
        name = 'native_gui_' + short
        results = []
        for index, g in enumerate(guests):
            g.stack_fill = fill
            g.stack_patches = []
            if index == 0 and factory_tail:
                assert short in ('class_lookup', 'class_unregister')
                g.stack_patches = [(-9 if short == 'class_lookup' else -17, bytes([factory_tail]))]
            r = g.remote
            r.write(BASE, arena)
            r.write(G, glob)

            def free(remote, regs):
                return (0, {'kind': 'free-fixture', 'argument': hex(regs[6])})

            def bridge(remote, regs):
                hwnd, msg, wp, lp = regs[6:10]
                assert hwnd == 0
                short_, a = {360: ('class_unregister', [lp]), 364: ('class_info', [wp, lp])}[msg]
                return ({'tail': lookup[index]['native_gui_' + short_], 'args': a}, {'kind': 'desktop-class-tail-bridge', 'message': hex(msg), 'WP': wp, 'LP': hex(lp)})
            value, events = _invoke_registry(g, lookup[index][name], args, {lookup[index]['native_runtime_free']: free, lookup[index].get('native_gui_desktop_proc', 33776920): bridge})
            results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'globals': r.read(G, GS).hex()})
        equal = all((r == results[0] for r in results[1:]))
        label = f'{short}-length-{length}-stack-{fill:02x}-factory-tail-{factory_tail:02x}'
        record = {'label': label, 'function': name, 'length': length, 'inactive_stack_fill': fill, 'factory_tail': factory_tail, 'three_way_equal': equal}
        if expected_equal:
            if not equal:
                (out / 'unexpected-difference.json').write_text(json.dumps({'case': record, 'results': results}, indent=2) + '\n')
                raise AssertionError(label)
            record['digest'] = hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()
            records.append(record)
        else:
            assert not equal and results[1] == results[2], label
            record['results'] = results
            differences.append(record)
    with _preserve_stack_inputs(guests):
        functions = ['class_lookup', 'class_unregister', 'class_info', 'GetWindowClassInfo', 'SetWindowClassInfo', 'UnregisterWindowClass']
        for length in range(15):
            for fill in [165, 255]:
                for short in functions:
                    one(short, length, fill)
        for short in functions:
            one(short, 15, 0)
        for short in ['class_lookup', 'class_unregister']:
            one(short, 15, 0, ord('X'), expected_equal=False)
    result = {'result': 'NARROW_EQUALITY_PASSED_WITH_INTENTIONAL_DIFFERENCES', 'cases': records, 'per_function': dict(collections.Counter((r['function'] for r in records))), 'equal_cases': len(records), 'strict_0_to_14_byte_cases': sum((r['length'] <= 14 for r in records)), '15_byte_zero_factory_tail_cases': sum((r['length'] == 15 for r in records)), 'intentional_nonzero_tail_differences': len(differences), 'intentional_differences': differences, 'scope': {'all_arena_and_bucket_bytes_events_returns_exact_for_equal_cases': True, 'callee_saved_registers_SP_exact': True, 'allocator_free_fixture': True, 'desktop_class_tail_bridge': True, 'NAND_opened': False, 'GUI_run': False, '15_byte_arbitrary_old_tail_equivalence': False, 'safety_variant_is_an_explicit_behavior_correction': True, 'SDK_independent_legal_max_not_documented_in_supplied_headers': True}}
    return _finish(result)

def exercise_registration_length(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    records = []
    with _preserve_stack_inputs(guests):
        for g in guests:
            g.stack_fill = 165
            g.stack_patches = []
        for length in [0, 1, 14, 15, 16, 31]:
            text = b'A' * length + b'\x00'
            arena = bytearray(SIZE)
            arena[NAME - BASE:NAME - BASE + len(text)] = text
            arena[DESC - BASE:DESC - BASE + 24] = w(NAME) + w(31) + w(1) + w(2) + w(3) + w(4)
            results = []
            for i, g in enumerate(guests):
                r = g.remote
                r.write(BASE, arena)
                r.write(G, bytes(GS))

                def malloc(remote, regs):
                    return (NEW, {'kind': 'malloc-fixture', 'size': regs[6]})
                value, events = _invoke_registry(g, lookup[i]['native_gui_class_register'], [DESC], {lookup[i]['native_runtime_malloc']: malloc})
                results.append({'return': value, 'events': events, 'arena': r.read(BASE, SIZE).hex(), 'globals': r.read(G, GS).hex()})
            assert results[0] == results[1] == results[2]
            expected = (-8 if length == 0 else -9 if length >= 16 else 0) & 4294967295
            assert results[0]['return'] == expected
            records.append({'length': length, 'return': hex(expected), 'events': results[0]['events'], 'three_way_equal': True, 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
    for row in records:
        row['function'] = 'native_gui_class_register'
        row['label'] = 'registration-length-' + str(row['length'])
    return _finish({'result': 'PASS', 'cases': records, 'per_function': {'native_gui_class_register': len(records)}, 'factory_registration_limit_observed_bytes': 15, 'SDK_independent_legal_max_not_documented_in_supplied_headers': True, 'safety_lookup_tail_policy_not_hidden_by_this_probe': True, 'scope': {'physical_device': False, 'NAND_opened': False}, 'probe_record_schema': 'length/return/events/digest retained; function label added below'})
