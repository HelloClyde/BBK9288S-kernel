from launcher_home_scan_oracle import *

def exercise(guests, lookups, out, categories=(0, 3, 6, 9)):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    phase = 'scan-final'
    records = []
    counts = collections.Counter()
    observations = []
    gs = guests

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
    for category in categories:
        for guest in guests:
            guest.expected_format_specs = [(35543296, category + 1, 20), (35543304, 30, 32)]
        one([resource(kind=category, seed=n, filename=f'App{n}.exe'.encode()) for n in range(31)], 'native-real-capacity-format-' + str(category), safe_count={category: 30})
    return {'observations': observations, 'category_count': len(categories)}
