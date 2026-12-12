from launcher_home_oracle_common import *
NEW = list(NEW.values())
POOL = 36335080
PN = 246000 + 1032
COUNTS = 36581080
GA = 36324096
GN = 10984
K = 37225984
KN = 1024
w = lambda x: struct.pack('<I', x & 4294967295)
sha = lambda x: hashlib.sha256(x).hexdigest()
original = config.SOURCE.read_bytes()[64:]

def cstr(a):
    return original[a - 33554432:].split(b'\x00', 1)[0]

def text(r, a, limit=1024):
    return r.read(a, limit).split(b'\x00', 1)[0]

def resource(kind=0, offset=512, size=528, title=b'Title', filename=b'App.exe', seed=0):
    names = [35543160, 35543168, 35543176, 35543184, 35543216, 35543224, 35543232, 35543264, 35543272, 35543288, 35543280, 35543192, 35543240]
    raw = bytearray((i * 13 + seed * 17 & 255 for i in range(2048)))
    raw[12:16] = cstr(names[kind]) if kind < len(names) else b'NONE'
    raw[136:144] = w(offset) + w(size)
    raw[176:256] = title.ljust(80, b'\x00')[:80]
    return {'data': bytes(raw), 'filename': filename, 'kind': kind, 'offset': offset, 'size': size}

def run_phase(guests, lookups, out, phase):
    gs = guests
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    counts = collections.Counter()
    observations = []
    excluded_invalid_mock_returns = []

    def one(files, label, games=1, skip_post=0, safe_count=None, stack_byte=0):
        results = []
        rawresults = []
        for i, g in enumerate(gs):
            r = g.remote
            r.write(GA, b's' * GN)
            r.write(POOL, b'\xcc' * PN)
            r.write(K, bytes(KN))
            r.write(STACK - 12288, bytes([stack_byte]) * 16384)
            r.write(COUNTS, b''.join((w(17 + n) for n in range(10))))
            r.write(37226092, w(41746688))
            r.write(37226488, w(skip_post))
            if phase == 'read-chain':
                r.write(37296264, w(1))
                r.write(36735606, struct.pack('<H', 4))
                r.write(36735632, w(100))
                r.write(36806144, bytes(2))
                r.write(36806352, w(36806352) + w(36806352) + bytes([1, 1, 0, 0]))
            cursor = 0
            ff = 0
            leaf_count = 0

            def fill(address, index):
                b = bytearray(544)
                b[4:8] = w(files[index].get('file_size', 2048))
                b[18:18 + len(files[index]['filename'])] = files[index]['filename']
                b[540:544] = w(index + 2)
                r.write(address, b)

            def first(r, v):
                nonlocal cursor, ff
                assert v[18] < v[6] < STACK and v[18] < v[8] < STACK
                assert list(struct.unpack('<10I', r.read(COUNTS, 40))) == [0] * 10
                ff = v[8]
                cursor = 0
                if files:
                    fill(ff, 0)
                return (0 if files else 1, {'kind': 'findfirst', 'pattern': text(r, v[6], 40).hex(), 'attributes': v[7]})

            def next_entry(r, v):
                nonlocal cursor
                assert v[6] == ff
                cursor += 1
                if cursor < len(files):
                    fill(ff, cursor)
                return (0 if cursor < len(files) else 1, {'kind': 'findnext', 'index': cursor})

            def close(r, v):
                assert v[6] == ff
                return (0, {'kind': 'findclose', 'entries': cursor})

            def read(r, v):
                nonlocal leaf_count
                assert list(v[6:9]) == [0, cursor + 2, 4]
                assert v[18] < v[9] < STACK and v[9] + 2048 <= STACK
                status = files[cursor].get('read_status', 0)
                if status != -1:
                    r.write(v[9], files[cursor]['data'])
                leaf_count += 1
                return (status, {'kind': 'read_cluster', 'drive': v[6], 'cluster': v[7], 'sectors': v[8], 'data_sha256': sha(files[cursor]['data'])})

            def box(r, v):
                a = list(v[6:10])
                assert v[18] < a[1] < STACK and v[18] < a[2] < STACK
                return (0, {'kind': 'MessageBox', 'text': text(r, a[1], 32).hex(), 'caption': text(r, a[2], 20).hex(), 'window': a[0], 'flags': a[3]})

            def post(r, v):
                return (0, {'kind': 'PostMessage', 'args': list(v[6:10])})

            def enabled(r, v):
                return (games, {'kind': 'download_enabled', 'return': games})

            def mask(r, v):
                return (0, {'kind': 'access_mask'})
            handlers = {lookups[i]['native_fs_findfirst']: first, lookups[i]['native_fs_findnext']: next_entry, lookups[i]['native_fs_findclose']: close, lookups[i]['native_fs_read_cluster']: read, lookups[i]['native_gui_PostMessage']: post, boundary_address(lookups, i, 'native_launcher_backend_download_enabled'): enabled, boundary_address(lookups, i, 'native_launcher_backend_access_mask'): mask, boundary_address(lookups, i, 'native_launcher_backend_MessageBox'): box}
            if phase == 'read-chain':
                handlers.pop(lookups[i]['native_fs_read_cluster'])

                def block(r, v):
                    nonlocal leaf_count
                    assert list(v[6:9]) == [0, 100 + cursor * 4, 4], list(v[6:9])
                    assert v[18] < v[9] < STACK and v[9] + 2048 <= STACK
                    assert r.read(36806361, 1) == b'\x00', 'semaphore acquired before physical I/O'
                    r.write(v[9], files[cursor]['data'])
                    leaf_count += 1
                    return (0, {'kind': 'physical_block_read', 'args': list(v[6:9]), 'data_sha256': sha(files[cursor]['data'])})
                handlers[boundary_address(lookups, i, 'native_fs_block_read')] = block
            if i:

                def bad(r, v):
                    raise AssertionError(('old-launcher-body', hex(v[16]), label))
                handlers.update({int(f['start'], 16): bad for f in NEW})
                if phase == 'read-chain':
                    for provider in ['native_fs_read_cluster', 'native_fs_cluster_to_sector', 'native_ros_twai_sem', 'native_ros_sig_sem']:
                        handlers[lookups[0][provider]] = bad
            ret, events = g.run(lookups[i]['native_launcher_scan_downloaded'], [], handlers=handlers)
            raw = [r.read(GA, GN), r.read(POOL, PN), r.read(K, KN)]
            rawresults.append(raw)
            if phase == 'read-chain':
                assert r.read(36806361, 1) == b'\x01', 'semaphore released after physical I/O'
                raw.append(r.read(36806144, 220))
            results.append({'return': ret, 'events': events, 'RAM': [sha(x) for x in raw], 'counts': list(struct.unpack('<10I', r.read(COUNTS, 40))), 'cluster_calls': leaf_count})
        equal = results[0] == results[1] == results[2]
        if safe_count is None and (not equal):
            evidence = {'label': label, 'results': results, 'first_RAM_differences': []}
            for j, (a, z) in enumerate([(GA, GN), (POOL, PN), (K, KN)]):
                b0, b1 = (rawresults[0][j], rawresults[1][j])
                bad = [x for x in range(z) if b0[x] != b1[x]]
                if bad:
                    at = bad[0]
                    evidence['first_RAM_differences'].append({'address': hex(a + at), 'native': b0[max(0, at - 8):at + 32].hex(), 'C': b1[max(0, at - 8):at + 32].hex(), 'total_bytes': len(bad)})
            (out / 'first-difference.json').write_text(json.dumps(evidence, indent=2) + '\n')
            raise AssertionError(evidence)
        if safe_count is not None:
            assert results[1] == results[2], results
            for category, count in safe_count.items():
                assert results[1]['counts'][category] == count, (label, results)
            row = {'label': label, 'classification': 'explicit safety difference; NOT ordinary equivalence', 'native_equals_C': equal, 'stack_input_byte': stack_byte, 'results': results}
            snapshots = []
            folder = out / 'raw-observations'
            folder.mkdir(exist_ok=True)
            for implementation, blocks in enumerate(rawresults):
                filename = f'{len(observations):03d}-{implementation}.RAM.bin.gz'
                payload = b''.join(blocks)
                with gzip.open(folder / filename, 'wb') as stream:
                    stream.write(payload)
                snapshots.append({'implementation': ['original', 'linked', 'moved'][implementation], 'file': 'raw-observations/' + filename, 'uncompressed_sha256': sha(payload), 'regions': [{'address': hex(a), 'bytes': z} for a, z in [(GA, GN), (POOL, PN), (K, KN)]]})
            row['raw_RAM_snapshots'] = snapshots
            observations.append(row)
        else:
            records.append({'function': 'native_launcher_scan_downloaded', 'label': label, 'digest': sha(json.dumps(results[0], sort_keys=True).encode())})
            counts['native_launcher_scan_downloaded'] += 1
    if phase in ['scan', 'scan-final']:
        one([], 'empty')
        for kind in range(11):
            for enabled in [0, 1, 256, 255]:
                if enabled==256:
                    excluded_invalid_mock_returns.append({'function':'native_launcher_scan_downloaded',
                        'label':f'kind-{kind}-enabled-{enabled}','mock_return':enabled,
                        'reason':'Recovered permission provider has actual unsigned-char return contract; injected256 is not a valid returned byte.',
                        'executed_in_this_run':False,'ordinary_equivalence_case':False})
                    continue
                one([resource(kind=kind)], f'kind-{kind}-enabled-{enabled}', games=enabled)
        for kind, name in [(11, 35543200), (12, 35543248)]:
            one([resource(kind=kind, filename=cstr(name))], f'special-{kind}')
            one([resource(kind=kind)], f'special-other-name-{kind}')
        for offset in [0, 1, 136, 176, 256, 511, 512, 1024, 1519, 1520]:
            for size in [528, 529, 2048, 2147483647]:
                one([resource(offset=offset, size=size)], f'icon-defined-{offset}-{size}')
        for title_len in [0, 1, 31, 32, 33, 63, 79]:
            one([resource(title=b'T' * title_len)], f'title-defined-{title_len}')
        for n in [1, 2, 10, 29, 30]:
            one([resource(seed=i, filename=f'App{i}.exe'.encode()) for i in range(n)], f'capacity-defined-{n}')
        one([resource(kind=n, seed=n) for n in range(10)], 'ten-categories')
        one([resource()], 'skip-post-once', skip_post=1)
        for cat, special, before in [(3, 11, 22), (6, 12, 21)]:
            one([resource(kind=cat, seed=i) for i in range(before)] + [resource(kind=special, filename=cstr(35543200 if cat == 3 else 35543248))], f'special-capacity-defined-{cat}')
        for cat in [0, 9]:
            one([resource(kind=cat, seed=i) for i in range(31)], f'safe-31st-{cat}', safe_count={cat: 30})
        for offset in [1521, 1800, 2048, 4294967295]:
            for stack_byte in [0, 165]:
                one([resource(offset=offset)], f'safe-icon-offset-{offset}-stack{stack_byte}', safe_count={0: 0}, stack_byte=stack_byte)
        for size in [1, 527, 0, 4294967295, 2147483648]:
            one([resource(size=size)], f'safe-icon-size-{size}', safe_count={0: 0})
        for cat, special, before in [(3, 11, 23), (6, 12, 22)]:
            one([resource(kind=cat, seed=i) for i in range(before)] + [resource(kind=special, filename=cstr(35543200 if cat == 3 else 35543248))], f'safe-special-reservation-{cat}', safe_count={cat: before})
    if phase == 'read-chain':
        for kind in range(11):
            one([resource(kind=kind)], f'actual-C-read-ROS-{kind}')
        one([resource(kind=n, seed=n) for n in range(10)], 'actual-C-ten-resources')
    if phase == 'extra-safety-final':
        f = resource(filename=b'F' * 246)
        one([f], 'filename246-defined')
        for size in [0, 255, 256, 527, 528, 600, 1039, 1040, 2047]:
            f = resource()
            f['file_size'] = size
            one([f], f'file-size-{size}', **{} if size >= 1040 else {'safe_count': {0: 0}})
        for filename in [b'F' * 247, b'F' * 519, b'F' * 520]:
            one([resource(filename=filename)], f'filename-safe-{len(filename)}', safe_count={0: 0})
        one([resource(title=b'T' * 80)], 'title-no-NUL80', safe_count={0: 0})
        f = resource(seed=2)
        f['read_status'] = -1
        one([resource(seed=1), f], 'failed-second-read-retains-native-old-resource', safe_count={0: 1})
    if phase == 'safety-raw':
        for cat in [0, 9]:
            one([resource(kind=cat, seed=i) for i in range(31)], f'safe-31st-{cat}', safe_count={cat: 30})
        for offset in [1521, 1800, 2048, 4294967295]:
            for stack_byte in [0, 165]:
                one([resource(offset=offset)], f'safe-icon-offset-{offset}-stack{stack_byte}', safe_count={0: 0}, stack_byte=stack_byte)
        for size in [1, 527, 0, 4294967295, 2147483648]:
            one([resource(size=size)], f'safe-icon-size-{size}', safe_count={0: 0})
        for cat, special, before in [(3, 11, 23), (6, 12, 22)]:
            one([resource(kind=cat, seed=i) for i in range(before)] + [resource(kind=special, filename=cstr(35543200 if cat == 3 else 35543248))], f'safe-special-reservation-{cat}', safe_count={cat: before})
        for size in [0, 255, 256, 527, 528, 600, 1039]:
            f = resource()
            f['file_size'] = size
            one([f], f'file-size-{size}', safe_count={0: 0})
        for filename in [b'F' * 247, b'F' * 519, b'F' * 520]:
            one([resource(filename=filename)], f'filename-safe-{len(filename)}', safe_count={0: 0})
        one([resource(title=b'T' * 80)], 'title-no-NUL80', safe_count={0: 0})
        f = resource(seed=2)
        f['read_status'] = -1
        one([resource(seed=1), f], 'failed-second-read-retains-native-old-resource', safe_count={0: 1})
        pair = [next((r for r in observations if r['label'] == f'safe-icon-offset-2048-stack{x}')) for x in [0, 165]]
        assert pair[0]['results'][0]['RAM'] != pair[1]['results'][0]['RAM'], 'native old-stack output must differ'
        assert pair[0]['results'][1]['RAM'] == pair[1]['results'][1]['RAM'], 'C safe result independent of inactive old-stack byte'
    report = {'result': 'PASS', 'ordinary_records': len(records), 'ordinary_per_function': dict(counts), 'safety_observations': len(observations), 'all_safety_C_placements_equal': True, 'scope': {'FS': 'complete explicit find/read backend records; this matrix tests launcher parsing/policy, not FAT algorithms', 'runtime_formatter': 'real original one-fixed-argument variadic formatter; buffer lifetime/contents checked at MessageBox', 'runtime_memory_string_integer': 'real recovered C providers in both C modules', 'original_stack_dependent_data': 'raw native observations retained, never masked into ordinary equality', 'input_domain': 'successful complete2048B cluster read; supported type/title and bounded filename; valid 528B icon; capacity<=30 including reserved special groups', 'extra_safety': 'min(ff_fsize,2048) bounds the full 256B header and528B icon. Failed reads skip; finite filename/title termination checks avoid unbounded old-stack parsing; these error paths are not included in ordinary equality claim'}}
    if phase == 'read-chain':
        report['scope']['FS'] = 'Actual C read_cluster, cluster_to_sector, ROS twai_sem/sig_sem run; only find enumeration and physical block I/O are boundary fixtures. Semaphore count0 observed at physical I/O and restored1 afterward.'
        report['scope']['actual_C_provider_old_entry_guards'] = ['native_fs_read_cluster', 'native_fs_cluster_to_sector', 'native_ros_twai_sem', 'native_ros_sig_sem']
    with gzip.open(out / 'cases.json.gz', 'wt', encoding='utf-8') as f:
        json.dump(records, f)
    (out / 'safety-observations.json').write_text(json.dumps(observations, indent=2) + '\n')
    (out / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    report.update(cases=records, per_function=dict(counts), case_count=len(records), function_calls=sum(counts.values()))
    report['intentional_differences'] = observations
    report['excluded_invalid_mock_returns'] = excluded_invalid_mock_returns
    return report
