from launcher_home_oracle_common import *
BASE = 41746432
WIN = BASE + 256
CHILD = BASE + 768
OUT = BASE + 2048
DC = BASE + 4096
APP = BASE + 8192
CALLBACK = 41878544
GA = 36324096
GN = 11520
K = 37225984
KN = 1024
w = lambda n: struct.pack('<I', n & 4294967295)

def words(*xs):
    return b''.join((w(x) for x in xs))

def text(r, a, n=1024):
    return r.read(a, n).split(b'\x00', 1)[0]

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def run_phase(guests, lookups, out, phase, app_identity=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    counts = collections.Counter()
    rng = random.Random(262402)

    def one(name, args, label, patch=(), returns=None, normalise=()):
        returns = returns or {}
        result = []
        ga = bytearray(GN)
        kk = bytearray(KN)
        arena = bytearray(12288)
        extras = []

        def put(a, raw):
            for start, buf in [(GA, ga), (K, kk), (BASE, arena)]:
                if start <= a and a + len(raw) <= start + len(buf):
                    buf[a - start:a - start + len(raw)] = raw
                    return
            extras.append((a, raw))
        put(WIN, w(1114113))
        put(WIN + 192, w(CHILD))
        put(CHILD, w(1179649))
        put(CHILD + 124, w(230))
        put(CHILD + 116, w(CALLBACK))
        put(WIN + 116, w(CALLBACK))
        put(K + 108, w(WIN))
        put(K + 104, w(WIN))
        put(APP, b'File.exe\x00')
        put(K + 212, w(160))
        put(K + 216, w(240))
        for cat in range(10):
            put(37226668 + cat * 4, w(BASE + 6144))
            put(37226708 + cat * 4, w(0))
        put(BASE + 6144, bytes((i * 7 & 255 for i in range(1024))))
        if phase == 'real-gui':
            put(WIN + 220, w(BASE + 9216))
            put(WIN + 92, w(1))
            put(CHILD + 92, w(1))
            put(CHILD + 184, w(WIN))
            put(CHILD + 188, w(WIN))
            put(CHILD + 20, words(0, 46, 160, 220))
            put(BASE + 9216, words(0, 0, 0, 0, BASE + 9472, 16, 0, 0))
        for a, b in patch:
            put(a, b)
        for i, g in enumerate(guests):
            r = g.remote
            r.write(GA, ga)
            r.write(K, kk)
            r.write(BASE, arena)
            r.write(STACK - 12288, bytes(12288))
            for a, b in extras:
                r.write(a, b)
            events = []
            call_counts = collections.Counter()

            def getargs(r, v, n):
                return list(v[6:6 + min(n, 4)]) + (list(struct.unpack('<' + 'I' * (n - 4), r.read(v[18] + 4, 4 * (n - 4)))) if n > 4 else [])

            def ret_handler(kind, arity, reply=0):

                def call(r, v):
                    call_counts[kind] += 1
                    a = getargs(r, v, arity)
                    if kind in ['app', 'load_program'] and call_counts['app'] + call_counts['load_program'] <= returns.get('queue_times', 0):
                        r.write(37226412, w(1))
                    return (returns.get(kind, reply), {'kind': kind, 'args': a})
                return call
            handlers = {}
            proto = {'native_gui_GetDlgItem': ('GetDlgItem', 2, CHILD), 'native_gui_InvalidateRect': ('InvalidateRect', 3, 1), 'native_gui_ShowWindow': ('ShowWindow', 2, 1), 'native_gui_GetClientDC': ('GetClientDC', 1, DC), 'native_gui_ReleaseDC': ('ReleaseDC', 1, 0), 'native_gui_SetInstantPaint': ('SetInstantPaint', 1, 0), 'native_gui_DefaultMainWinProc': ('DefaultMainWinProc', 4, 3738108123), 'native_gui_PostMessage': ('PostMessage', 4, 0), 'native_gui_desk_FirstVisible': ('FirstVisible', 0, WIN), 'native_gui_CreateWindowEx': ('CreateWindowEx', 11, CHILD), 'native_gui_SetCapture': ('SetCapture', 1, 0), 'native_gui_ReleaseCapture': ('ReleaseCapture', 0, 0), 'native_gui_BeginPaint': ('BeginPaint', 1, DC), 'native_gui_EndPaint': ('EndPaint', 2, 0), 'native_gui_DestroyMainWindow': ('DestroyMainWindow', 1, 1), 'native_gui_PostQuitMessage': ('PostQuitMessage', 1, 0), 'native_gui_ThrowAwayMessages': ('ThrowAwayMessages', 1, 0)}
            for n, (kind, arity, reply) in proto.items():
                if n in lookups[i]:
                    handlers[lookups[i][n]] = ret_handler(kind, arity, reply)
            for n, kind, a in [('native_launcher_backend_access_mask', 'access_mask', 0), ('native_launcher_backend_download_enabled', 'download_enabled', 0)]:
                handlers[boundary_address(lookups, i, n)] = ret_handler(kind, a)
            handlers[boundary_address(lookups, i, 'native_gui_backend_DrawBitmap')] = ret_handler('DrawBitmap', 6)
            handlers[boundary_address(lookups, i, 'native_gui_backend_BasicPutSubImage')] = ret_handler('BasicPutSubImage', 8)
            for n, arity in {'task_window': 1, 'input_reset': 0, 'attach_window': 1, 'refresh_resources': 0, 'boot_warning': 0, 'return_condition': 0, 'shell_activate': 1, 'return_home': 1, 'window_image': 2, 'trace': 1, 'audio': 1, 'device_mode': 1, 'load_program': 2}.items():
                handlers[boundary_address(lookups, i, 'native_launcher_backend_' + n)] = ret_handler(n, arity)
            handlers[CALLBACK] = ret_handler('app', 1)

            def box(r, v):
                a = list(v[6:10])
                for j, limit in [(1, 32), (2, 20)]:
                    if v[18] < a[j] < STACK:
                        raw = text(r, a[j], limit)
                        assert len(raw) < limit
                        a[j] = {'live_owned_string': raw.hex(), 'limit': limit}
                return (0, {'kind': 'MessageBox', 'args': a})
            handlers[boundary_address(lookups, i, 'native_launcher_backend_MessageBox')] = box

            def findfirst(r, v):
                assert v[18] < v[6] < STACK and v[18] < v[8] < STACK
                return (1, {'kind': 'findfirst', 'pattern': text(r, v[6], 40).hex(), 'attributes': v[7]})

            def findclose(r, v):
                return (0, {'kind': 'findclose'})
            handlers[lookups[i]['native_fs_findfirst']] = findfirst
            handlers[lookups[i]['native_fs_findclose']] = findclose

            def chdir(r, v):
                return (0, {'kind': 'chdir', 'path': text(r, v[6], 40).hex()})
            handlers[lookups[i]['native_fs_chdir']] = chdir

            def send(r, v):
                args = list(v[6:10])
                msg = args[1]
                if msg == 61824:
                    data = list(struct.unpack('<4I', r.read(args[3], 16)))
                    data.append(text(r, data[1], 80).hex())
                    args[3] = data
                return (returns.get('messages', {}).get(msg, returns.get('SendMessage', 0)), {'kind': 'SendMessage', 'args': args})
            handlers[lookups[i]['native_gui_SendMessage']] = send
            if phase == 'real-gui':
                for provider in ['native_gui_GetDlgItem', 'native_gui_SendMessage', 'native_gui_PostMessage', 'native_gui_InvalidateRect']:
                    handlers.pop(lookups[i][provider], None)
                handlers[CALLBACK] = send
            if 'native_gui_CreateWindowEx' in lookups[i]:

                def create(r, v):
                    extra = list(struct.unpack('<7I', r.read(v[18] + 4, 28)))
                    return (CHILD, {'kind': 'CreateWindowEx', 'args': list(v[6:10]) + extra})
                handlers[lookups[i]['native_gui_CreateWindowEx']] = create
            if i:

                def bad(r, v):
                    raise AssertionError(('old-new-provider-guard', hex(v[16]), name, label))
                handlers.update({int(f['start'], 16): bad for f in NEW.values()})
                if phase == 'real-gui':
                    for provider in ['native_gui_GetDlgItem', 'native_gui_SendMessage', 'native_gui_PostMessage', 'native_gui_InvalidateRect', 'native_gui_internal_MainWindow', 'native_gui_internal_MessageQueue', 'native_runtime_strcpy', 'native_runtime_memcpy', 'native_runtime_memset', 'native_runtime_map_divide', 'native_runtime_signed_remainder']:
                        handlers[lookups[0][provider]] = bad
            if returns.get('recursive_home'):
                r.write(WIN + 116, w(lookups[i]['native_home_proc']))
            ret, ev = g.run(lookups[i][name], [n & 4294967295 for n in args], handlers=handlers)
            raw = [r.read(GA, GN), r.read(K, KN), r.read(BASE, len(arena))] + [r.read(a, len(b)) for a, b in extras]
            raw_values = [bytes(x) for x in raw]
            if app_identity is not None:
                raw = app_identity.canonicalize_filter_copy(r, i, name, returns, raw, GA, label)
            for address, provider in normalise:
                block = next((j for j, (a, z) in enumerate([(GA, GN), (K, KN), (BASE, len(arena))]) if a <= address < a + z))
                start = [GA, K, BASE][block]
                b = bytearray(raw[block])
                actual = struct.unpack_from('<I', b, address - start)[0]
                assert actual == lookups[i][provider], (hex(address), hex(actual), provider)
                b[address - start:address - start + 4] = w(0)
                raw[block] = bytes(b)
            result.append({'return': ret, 'events': ev, 'RAM': [sha(x) for x in raw]})
        if not result[0] == result[1] == result[2]:
            failure = {'function': name, 'args': args, 'label': label, 'results': result}
            (out / 'first-difference.json').write_text(json.dumps(failure, indent=2) + '\n')
            raise AssertionError(failure)
        records.append({'function': name, 'label': label, 'digest': sha(json.dumps(result[0], sort_keys=True).encode())})
        counts[name] += 1
    if phase == 'basic':
        for x in [-1, 0, 1, 31, 32, 33, 63, 64, 159, 160, 161, 191, 192, 2147483647, -2147483648]:
            for y in [-1, 0, 1, 22, 23, 24, 45, 46, 47, 68, 69, 70]:
                one('native_launcher_grid_hit', [x, y, 0, 0, 32, 23, 32, 23, 5, 2, 10], f'grid-{x}-{y}')
        for j in range(500):
            args = [rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32), rng.getrandbits(32), rng.choice([0, 1, 3, 23, 32, 4294967295]), rng.choice([0, 1, 3, 23, 32, 4294967295]), rng.getrandbits(32), rng.getrandbits(32), rng.randrange(0, 12), rng.randrange(0, 12), rng.randrange(0, 100)]
            one('native_launcher_grid_hit', args, f'grid-raw-{j}')
        for a in [0, 1, 2, 4294967295]:
            for b in [0, 1, 2, 4294967295]:
                one('native_launcher_visibility', [a, b], f'visibility-{a}-{b}')
        one('native_launcher_empty_hook', [], 'empty')
        for h in [WIN, 0, 4294967295]:
            one('native_launcher_create_list', [h], f'create-list-{h}')
        for mask in [0, 1, 2, 4, 524287, 1073741823, 4294967295] + [1 << j for j in range(30)]:
            one('native_launcher_filter_builtin', [], 'filter-' + hex(mask), returns={'access_mask': mask})
        for cat in range(10):
            for count in [0, 1, 2]:
                patch = [(37226708 + cat * 4, w(count))]
                if cat == 5:
                    for n in range(count):
                        patch.extend([(36324200 + n * 344 + 308, b'Title' + str(n).encode() + b'\x00'), (36324200 + n * 344 + 340, w(74565 if n else 0))])
                one('native_launcher_populate_builtin', [CHILD, cat], f'menu-{cat}-{count}', patch)
        for cat in range(10):
            one('native_launcher_select_category', [WIN, cat, (cat + 1) % 10], f'category-{cat}', returns={'SendMessage': 4294967295})
        for cat in range(10):
            for index in range(3):
                one('native_launcher_select_entry', [cat << 16 | index, 0], f'entry-{cat}-{index}')
        one('native_launcher_select_entry', [0, APP], 'entry-path')
        for shell in [0, 1]:
            for index in [0, 1, 2, 4294967295]:
                one('native_launcher_enqueue', [index, APP, 305419896], f'enqueue-{shell}-{index}', [(37226408, w(shell)), (37226708, w(1))])
        for i in range(4):
            one('native_launcher_draw_tabs', [], 'draw-' + str(i), [(36335060, w(i))])
        for width, height in [(160, 240), (0, 0), (4294967295, 1), (320, 272)]:
            one('native_launcher_main_create', [OUT], f'main-create-{width}-{height}', [(37226196, w(width)), (37226200, w(height))], normalise=[(OUT + 24, 'native_home_proc')])
    if phase == 'lists-home':
        for cat in range(10):
            for count in [0, 1, 2, 4294967295]:
                patch = [(36581080 + cat * 4, w(count))]
                for n in range(2):
                    patch.append((36335080 + cat * 24600 + n * 820, (f'Cat{cat}Item{n}'.encode() + b'\x00').ljust(820, b'<')))
                one('native_launcher_populate_downloaded', [CHILD, cat], f'downloads-{cat}-{count}', patch)
        for cat, count, flag, start in [(3, 8, 37226388, 37226396), (6, 9, 37226392, 37226400)]:
            for before in [0, 1, 2]:
                patch = [(36581080 + cat * 4, w(count + before)), (flag, w(1)), (start, w(before))]
                for n in range(before):
                    patch.append((36335080 + cat * 24600 + n * 820, (f'Before{n}'.encode() + b'\x00').ljust(820, b'\x00')))
                one('native_launcher_populate_downloaded', [CHILD, cat], f'special-{cat}-{before}', patch)
        for msg in [0, 3, 15, 16, 17, 18, 32, 49, 95, 96, 97, 102, 177, 2106, 2045, 2038, 4294967295]:
            patch = [(36334644, w(CALLBACK))]
            one('native_home_proc', [WIN, msg, 0, 0], f'home-band-{msg}', patch)
        for msg in [1, 2]:
            for cat in [0, 4, 5, 9]:
                for x, y in [(0, 0), (1, 1), (31, 22), (32, 22), (33, 24), (159, 45), (160, 45), (10, 46), (65535, 65535)]:
                    one('native_home_proc', [WIN, msg, 0, (y & 65535) << 16 | x & 65535], f'home-mouse-{msg}-{cat}-{x}-{y}', [(36335060, w(cat)), (37226496, w(1)), (37226500, w(0))])
        for key in [1, 28, 103, 108, 105, 106, 0, 104, 107, 65535]:
            for busy in [0, 1, 2]:
                for cat in [0, 4, 9]:
                    one('native_home_proc', [WIN, 18, key, 0], f'home-key-{key}-{busy}-{cat}', [(37226492, w(1)), (37226416, w(busy)), (36335060, w(cat))], returns={'messages': {61855: 0, 61835: 3}})
        for key in [103, 108]:
            for caret in [0, 1, 2, 4294967295]:
                for count in [0, 1, 3]:
                    one('native_home_proc', [WIN, 18, key, 0], f'home-caret-{key}-{caret}-{count}', [(37226492, w(1))], returns={'messages': {61855: caret, 61835: count}})
        for category in range(10):
            for item in [0, 1, 5, 7, 8, 9, 4294967295]:
                one('native_home_proc', [WIN, 288, 458982, 0], f'home-select-{category}-{item}', [(36335060, w(category)), (37226388, w(1)), (37226392, w(1)), (37226396, w(1)), (37226400, w(1))], returns={'messages': {61855: item}})
        for attr in [0, 1, 2, 128, 255]:
            for queue in [0, 1, 2]:
                one('native_home_proc', [WIN, 2038, 0, 1985229328], f'run-selected-{attr}-{queue}', [(36334640, bytes([attr])), (36334644, w(CALLBACK)), (36334648, b'A:\\test.exe\x00')], returns={'queue_times': queue})
        for warning in [0, 1, 255]:
            for condition in [0, 1]:
                one('native_home_proc', [WIN, 96, 0, 0], f'create-warning-{warning}-{condition}', returns={'boot_warning': warning, 'return_condition': condition})
    if phase == 'real-gui':
        for category in range(10):
            for count in [0, 1, 3]:
                patch = [(37226708 + category * 4, w(count))]
                if category == 5:
                    for n in range(count):
                        patch.extend([(36324200 + n * 344 + 308, b'Real' + str(n).encode() + b'\x00'), (36324200 + n * 344 + 340, w(0))])
                one('native_launcher_select_category', [WIN, category, (category + 1) % 10], f'actual-send-get-invalidate-post-{category}-{count}', patch, returns={'messages': {61855: 4294967295}})
        for key in [103, 108]:
            for caret in [0, 1, 2]:
                one('native_home_proc', [WIN, 18, key, 0], f'actual-key-{key}-{caret}', [(37226492, w(1))], returns={'messages': {61855: caret, 61835: 3}})
        one('native_home_proc', [WIN, 18, 28, 0], 'actual-recursive-home-enter-notify', [(37226492, w(1))], returns={'messages': {61855: 4294967295}, 'recursive_home': True}, normalise=[(WIN + 116, 'native_home_proc')])
    report = {'result': 'PASS', 'records': len(records), 'per_function': dict(counts), 'scope': {'policy_GUI_dependencies': 'explicit boundary fixtures at each guest actual provider address; all target family bodies and C runtime/int bodies execute', 'no_NAND_or_GUI': True, 'old_family_entry_guards': 14, 'main_create_pointer_mapping': 'only out+24 must equal actual native_home_proc in each placement; raw checked before semantic mapping'}}
    if phase == 'real-gui':
        report['scope']['policy_GUI_dependencies'] = 'Actual C GetDlgItem/SendMessage/InvalidateRect/PostMessage and queue helpers execute. Only the independently unrecovered listbox/window procedure is a typed receiver fixture; exact flags/RAM and message payloads compared.'
        report['scope']['actual_C_provider_old_entry_guards'] = ['native_gui_GetDlgItem', 'native_gui_SendMessage', 'native_gui_PostMessage', 'native_gui_InvalidateRect', 'native_gui_internal_MainWindow', 'native_gui_internal_MessageQueue']
    with gzip.open(out / 'cases.json.gz', 'wt', encoding='utf-8') as f:
        json.dump(records, f)
    (out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    report.update(cases=records, per_function=dict(counts), case_count=len(records), function_calls=sum(counts.values()))
    return report
