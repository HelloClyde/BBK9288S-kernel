"""Private full-family oracle; no canonical transport/tool/profile changes."""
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
FAMILY_FUNCTIONS = ('native_gui_after_cleanup', 'native_gui_update_client_state', 'native_gui_backend_TrackPopupMenu', 'native_gui_backend_TrackMenuBar', 'native_gui_default_10_1f', 'native_gui_default_60_9f', 'native_gui_default_d0_ef', 'native_gui_default_140_16f')
VOID_CONTRACTS = ('native_gui_after_cleanup',)
EXPECTED_COUNTS = {'exercise': {'cases': 214, 'function_calls': 214}}
EXTRA_EXERCISES = ()
BASE = 41156608
SIZE = 20480
MAIN = BASE
OTHER = BASE + 256
CHILD = [BASE + 512 + 256 * i for i in range(3)]
MENU = BASE + 1536
ITEM = BASE + 1792
QUEUE = BASE + 4096
RING = BASE + 4608
ARENA = BASE + 8192
NOTIFY = BASE + 12288
CALLBACK = 41745920
DESKTOP = 33776920
GB = 36253440
GZ = 2304
FORWARD = 37225032
INSTANT = 36254444
POOL = 36253496
NPOOL = 36255496
HOOKS = {'GetMenu': 33732270, 'GetMenuItem': 33731542, 'GetMenuItemRect': 33732908, 'ClientToScreen': 33754150, 'GetMetric': 33750508, 'SetMenuItemState': 33733270, 'WindowChanged': 33723124}

def word(x):
    return struct.pack('<I', x & 4294967295)

def words(*x):
    return struct.pack('<' + 'I' * len(x), *[n & 4294967295 for n in x])

def exercise(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    look = lookup
    counts = collections.Counter()
    records = []
    rng = random.Random(9288198)
    state = None

    def fresh():
        raw = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
        glob = bytearray((rng.getrandbits(8) for _ in range(GZ)))
        forward = bytearray((rng.getrandbits(8) for _ in range(32)))
        zero = bytearray(256)

        def put(at, b):
            buf, start = (raw, BASE) if BASE <= at < BASE + SIZE else (glob, GB) if GB <= at < GB + GZ else (forward, FORWARD) if FORWARD <= at < FORWARD + 32 else (zero, 0)
            assert start <= at <= start + len(buf) - len(b), (hex(at), len(b))
            buf[at - start:at - start + len(b)] = b
        for at, kind in [(MAIN, 17), (OTHER, 17), *[(c, 18) for c in CHILD]]:
            put(at, word(1 | kind << 16))
            put(at + 36, word(134283264))
            put(at + 48, word(MENU))
            put(at + 116, word(CALLBACK))
            put(at + 184, word(MAIN))
            put(at + 188, word(MAIN))
            put(at + 192, word(0))
            put(at + 196, word(0))
            put(at + 208, word(0))
            put(at + 220, word(QUEUE))
            put(at + 4, words(10, 20, 150, 220))
            put(at + 20, words(13, 25, 147, 217))
        put(MAIN + 192, word(CHILD[0]))
        put(MAIN + 196, word(CHILD[0]))
        for i, c in enumerate(CHILD):
            put(c + 208, word(CHILD[i + 1] if i < 2 else 0))
            put(c + 212, word(CHILD[i - 1] if i else 0))
        put(MENU, word(2))
        put(POOL, words(64, 16, 0, ARENA))
        put(ARENA, bytes(64 * 16))
        put(NPOOL, words(36, 16, 0, NOTIFY))
        put(NOTIFY, bytes(36 * 16))
        put(INSTANT, word(4660))
        q = words(0, 0, 0, 0, RING, 16, 0, 0) + bytes(128) + b'\xff\xff'
        put(QUEUE, q)
        put(36254008, q)
        put(FORWARD, words(CHILD[0], 564, 305419896, 2271560481) + bytes(16))
        return ([(BASE, raw), (GB, glob), (FORWARD, forward), (0, zero)], put)

    def one(name, args, label, fix=None, reset=True, mode=None, metric=11, missing=0, reply=2309737967, rect=(30, 40, 130, 140), delta=(100, -200), dlgcode=0):
        nonlocal state
        if reset:
            state, put = fresh()
            if fix:
                fix(put)
            for g in guests:
                for a, b in state:
                    g.remote.write(a, b)
        elif fix:
            for g in guests:
                fix(g.remote.write)
        results = []
        for i, g in enumerate(guests):
            r = g.remote

            def snapshot_context(remote, at):
                return remote.read(at, 52).hex()

            def callback(remote, v):
                win, msg, wp, lp = v[6:10]
                event = {'kind': 'callback', 'args': [win, msg, wp, lp]}
                value = reply
                if msg == 38:
                    event['args'] = [win, msg, 'outer-local', 'client-local']
                    event['outer'] = remote.read(wp, 16).hex()
                    event['client'] = remote.read(lp, 16).hex()
                    event['local_gap'] = lp - wp
                    assert lp - wp == 16
                    if mode == 'client-to-outer':
                        remote.write(lp, remote.read(wp, 16))
                    else:
                        remote.write(lp, words(2147483648, 4294967295, 2147483647, 305419896))
                    if mode == 'callback-window-alias':
                        remote.write(win + 20, words(91, 92, 93, 94))
                        remote.write(win + 4, words(11, 12, 13, 14))
                    if mode == 'outer-mutated':
                        remote.write(wp, words(21, 22, 23, 24))
                elif msg == 251:
                    event['args'] = [win, msg, wp, 'menu-context']
                    event['context'] = snapshot_context(remote, lp)
                    if mode == 'context-alias':
                        remote.write(lp + 32, word(OTHER))
                        remote.write(lp + 36, word(305419896))
                elif msg == 252:
                    if mode == 'prealloc-mutate':
                        remote.write(MENU, word(2))
                        remote.write(POOL + 8, word(2))
                elif msg == 244:
                    value = OTHER if mode == 'other-active' else MAIN
                elif msg == 290:
                    value = dlgcode
                    if mode == 'dlgcode-mutates-list':
                        remote.write(CHILD[1] + 36, word(201392128))
                        remote.write(CHILD[0] + 208, word(CHILD[2]))
                elif msg == 64 and mode == 'menu-callback-mutate':
                    remote.write(win + 48, word(0))
                    remote.write(FORWARD, words(CHILD[1], 565, 1, 2))
                return (value, event)

            def get_menu(remote, v):
                return (0 if missing == 1 else MENU, {'kind': 'GetMenu', 'args': [v[6]]})

            def get_item(remote, v):
                return (0 if missing == 2 else ITEM, {'kind': 'GetMenuItem', 'args': v[6:8]})

            def get_rect(remote, v):
                remote.write(v[8], words(*rect))
                return (2575857510, {'kind': 'GetMenuItemRect', 'args': [v[6], v[7], 'local-rect'], 'data': list(rect)})

            def screen(remote, v):
                x = struct.unpack('<I', remote.read(v[7], 4))[0]
                y = struct.unpack('<I', remote.read(v[8], 4))[0]
                remote.write(v[7], word(x + delta[0]))
                remote.write(v[8], word(y + delta[1]))
                return (4660, {'kind': 'ClientToScreen', 'args': [v[6], 'local-x', 'local-y'], 'pointer_gap': v[8] - v[7], 'input': [x, y], 'delta': list(delta)})

            def get_metric(remote, v):
                assert v[6] == 14
                return (metric & 4294967295, {'kind': 'GetMetric', 'args': [v[6]], 'value': metric & 4294967295})

            def set_state(remote, v):
                val = struct.unpack('<I', remote.read(INSTANT, 4))[0]
                if mode == 'mark-mutates-context':
                    remote.write(FORWARD, words(MAIN, v[7], v[8], val))
                return (2271560481, {'kind': 'SetMenuItemState', 'args': v[6:9], 'instant_paint': val})

            def changed(remote, v):
                val = struct.unpack('<I', remote.read(INSTANT, 4))[0]
                assert val == 1
                remote.write(FORWARD + 16, word(v[6] ^ 305419896))
                return (reply, {'kind': 'WindowChanged', 'args': [v[6]], 'instant_paint': val})
            handlers = {lookup[i].get('native_gui_desktop_proc', DESKTOP): callback, CALLBACK: callback, lookup[i].get('native_gui_backend_GetMenu', HOOKS['GetMenu']): get_menu, lookup[i].get('native_gui_backend_GetMenuItem', HOOKS['GetMenuItem']): get_item, lookup[i].get('native_gui_backend_GetMenuItemRect', HOOKS['GetMenuItemRect']): get_rect, lookup[i].get('native_gui_backend_ClientToScreen', HOOKS['ClientToScreen']): screen, lookup[i].get('native_gui_backend_GetMetric', HOOKS['GetMetric']): get_metric, lookup[i].get('native_gui_backend_SetMenuItemState', HOOKS['SetMenuItemState']): set_state, lookup[i].get('native_gui_backend_WindowChanged', HOOKS['WindowChanged']): changed}
            if i:

                def legacy_forbidden(remote, v):
                    raise AssertionError('retained original C-provider/new-family entry executed: ' + hex(v[16]))
                guarded = set(FAMILY_FUNCTIONS) | {'native_gui_SendMessage', 'native_gui_SendNotifyMessage', 'native_gui_internal_MainWindow', 'native_gui_internal_MessageQueue', 'native_gui_GetFocusChild', 'native_gui_GetNextDlgTabItem', 'native_gui_SetFocus', 'native_gui_IsMainWindow', 'native_gui_GetActiveWindow', 'native_gui_block_alloc', 'native_runtime_memcpy', 'native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc'}
                handlers.update({lookup[0][n]: legacy_forbidden for n in guarded})
            value, events = g.run(lookup[i][name], [a & 4294967295 for a in args], handlers=handlers)
            if name == 'native_gui_after_cleanup':
                value = None
            results.append({'return': value, 'events': events, 'memory': [r.read(a, n).hex() for a, n in [(BASE, SIZE), (GB, GZ), (FORWARD, 32), (0, 256)]]})
        if results[1:] != [results[0]] * 2:
            diffs = []
            for i in [1, 2]:
                for k, (at, _) in enumerate([(BASE, SIZE), (GB, GZ), (FORWARD, 32), (0, 256)]):
                    a, b = map(bytes.fromhex, [results[0]['memory'][k], results[i]['memory'][k]])
                    diffs.extend(({'implementation': i, 'at': hex(at + j), 'factory': a[j], 'C': b[j]} for j in range(len(a)) if a[j] != b[j]))
            (out / 'first-difference.json').write_text(json.dumps({'name': name, 'args': args, 'label': label, 'mode': mode, 'diffs': diffs[:80], 'results': results}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label + '; see first-difference.json')
        counts[name] += 1
        records.append({'function': name, 'label': label, 'arguments': args, 'events': results[0]['events'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 50 == 0:
            print('Core cases passed:', len(records), flush=True)
    for n in ['native_gui_default_60_9f', 'native_gui_default_d0_ef']:
        for msg in [0, 96, 102, 159, 208, 239, 4294967295]:
            one(n, [4294967295, msg, 2147483648, 305419896], 'zero-return-' + hex(msg))
    for args in [(0, 0, 0, 0), (CHILD[0], 322, 2147483648, 4294967295), (4294967295, 4294967295, 4294967295, 4294967295)]:
        one('native_gui_after_cleanup', args, 'setter-word-preservation')
    for ret in [0, 1, 4294967295]:
        for mode in [None, 'client-to-outer', 'callback-window-alias', 'outer-mutated']:
            one('native_gui_update_client_state', [MAIN], f'client-snapshot-{ret}-{mode}', reply=ret, mode=mode)
    for kind in [0, 1, 2, 65535]:
        for owner in [0, MAIN, 305419896, 4294967295]:
            one('native_gui_backend_TrackPopupMenu', [MENU, 2271560481, -2147483648, 2147483647, owner], f'popup-kind-{kind}-owner-{owner:x}', fix=lambda put, k=kind: put(MENU, word(k)))
    for mode in ['prealloc-mutate', 'context-alias']:
        one('native_gui_backend_TrackPopupMenu', [MENU, 4294967295, -1, 32768, OTHER], mode, mode=mode)
    for missing in [0, 1, 2]:
        for index in [-2147483648, -1, 0, 1, 2147483647]:
            one('native_gui_backend_TrackMenuBar', [MAIN, index], f'menu-{missing}-{index}', missing=missing)
    for metric in [0, 1, 2, -1, -2147483648, 2147483647]:
        for rect in [(0, 1, 2, 3), (-2147483648, 0, 0, 2147483647)]:
            one('native_gui_backend_TrackMenuBar', [MAIN, -1], f'metric-{metric}-{rect}', metric=metric, rect=rect)
    for mode in ['mark-mutates-context', 'menu-callback-mutate', 'context-alias']:
        one('native_gui_backend_TrackMenuBar', [MAIN, 3], mode, mode=mode)
    for msg in list(range(16, 32)) + [0, 4294967295]:
        for window in [MAIN, CHILD[0], 0]:
            one('native_gui_default_10_1f', [window, msg, 2882400001, 2147516416], f'key-route-{window:x}-{msg:x}')
    for focused in [0, *CHILD]:
        for code in [0, 2, 4294967295]:
            one('native_gui_default_10_1f', [MAIN, 16, 15, 0], f'Tab-{focused:x}-{code}', fix=lambda put, f=focused: put(MAIN + 196, word(f)), dlgcode=code)
    for count in [0, 1, 2, 3]:
        for menu in [0, MENU]:

            def chain(put, count=count, menu=menu):
                put(MAIN + 192, word(CHILD[0] if count else 0))
                put(MAIN + 48, word(menu))
                put(MAIN + 196, word(CHILD[0] if count else 0))
                for i in range(count):
                    put(CHILD[i] + 208, word(CHILD[i + 1] if i + 1 < count else 0))
            one('native_gui_default_10_1f', [MAIN, 16, 15, 0], f'Tab-count-{count}-menu-{menu:x}', fix=chain)
    for styles in [(0, 0, 134283264), (201392128, 134283264, 134283264), (134217728, 134217728, 134283264), (0, 0, 0)]:

        def styles_fix(put):
            for c, style in zip(CHILD, styles):
                put(c + 36, word(style))
        one('native_gui_default_10_1f', [MAIN, 16, 15, 0], f'Tab-styles-{styles}', fix=styles_fix)
    for mode in ['dlgcode-mutates-list', 'other-active']:
        one('native_gui_default_10_1f', [MAIN, 16, 15, 0], mode, mode=mode)
    for msg in [320, 322, 325, 357, 367, 0, 4294967295]:
        for window in [MAIN, OTHER, 0, 4294967295]:
            one('native_gui_default_140_16f', [window, msg, 305419896, 2271560481], f'system-{window:x}-{msg:x}')
    for stored, owner in [(MAIN, MAIN), (CHILD[0], MAIN), (OTHER, OTHER), (0, 4294967295), (4294967295, 0)]:
        one('native_gui_default_140_16f', [owner, 322, 0, 0], f'forward-match-{stored:x}', fix=lambda put, s=stored: put(FORWARD, words(s, 564, 2147483648, 4294967295)))
    for x in [2, 3]:

        def popup_alias(put):
            put(POOL, words(64, 1, 0, MENU - 4))
            put(MENU - 4, word(0))
        one('native_gui_backend_TrackPopupMenu', [MENU, 7, x, -1, OTHER], f'context-aliases-menu-{x}', fix=popup_alias)
    for target in [CHILD[0], MENU]:

        def menu_alias(put, target=target):
            put(POOL, words(64, 1, 0, target - 4))
            put(target - 4, word(0))
        one('native_gui_backend_TrackMenuBar', [CHILD[0] if target == CHILD[0] else MAIN, 2], f'context-alias-{target:x}', fix=menu_alias)
    for caller in ['native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc']:
        for msg in [16, 96, 208, 322, 325]:
            one(caller, [MAIN, msg, 15, 2147516416], f'real-outer-routing-{caller}-{msg:x}')
    one('native_gui_after_cleanup', [CHILD[0], 1911, 1, 2], 'stateful-set')
    one('native_gui_default_140_16f', [MAIN, 322, 0, 0], 'stateful-notify1', reset=False)
    one('native_gui_after_cleanup', [CHILD[1], 1912, 3, 4], 'stateful-set2', reset=False)
    one('native_gui_default_140_16f', [MAIN, 322, 0, 0], 'stateful-notify2', reset=False)
    one('native_gui_backend_TrackPopupMenu', [MENU, 8192, -2, -3, MAIN], 'stateful-popup', reset=False)
    one('native_gui_backend_TrackMenuBar', [MAIN, 2], 'stateful-menu', reset=False)
    one('native_gui_default_10_1f', [MAIN, 16, 15, 0], 'stateful-focus1', reset=False)
    one('native_gui_default_10_1f', [MAIN, 16, 15, 0], 'stateful-focus2', reset=False, mode='dlgcode-mutates-list')
    one('native_gui_update_client_state', [MAIN], 'stateful-client', reset=False, mode='callback-window-alias')
    one('native_gui_default_140_16f', [MAIN, 325, 0, 0], 'stateful-caret', reset=False)
    return _finish({'per_function': dict(counts), 'cases': records, 'scope': {'all_snapshot_bytes_and_events_equal': True, 'stateful_sequences': True, 'actual_C_providers': ['SendMessage', 'SendNotifyMessage', 'MainWindow', 'GetFocusChild', 'GetNextDlgTabItem', 'SetFocus', 'block_alloc', 'memcpy'], 'only_declared_desktop_window_callbacks_and_external_menu_metric_caret_providers_are_fixtures': True, 'menu_5th_stack_argument_tested': True, 'selected_original_provider_and_new_family_negative_guards': True, 'outer_default_proc_integration_tested': True, 'allocator_payload_aliases_menu_and_window_tested': True, 'ordinary_C33_callee_save_and_SP_checked': True, 'source_shared_files_edited': False, 'NAND_opened': False, 'physical_device': False}})
