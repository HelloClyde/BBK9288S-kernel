"""Private input/scroll complete-family differential, immutable C190 source base."""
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
FAMILY_FUNCTIONS = ('native_gui_input_transition', 'native_gui_input_PressPart', 'native_gui_input_RestorePart', 'native_gui_input_MenuHover', 'native_gui_input_HScroll', 'native_gui_input_VScroll', 'native_gui_default_08_0f')
VOID_CONTRACTS = ('native_gui_input_MenuHover',)
EXPECTED_COUNTS = {'exercise': {'cases': 328, 'function_calls': 328}}
EXTRA_EXERCISES = ()
BASE = 41156608
SIZE = 24576
WIN = BASE
OTHER = BASE + 256
CHILD = [BASE + 512 + i * 256 for i in range(3)]
DRIVER = BASE + 1280
MENU = BASE + 1536
ITEM = BASE + 1792
DC = BASE + 2048
QUEUE = BASE + 4096
RING = BASE + 4608
ARENA = BASE + 8192
NOTIFY = BASE + 12288
CB = 41745920
DESKTOP = 33776920
D1 = CB + 2
D2 = CB + 4
D3 = CB + 6
GB = 36253440
GZ = 2304
CTX = 37225032
IS = 37225060
INSTANT = 36254444
POOL = 36253496
NPOOL = 36255496
DRAGS = 36253512
DP = 36077900
METRIC = [16, 0, 2, 3, 1, 18, 12, 12, 16, 1, 2, 0, 0, 0, 11, 0, 0, 0, 0, 0, 0, 0, 12, 12, 2, 10, 10, 10, 10, 8, 10]
IMPORTS = {'GetDC': 33708148, 'ReleaseDC': 33708518, 'Pen': 33673694, 'Rectangle': 33688008, 'Bitmap': 33696828, 'MenuHit': 33733562, 'Metric': 33750508, 'GetMenu': 33732270, 'GetItem': 33731542, 'ItemRect': 33732908, 'ClientToScreen': 33754150, 'MenuState': 33733270}

def w(x):
    return struct.pack('<I', x & 4294967295)

def ws(*v):
    return b''.join((w(x) for x in v))
BACKEND_SYMBOLS = {'GetDC': 'native_gui_GetDC', 'ReleaseDC': 'native_gui_ReleaseDC', 'GetClientDC': 'native_gui_GetClientDC', 'Pen': 'native_gui_backend_SetPenColor', 'Rectangle': 'native_gui_backend_Rectangle', 'Bitmap': 'native_gui_backend_DrawBitmap', 'MenuHit': 'native_gui_backend_MenuHit', 'Metric': 'native_gui_backend_GetMetric', 'GetMenu': 'native_gui_backend_GetMenu', 'GetItem': 'native_gui_backend_GetMenuItem', 'ItemRect': 'native_gui_backend_GetMenuItemRect', 'ClientToScreen': 'native_gui_backend_ClientToScreen', 'MenuState': 'native_gui_backend_SetMenuItemState', 'BkColor': 'native_gui_backend_SetBkColor', 'FillBox': 'native_gui_backend_FillBox', 'DrawBox': 'native_gui_backend_DrawBox', 'DrawRaised': 'native_gui_backend_DrawBoxRaised', 'SelectClip': 'native_gui_backend_SelectClipRect', 'ScreenToClient': 'native_gui_backend_ScreenToClient', 'DrawText': 'native_gui_backend_DrawText', 'PaintMenu': 'native_gui_backend_PaintMenu'}

def _backend(lookup, name):
    return lookup.get(BACKEND_SYMBOLS[name], IMPORTS[name])

def exercise(guests, lookup, out):
    out = _prepare(guests, lookup, out)
    look = lookup
    records = []
    counts = collections.Counter()
    rng = random.Random(9288221)
    state = None

    def fresh():
        state = [(BASE, bytearray((rng.getrandbits(8) for _ in range(SIZE)))), (GB, bytearray((rng.getrandbits(8) for _ in range(GZ)))), (CTX, bytearray(128)), (DP, bytearray(w(DRIVER)))]

        def put(at, b):
            for a, buf in state:
                if a <= at <= a + len(buf) - len(b):
                    buf[at - a:at - a + len(b)] = b
                    return
            raise AssertionError((hex(at), len(b)))
        for at, kind in [(WIN, 17), (OTHER, 17), *[(c, 18) for c in CHILD]]:
            put(at, w(1 | kind << 16))
            put(at + 4, ws(10, 20, 210, 220))
            put(at + 20, ws(12, 40, 198, 208))
            put(at + 36, w(671285248))
            put(at + 40, w(0))
            put(at + 48, w(MENU))
            put(at + 52, w(1))
            put(at + 56, w(0))
            put(at + 116, w(CB))
            put(at + 184, w(WIN))
            put(at + 188, w(WIN))
            put(at + 192, w(CHILD[0] if at == WIN else 0))
            put(at + 196, w(CHILD[0] if at == WIN else 0))
            put(at + 200, w(0))
            put(at + 204, w(0))
            put(at + 208, w(0))
            put(at + 220, w(QUEUE))
            put(at + 128, ws(0, 100, 30, 10, 35, 20, 0))
            put(at + 156, ws(0, 100, 30, 10, 35, 20, 0))
        for i, c in enumerate(CHILD):
            put(c + 208, w(CHILD[i + 1] if i < 2 else 0))
        put(MENU, ws(2, 0, 4294967295, 0))
        put(DRIVER, ws(0, D1, D2, 0, 0, D1, D3))
        put(POOL, ws(64, 16, 0, ARENA))
        put(ARENA, bytes(64 * 16))
        put(NPOOL, ws(36, 32, 0, NOTIFY))
        put(NOTIFY, bytes(36 * 32))
        put(INSTANT, w(4660))
        put(DRAGS, bytes(32))
        put(IS, ws(0, 0, 128, 128, 128, 128, 0, 0, 0))
        q = ws(0, 0, 0, 0, RING, 32, 0, 0) + bytes(128) + b'\xff\xff'
        put(QUEUE, q)
        put(36254008, q)
        return (state, put)

    def one(name, args, label, fix=None, mode=None, reply=12, index=2, reset=True, metrics=None):
        nonlocal state
        if reset:
            state, put = fresh()
            if fix:
                fix(put)
            for g in guests:
                for at, b in state:
                    g.remote.write(at, b)
        elif fix:
            for g in guests:
                fix(g.remote.write)
        results = []
        for i, g in enumerate(guests):

            def cb(r, v):
                win, msg, wp, lp = v[6:10]
                event = {'kind': 'callback', 'args': [win, msg, wp, lp]}
                ret = reply
                if win == 0 and msg == 248:
                    ret = 2864434397
                if win == 0 and msg == 252:
                    ret = 0
                if win == 0 and msg == 251:
                    event['args'] = [win, msg, wp, 'tracking-context']
                    event['context'] = r.read(lp, 52).hex()
                if mode == 'hit-mutates-fields' and msg == 33:
                    r.write(CHILD[0] + 20, w(30))
                    r.write(CHILD[0] + 24, w(50))
                    r.write(WIN + 200, w(CHILD[2]))
                    r.write(CHILD[0] + 208, w(CHILD[2]))
                if mode == 'capture-mutation' and win == 0 and (msg == 248):
                    r.write(IS, ws(OTHER, CHILD[2]))
                if mode == 'hit-disabled' and msg == 33:
                    r.write(CHILD[0] + 36, w(201326592))
                return (ret, event)

            def driver(r, v):
                if mode == 'driver-reload' and v[16] == D1:
                    r.write(DP, w(DRIVER + 16))
                return (0, {'kind': 'driver', 'which': 1 if v[16] == D1 else 2 if v[16] == D2 else 3})

            def metric(r, v):
                n = v[6]
                val = metrics.get(n, METRIC[n]) if metrics else METRIC[n]
                return (val & 4294967295, {'kind': 'metric', 'id': n, 'return': val & 4294967295})

            def getdc(r, v):
                if mode == 'dc-mutates-scroll':
                    r.write(WIN + 164, w(0))
                    r.write(WIN + 136, w(100))
                return (DC, {'kind': 'GetWindowDC', 'window': v[6], 'instant': r.read(INSTANT, 4).hex()})

            def releasedc(r, v):
                return (270544960, {'kind': 'ReleaseDC', 'dc': v[6], 'instant': r.read(INSTANT, 4).hex()})

            def pen(r, v):
                old = struct.unpack('<I', r.read(v[6] + 36, 4))[0]
                r.write(v[6] + 36, w(v[7]))
                return (old, {'kind': 'SetPenColor', 'args': v[6:8]})

            def rectangle(r, v):
                extra = struct.unpack('<I', r.read(v[18] + 4, 4))[0]
                return (1432778632, {'kind': 'Rectangle', 'args': v[6:10] + [extra], 'pen': r.read(v[6] + 36, 4).hex()})

            def bitmap(r, v):
                return (2575857510, {'kind': 'Bitmap', 'args': v[6:10] + list(struct.unpack('<II', r.read(v[18] + 4, 8)))})

            def hitmenu(r, v):
                if mode == 'menu-alias':
                    r.write(WIN + 48, w(0))
                    r.write(MENU + 8, w(99))
                return (index & 4294967295, {'kind': 'MenuHit', 'args': v[6:9]})

            def menu(r, v):
                return (MENU, {'kind': 'GetMenu', 'args': [v[6]]})

            def item(r, v):
                return (ITEM, {'kind': 'GetItem', 'args': v[6:8]})

            def itemrect(r, v):
                r.write(v[8], ws(30, 40, 130, 140))
                return (0, {'kind': 'ItemRect', 'args': [v[6], v[7], 'rect']})

            def screen(r, v):
                x, y = [struct.unpack('<I', r.read(p, 4))[0] for p in v[7:9]]
                r.write(v[7], w(x + 10))
                r.write(v[8], w(y + 20))
                return (0, {'kind': 'ClientToScreen', 'input': [x, y]})

            def menustate(r, v):
                return (0, {'kind': 'MenuState', 'args': v[6:9], 'instant': r.read(INSTANT, 4).hex()})
            handlers = {CB: cb, look[i].get('native_gui_desktop_proc', DESKTOP): cb, D1: driver, D2: driver, D3: driver, _backend(look[i], 'Metric'): metric, _backend(look[i], 'GetDC'): getdc, _backend(look[i], 'ReleaseDC'): releasedc, _backend(look[i], 'Pen'): pen, _backend(look[i], 'Rectangle'): rectangle, _backend(look[i], 'Bitmap'): bitmap, _backend(look[i], 'MenuHit'): hitmenu, _backend(look[i], 'GetMenu'): menu, _backend(look[i], 'GetItem'): item, _backend(look[i], 'ItemRect'): itemrect, _backend(look[i], 'ClientToScreen'): screen, _backend(look[i], 'MenuState'): menustate}
            if i:

                def forbidden(r, v):
                    raise AssertionError('original C provider executed ' + hex(v[16]))
                guard = set(FAMILY_FUNCTIONS) | {'native_gui_SendMessage', 'native_gui_PostMessage', 'native_gui_SendNotifyMessage', 'native_gui_SetCapture', 'native_gui_ReleaseCapture', 'native_gui_GetWindowElementColor', 'native_gui_SetInstantPaint', 'native_runtime_memcpy', 'native_gui_after_cleanup', 'native_gui_geometry_ChildAt', 'native_gui_geometry_CaptionPartGeometry', 'native_gui_geometry_HScrollRect', 'native_gui_geometry_VScrollRect', 'native_gui_geometry_HScrollHit', 'native_gui_geometry_VScrollHit', 'native_gui_backend_TrackMenuBar', 'native_gui_backend_TrackPopupMenu', 'native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc'}
                handlers.update({look[0][n]: forbidden for n in guard if n in look[0]})
            value, events = g.run(look[i][name], [a & 4294967295 for a in args], handlers=handlers)
            if name == 'native_gui_input_MenuHover':
                value = None
            results.append({'return': value, 'events': events, 'memory': [g.remote.read(at, len(b)).hex() for at, b in state]})
        if results[1:] != [results[0]] * 2:
            diff = []
            for i in [1, 2]:
                for j, (at, buf) in enumerate(state):
                    a, b = map(bytes.fromhex, [results[0]['memory'][j], results[i]['memory'][j]])
                    diff.extend(({'impl': i, 'address': hex(at + k), 'factory': a[k], 'C': b[k]} for k in range(len(buf)) if a[k] != b[k]))
            (out / 'first-difference.json').write_text(json.dumps({'name': name, 'label': label, 'args': args, 'diff': diff[:60], 'results': results}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label)
        counts[name] += 1
        records.append({'function': name, 'label': label, 'args': args, 'events': results[0]['events'], 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 50 == 0:
            print('Input PASS', len(records), flush=True)
    for n in ['native_gui_input_PressPart', 'native_gui_input_RestorePart']:
        for hit in [0, 19, 20, 21, 22, 23, 24, 128, 129, 130, 131, 133, 134, 137, 4294967295]:
            one(n, [WIN, hit], f'part-{hit:x}', fix=lambda put: put(WIN + 36, w(676265984)))
        one(n, [WIN, 129], 'draw-mutates-scroll', fix=lambda put: put(WIN + 36, w(676265984)), mode='dc-mutates-scroll')
    for wp in [0, 1, 2, 4294967295]:
        for old in [-1, 0, 2]:
            for index in [-1, 2]:
                one('native_gui_input_MenuHover', [WIN, 11, wp, 2147483648, 2147483647], f'menu-{wp}-{old}-{index}', fix=lambda put, o=old: put(MENU + 8, w(o)), index=index)
    one('native_gui_input_MenuHover', [WIN, 11, 0, 30, 40], 'menu-field-alias', mode='menu-alias')
    for msg in range(1, 8):
        for hit in [1, 3, 12, 19, 4294967295]:
            one('native_gui_input_transition', [WIN, msg, 2882400001, 50, 60], f'transition-{msg}-{hit}', reply=hit)
        one('native_gui_input_transition', [WIN, msg, 2271560481, 2147549183, 4294934528], f'transition-fiveargs-signed-{msg}', reply=12)
        one('native_gui_input_transition', [WIN, msg, 1, 50, 60], f'transition-queue-full-{msg}', fix=lambda put: put(QUEUE + 8, w(1)))
    for msg in [1, 2, 3, 4, 5, 6, 7, 357, 4294967295]:
        one('native_gui_input_transition', [WIN, msg, 0, 305419896, 2271560481], f'capture-{msg:x}', fix=lambda put: put(IS, ws(WIN, CHILD[0])), reply=19)
    one('native_gui_input_transition', [WIN, 357, 0, 50, 60], 'driver-table-reloaded-after-first-callback', mode='driver-reload')
    one('native_gui_input_transition', [WIN, 4, 0, 50, 60], 'PostMessage-ring-aliases-window-fields', fix=lambda put: (put(WIN + 200, w(CHILD[2])), put(QUEUE + 16, w(WIN + 192))))
    for mode in ['hit-mutates-fields', 'hit-disabled', 'capture-mutation']:
        one('native_gui_input_transition', [WIN, 1, 0, 50, 60], mode, mode=mode, reply=19)
    one('native_gui_input_transition', [WIN, 4, 0, 50, 60], 'hover-old-new', fix=lambda put: put(WIN + 200, w(CHILD[2])), reply=12)
    for msg in [1, 2, 3, 4, 357]:
        one('native_gui_input_transition', [WIN, msg, 0, 4294967295, 2147483648], f'no-child-{msg}', fix=lambda put: put(WIN + 192, w(0)))
    for h in [1, 0]:
        name = 'native_gui_input_HScroll' if h else 'native_gui_input_VScroll'
        points = [(x, 211) for x in [12, 21, 40, 57, 68, 78, 195, 209]] if h else [(201, y) for y in [40, 49, 70, 85, 95, 106, 200, 219]]
        for msg in [8, 9, 11, 7, 4294967295]:
            for x, y in points:
                one(name, [WIN, msg, x, y], f'scroll-{h}-{msg}-{x}-{y}', fix=lambda put: put(WIN + 36, w(672071680)))
        for flag in [1, 2, 3]:
            one(name, [WIN, 8, 100, 100], f'scroll-flag-{flag}', fix=lambda put, f=flag, h=h: (put(WIN + 36, w(672071680)), put(WIN + (180 if h else 152), bytes([f]))))
        for x, y in points[2:5]:
            one(name, [WIN, 8, x, y], f'stateful-down-{h}-{x}-{y}', fix=lambda put: put(WIN + 36, w(672071680)))
            one(name, [WIN, 11, x + 7, y + 7], f'stateful-move-{h}', reset=False)
            one(name, [WIN, 9, x + 7, y + 7], f'stateful-up-{h}', reset=False)
        for message in [9, 11]:
            for coord in [10, 50, 2147483648]:

                def drag(put, h=h):
                    put(WIN + 36, w(672071680))
                    put(DRAGS + (0 if h else 16), ws(10, 35, 30, 50))
                    put(IS + (8 if h else 16), ws(137, 137))
                one(name, [WIN, message, coord if h else 201, 211 if h else coord], f'drag-quotient-{h}-{message}-{coord}', fix=drag)
    for msg in range(8, 16):
        for hit in [1, 2, 19, 20, 21, 22, 23]:
            one('native_gui_default_08_0f', [WIN, msg, hit, 50, 60], f'default-{msg}-{hit}')
    for hit in [19, 20, 21, 22, 23]:
        one('native_gui_default_08_0f', [WIN, 8, hit, 40, 30], f'button-down-{hit}')
        one('native_gui_default_08_0f', [WIN, 11, hit + 1, 40, 30], f'button-leave-{hit}', reset=False)
        one('native_gui_default_08_0f', [WIN, 11, hit, 40, 30], f'button-enter-{hit}', reset=False)
        one('native_gui_default_08_0f', [WIN, 9, hit, 40, 30], f'button-up-{hit}', reset=False)
    for caller in ['native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc']:
        for msg in [1, 4, 8, 9, 11]:
            one(caller, [WIN, msg, 19, 2147549183], f'real-fivearg-outer-{caller}-{msg}')
    return _finish({'per_function': dict(counts), 'cases': records, 'scope': {'five_stack_arguments': True, 'window_capture_scroll_and_menu_state': True, 'stateful_sequences': True, 'real_C_message_queue_notification_pool_and_reused_24_family': True, 'negative_fallback_guards': True, 'backend_fixtures': list(IMPORTS), 'actual_factory_unsigned_divide': True, 'all_arena_and_globals_bytes_callbacks_draw_arguments_returns_equal': True, 'callee_registers_SP_checked': True, 'NAND': False, 'shared_edits': False}})
