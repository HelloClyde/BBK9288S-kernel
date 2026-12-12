"""Private paint/text complete-family differential, immutable C190 source base."""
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
FAMILY_FUNCTIONS = ('native_gui_paint_Border', 'native_gui_paint_Scrolls', 'native_gui_paint_Caption', 'native_gui_paint_Background', 'native_gui_paint_NonClient', 'native_gui_paint_CaptionWithDC', 'native_gui_default_a0_cf', 'native_gui_default_120_13f')
VOID_CONTRACTS = ('native_gui_paint_Background', 'native_gui_paint_Border', 'native_gui_paint_Caption', 'native_gui_paint_CaptionWithDC', 'native_gui_paint_NonClient', 'native_gui_paint_Scrolls')
EXPECTED_COUNTS = {'exercise': {'cases': 212, 'function_calls': 212}}
EXTRA_EXERCISES = ()
CAPTION = 41172992
TEXT = 41181184
RECT = 41181440
HEAP = 41183232
CLIPHEAP = 41169920
NODE = 41170180
BASE = 41156608
SIZE = 32768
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
IMPORTS = {'GetClientDC': 33708046, 'BkColor': 33673534, 'FillBox': 33673882, 'DrawBox': 33786262, 'DrawRaised': 33786524, 'SelectClip': 33683810, 'ScreenToClient': 33754030, 'DrawText': 33715572, 'PaintMenu': 33733770, 'GetDC': 33708148, 'ReleaseDC': 33708518, 'Pen': 33673694, 'Rectangle': 33688008, 'Bitmap': 33696828, 'MenuHit': 33733562, 'Metric': 33750508, 'GetMenu': 33732270, 'GetItem': 33731542, 'ItemRect': 33732908, 'ClientToScreen': 33754150, 'MenuState': 33733270}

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
    rng = random.Random(9288262)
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
            put(at + 44, w(305419896))
            put(at + 64, ws(0, 0, 0, 0, 0, 0, CLIPHEAP))
            put(at + 120, w(CAPTION))
            put(at + 128, ws(0, 100, 30, 10, 35, 20, 0))
            put(at + 156, ws(0, 100, 30, 10, 35, 20, 0))
        for i, c in enumerate(CHILD):
            put(c + 208, w(CHILD[i + 1] if i < 2 else 0))
        put(MENU, ws(2, 0, 4294967295, 0))
        put(DRIVER, ws(0, D1, D2))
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
        put(36254672, ws(*[CAPTION + 512 * i for i in range(6)]))
        put(36254652, ws(0, 1, 3, 7, 15))
        put(36254620, b'\x7f' + b'\xff' * 30)
        put(CAPTION, b'factory caption\x00')
        put(TEXT, b'new caption text\x00')
        put(RECT, ws(10, 20, 100, 120))
        put(CLIPHEAP, ws(24, 4, 2, NODE - 4))
        put(NODE - 4, w(2))
        put(NODE, ws(1, 2, 3, 4, 0))
        put(36254184, w(OTHER))
        return (state, put)

    def one(name, args, label, fix=None, mode=None, reply=12, index=2, reset=True, metrics=None, active=WIN):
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
                if win == 0 and msg == 244:
                    ret = active
                    if mode == 'active-mutates-caption':
                        r.write(WIN + 120, w(TEXT))
                        r.write(WIN + 52, w(0))
                        r.write(WIN + 36, w(541130752))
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
                return (0, {'kind': 'driver', 'which': 1 if v[16] == D1 else 2})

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

            def getclientdc(r, v):
                return (DC, {'kind': 'GetClientDC', 'window': v[6]})

            def bkcolor(r, v):
                old = struct.unpack('<I', r.read(v[6] + 20, 4))[0]
                r.write(v[6] + 20, w(v[7]))
                return (old, {'kind': 'SetBkColor', 'args': v[6:8]})

            def fill(r, v):
                extra = struct.unpack('<I', r.read(v[18] + 4, 4))[0]
                return (1904317091, {'kind': 'FillBox', 'args': v[6:10] + [extra], 'brush': r.read(v[6] + 32, 4).hex()})

            def box(r, v):
                return (305414945, {'kind': 'DrawBoxRaised' if v[16] == _backend(look[i], 'DrawRaised') else 'DrawBox', 'args': v[6:10] + list(struct.unpack('<II', r.read(v[18] + 4, 8)))})

            def clip(r, v):
                data = r.read(v[7], 16).hex()
                if mode == 'clip-mutates-window':
                    r.write(WIN + 36, w(675282944))
                    r.write(WIN + 52, w(0))
                    r.write(WIN + 120, w(TEXT))
                return (2882395322, {'kind': 'SelectClip', 'dc': v[6], 'rect': data})

            def screenclient(r, v):
                x, y = [struct.unpack('<I', r.read(p, 4))[0] for p in v[7:9]]
                r.write(v[7], w(x - 12))
                r.write(v[8], w(y - 40))
                if mode == 'convert-mutates-background':
                    r.write(WIN + 44, w(2557891634))
                return (0, {'kind': 'ScreenToClient', 'window': v[6], 'input': [x, y]})

            def textdraw(r, v):
                data = bytearray()
                a = v[9]
                if a:
                    for k in range(300):
                        c = r.read(a + k, 1)[0]
                        if not c:
                            break
                        data.append(c)
                return (1144201745, {'kind': 'DrawText', 'args': v[6:10] + [struct.unpack('<I', r.read(v[18] + 4, 4))[0]], 'text': data.hex(), 'text_color': r.read(v[6] + 80, 4).hex(), 'background': r.read(v[6] + 20, 4).hex()})

            def paintmenu(r, v):
                return (287454020, {'kind': 'PaintMenu', 'args': v[6:9]})

            def malloc(r, v):
                return (HEAP, {'kind': 'malloc-fixture', 'size': v[6], 'return': HEAP})

            def free(r, v):
                return (1450739557, {'kind': 'free-fixture', 'address': v[6]})
            handlers = {CB: cb, look[i].get('native_gui_desktop_proc', DESKTOP): cb, D1: driver, D2: driver, _backend(look[i], 'Metric'): metric, _backend(look[i], 'GetDC'): getdc, _backend(look[i], 'ReleaseDC'): releasedc, _backend(look[i], 'Pen'): pen, _backend(look[i], 'Rectangle'): rectangle, _backend(look[i], 'Bitmap'): bitmap, _backend(look[i], 'MenuHit'): hitmenu, _backend(look[i], 'GetMenu'): menu, _backend(look[i], 'GetItem'): item, _backend(look[i], 'ItemRect'): itemrect, _backend(look[i], 'ClientToScreen'): screen, _backend(look[i], 'MenuState'): menustate}
            handlers.update({_backend(look[i], 'GetClientDC'): getclientdc, _backend(look[i], 'BkColor'): bkcolor, _backend(look[i], 'FillBox'): fill, _backend(look[i], 'DrawBox'): box, _backend(look[i], 'DrawRaised'): box, _backend(look[i], 'SelectClip'): clip, _backend(look[i], 'ScreenToClient'): screenclient, _backend(look[i], 'DrawText'): textdraw, _backend(look[i], 'PaintMenu'): paintmenu, look[i]['native_runtime_malloc']: malloc, look[i]['native_runtime_free']: free})
            if i:

                def forbidden(r, v):
                    raise AssertionError('original C provider executed ' + hex(v[16]))
                guard = set(FAMILY_FUNCTIONS) | {'native_gui_SendMessage', 'native_gui_PostMessage', 'native_gui_SendNotifyMessage', 'native_gui_SetCapture', 'native_gui_ReleaseCapture', 'native_gui_GetWindowElementColor', 'native_gui_SetInstantPaint', 'native_runtime_memcpy', 'native_gui_after_cleanup', 'native_gui_geometry_ChildAt', 'native_gui_geometry_CaptionPartGeometry', 'native_gui_geometry_HScrollRect', 'native_gui_geometry_VScrollRect', 'native_gui_geometry_HScrollHit', 'native_gui_geometry_VScrollHit', 'native_gui_backend_TrackMenuBar', 'native_gui_backend_TrackPopupMenu', 'native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc', 'native_gui_SetBrushColor', 'native_gui_SetTextColor', 'native_gui_GetActiveWindow', 'native_runtime_strlen', 'native_runtime_strcpy', 'native_gui_caption_alloc', 'native_gui_caption_free', 'native_gui_EmptyClipRgn', 'native_gui_block_free', 'native_gui_PtInRect'}
                handlers.update({look[0][n]: forbidden for n in guard if n in look[0]})
            value, events = g.run(look[i][name], [a & 4294967295 for a in args], handlers=handlers)
            if name.startswith('native_gui_paint_'):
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
            print('Paint PASS', len(records), flush=True)
    styles = [0, 1048576, 2097152, 4194304, 1077936128, 536870912, 541261824, 558039040, 676265984]
    for style in styles:
        one('native_gui_paint_Border', [WIN, DC], f'border-{style:x}', fix=lambda put, s=style: put(WIN + 36, w(s)))
        for active_flag in [0, 1]:
            one('native_gui_paint_Caption', [WIN, DC, active_flag], f'caption-{style:x}-{active_flag}', fix=lambda put, s=style: put(WIN + 36, w(s)))
    for flags in [0, 1, 2, 3, 255]:
        for style in [0, 524288, 262144, 786432]:

            def fixture(put, s=style, f=flags):
                put(WIN + 36, w(s))
                put(WIN + 152, bytes([f]))
                put(WIN + 180, bytes([f]))
            one('native_gui_paint_Scrolls', [WIN, DC], f'scrolls-{style:x}-{flags}', fix=fixture)
    for thumb in [0, 10, 180, 2147483647]:

        def fixture(put, p=thumb):
            put(WIN + 36, w(672071680))
            put(WIN + 144, ws(p, 20))
            put(WIN + 172, ws(p, 20))
        one('native_gui_paint_Scrolls', [WIN, DC], f'scroll-thumb-clamp-{thumb}', fix=fixture)
    for metric in [{3: 0}, {3: 1}, {3: 4}, {22: 18, 5: 18}, {22: 22, 5: 18}, {22: -1, 5: 18}]:
        one('native_gui_paint_Caption', [WIN, DC, 1], f'caption-metric-{metric}', metrics=metric, fix=lambda put: put(WIN + 36, w(539164672)))
    for exstyle in [0, 536870912]:
        for icon in [0, 1]:
            one('native_gui_paint_Caption', [WIN, DC, 1], f'caption-exstyle-icon-{exstyle}-{icon}', fix=lambda put, e=exstyle, i=icon: (put(WIN + 40, w(e)), put(WIN + 52, w(i))))
    for name in ['native_gui_paint_Background', 'native_gui_paint_NonClient']:
        for win in [WIN, CHILD[0]]:
            for dc in [0, DC]:
                for rect in [0, RECT, WIN + 20]:
                    one(name, [win, dc, rect], f'paint-{win:x}-{dc:x}-{rect:x}')
        one(name, [WIN, DC, RECT], 'backend-alias-window', mode='clip-mutates-window' if name.endswith('NonClient') else 'convert-mutates-background')
    for kind in [17, 18]:
        for style in [671285248, 738394112]:
            for focus in [0, CHILD[0]]:
                one('native_gui_paint_NonClient', [CHILD[0], DC, 0], f'active-style-kind-{kind}-{style}-{focus}', fix=lambda put, k=kind, s=style, f=focus: (put(CHILD[0], w(1 | k << 16)), put(CHILD[0] + 36, w(s)), put(WIN + 196, w(f))), active=CHILD[0])
    for flag in [0, 1, 4294967295]:
        one('native_gui_paint_CaptionWithDC', [WIN, flag], f'caption-owned-dc-{flag}')
    for msg in [160, 176, 177, 178, 179, 207, 4294967295]:
        one('native_gui_default_a0_cf', [WIN, msg, DC, RECT], f'paint-band-{msg:x}')
    one('native_gui_default_a0_cf', [WIN, 177, 0, 0], 'real-EmptyClipRgn-node-free', fix=lambda put: put(WIN + 80, ws(NODE, NODE, CLIPHEAP)))
    for msg in list(range(288, 310)) + [0, 4294967295]:
        one('native_gui_default_120_13f', [WIN, msg, 0, TEXT], f'text-band-{msg:x}')
    for style in [134217728, 201326592]:
        for enable in [0, 1, 4294967295]:
            one('native_gui_default_120_13f', [WIN, 309, enable, 0], f'enable-{style:x}-{enable}', fix=lambda put, s=style: put(WIN + 36, w(s)))
    for target in [0, OTHER]:
        for high in [256, 512, 0, 65535]:
            one('native_gui_default_120_13f', [WIN, 288, high << 16 | 4660, 0], f'font-high32-{target}-{high}', fix=lambda put, t=target: put(36254184, w(t)))
    for wp in [61536, 61537, 4294967295]:
        one('native_gui_default_120_13f', [WIN, 289, wp, 0], f'system-command-{wp:x}')
    for length in [0, 1, 5, 15, 16, 30, 2147483647]:
        for dest in [TEXT, CAPTION, CAPTION + 1, WIN + 120]:
            one('native_gui_default_120_13f', [WIN, 307, length, dest], f'text-copy-alias-{length}-{dest:x}')
    for msg in [306, 307]:
        one('native_gui_default_120_13f', [WIN, msg, 30, TEXT], 'null-caption-return', fix=lambda put: put(WIN + 120, w(0)))
    for length in [0, 1, 3, 7, 15, 31, 63, 64, 129]:
        one('native_gui_default_120_13f', [WIN, 308, 0, TEXT], f'set-text-length-{length}', fix=lambda put, n=length: put(TEXT, b'x' * n + b'\x00'), active=OTHER)
    one('native_gui_default_120_13f', [WIN, 308, 0, CAPTION], 'set-text-source-old-caption-alias')
    one('native_gui_default_120_13f', [CHILD[0], 308, 0, 4294967295], 'control-settext-ignored-invalid-source')
    one('native_gui_default_120_13f', [WIN, 308, 0, TEXT], 'setcaption-dc-active-distinct-delay-slot', active=OTHER)
    one('native_gui_default_120_13f', [WIN, 308, 0, TEXT], 'active-window-callback-mutates-caption-before-paint', active=OTHER, mode='active-mutates-caption')
    for caller in ['native_gui_DefaultMainWinProc', 'native_gui_DefaultControlProc']:
        for msg in [176, 177, 178, 179, 306, 307, 308, 309]:
            one(caller, [WIN, msg, DC if msg < 288 else 5, RECT if msg < 288 else TEXT], f'outer-{caller}-{msg:x}')
    one('native_gui_default_120_13f', [WIN, 308, 0, TEXT], 'stateful-set-caption')
    one('native_gui_default_120_13f', [WIN, 306, 0, 0], 'stateful-caption-length', reset=False)
    one('native_gui_default_120_13f', [WIN, 307, 8, TEXT + 200], 'stateful-caption-copy', reset=False)
    one('native_gui_paint_NonClient', [WIN, 0, RECT], 'stateful-nonclient', reset=False)
    one('native_gui_default_120_13f', [WIN, 309, 0, 0], 'stateful-disable', reset=False)
    one('native_gui_paint_NonClient', [WIN, DC, RECT], 'stateful-disabled-paint', reset=False)
    return _finish({'per_function': dict(counts), 'cases': records, 'scope': {'drawing_arguments_and_callback_order': True, 'backend_rect_contents': True, 'caption_copy_aliases': True, 'GetDC_GetActiveWindow_distinct_and_delay_slot': True, 'high_word_font_messages': True, 'real_C_caption_pools_strings_rectangles_clip_node_free': True, 'all_arena_globals_bytes_defined_returns_equal': True, 'callee_registers_SP_checked': True, 'NAND': False, 'shared_edits': False, 'backend_fixtures': list(IMPORTS), 'allocation_fixtures': ['malloc', 'free']}})
