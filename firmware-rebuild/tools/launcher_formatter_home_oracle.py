from launcher_home_policy_oracle import *

def exercise(guests, lookups, out, indices=(0,)):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    phase = 'format-contract'
    app_identity = None
    records = []
    counts = collections.Counter()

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
    for index in indices:
        for guest in guests:
            guest.expected_format_index = index
        x = index % 5 * 32 + 1
        y = index // 5 * 23 + 1
        one('native_home_proc', [WIN, 2, 0, y << 16 | x], 'native-sprintf-real-body-' + str(index), [(37226496, w(1)), (37226500, w(index)), (36335060, w(0))])
    return {'cases': records, 'per_function': dict(counts), 'case_count': len(records)}
