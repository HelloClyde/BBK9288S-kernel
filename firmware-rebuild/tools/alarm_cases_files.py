import collections,datetime,gzip,hashlib,json,struct
from pathlib import Path
from alarm_service_oracle_common import *
from alarm_service_oracle_common import opcode_entries
import alarm_service_fs_fixture as F
def default_return_witness(g, lookup):
    entry = lookup['native_alarm_WriteDefaults']
    m = Image(g.remote.read(entry, 4096), entry, entry, entry + 4096, opcode_entries())
    flow = m.trace(entry)
    sites = flow['calls'][lookup['native_runtime_malloc']]
    assert len(sites) == 1
    call = m.decode(int(sites[0]['address'], 16))
    at = m.decode(call.end).end if call.delayed else call.end

    def returned(r, v):
        assert v[4]
        if not g.index:
            assert r.read(v[18] + 227, 1) == r.read(v[18] + 455, 1) == b'\x00', 'ordinary sample explicitly controls original entry scratch to zero'
        g.normal_payload_witness = {'return_PC': hex(v[16]), 'allocated_payload': hex(v[4]), 'native_tail_input_zero': g.index == 0}
    g.return_observers = {at: returned}

def exercise(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    counts = collections.Counter()
    traces = []

    def sequence(actions, label, *, disk=None, writes=(), clock=None):
        for i, g in enumerate(guests):
            g.return_observers = {}
            F.mount(g, lookup[i], disk if disk is not None else F.disk_image())
            g.remote.write(DATA, b'\xa5' * SIZE)
            g.remote.write(16320, b'\xa5' * 8)
            if clock is not None:
                minute, hour, days = clock
                g.run(lookup[i]['native_rtc_WriteCounters'], [0, minute, hour, days])
                g.remote.write(262481, b'\x00')
                g.remote.write(262482, b'\x03')
                g.remote.write(262483, b'\xff')
                g.remote.write(262791, b'\x02')
            for at, data in writes:
                g.remote.write(at, data)
        for name, args in actions:
            values = []
            for i, g in enumerate(guests):
                (out / 'active-case.json').write_text(json.dumps({'function': name, 'label': label, 'guest': i, 'completed': len(records)}))
                g.remote.write(STACK - 16384, bytes(16640))
                g.return_observers = {}
                if name == 'native_alarm_WriteDefaults':
                    default_return_witness(g, lookup[i])
                first = len(g.entry_trace)
                ret, ops = g.run(lookup[i][name], args, subject=name, trace=name == 'native_alarm_GetNewestAlarmInfo')
                values.append({'return': ret, 'RAM': g.remote.read(DATA, SIZE).hex(), **F.snapshot(g), 'MMIO': ops})
                traces.append({'function': name, 'label': label, 'guest': i, 'entries': g.entry_trace[first:], 'raw21': g.raw_registers[-1], 'controlled_zero_payload_witness': getattr(g, 'normal_payload_witness', None) if name == 'native_alarm_WriteDefaults' else None})
            if values[1:] != values[:1] * 2:
                (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'values': values, 'different_fields': [[k for k in values[0] if values[0][k] != v[k]] for v in values[1:]]}, indent=2))
                raise AssertionError((name, label))
            counts[name] += 1
            records.append({'function': name, 'label': label, 'return': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest(), 'entry_scratch_zero_precondition': True})
            with gzip.open(out / 'cases.json.gz', 'wt') as f:
                json.dump(records, f)
            (out / 'progress.json').write_text(json.dumps(records, indent=2))
            if len(records) % 10 == 0:
                print('ALARM ORDINARY FILE PASS', len(records), flush=True)
        return records[-1]
    row = sequence([('native_alarm_OpenSettings', [DATA])], 'open-existing-complete1524')
    assert row['return'] == 1
    for i, g in enumerate(guests):
        file = struct.unpack('<I', g.remote.read(DATA, 4))[0]
        assert file in struct.unpack('<100I', g.remote.read(36735204, 400))
        assert g.run(lookup[i]['native_fs_fclose'], [file])[0] == 0
    row = sequence([('native_alarm_WriteDefaults', [])], 'write-defaults-controlled-zero-entry-scratch')
    assert row['return'] == 1
    for h, m, s, attr, ms, days in [(0, 0, 0, 128, 0, 0), (23, 59, 59, 129, 999, 54421), (5, 34, 12, 160, 123, 44984), (5, 34, 12, 192, 0, 44984), (1, 2, 3, 223, 999, 38471)]:
        row = sequence([('native_alarm_ValidateDailyTime', [DATA])], 'daily-valid-retained-fields-' + str((h, m, s, attr, ms, days)), writes=[(DATA, F.time(h, m, s, attr, ms, days))])
        assert row['return'] == 1
    for text in [b'a:\\file.ext', b'a:\\dir\\file.wav', b'a:\\dir\\a.b.c', b'a:\\dir\\.hidden', b'a:\\dir\\trailing.', bytes.fromhex('613a5cd6d0cec45cd6d0cec42e626461')]:
        for alias in [False, True]:
            src = DATA + 512
            dst = src if alias else DATA + 1280
            row = sequence([('native_alarm_CopyStem', [dst, src])], 'stem-normal-' + str((text.hex(), alias)), writes=[(src, text + b'\x00')])
            assert row['return'] == dst
    vectors = [('factory-format', F.record()), ('leap', F.record(2024, 2, 29, t=F.time(5, 34, 12, 1))), ('last-valid', F.record(2049, 12, 31, t=F.time(23, 59, 59, 1, 999, 54421))), ('label12', F.record(label=b'L' * 12))]
    for attr in [0, 1, 2, 8, 9, 64, 65, 113]:
        vectors.append(('attr-retained-' + str(attr), F.record(t=F.time(attr=attr, days=38471))))
    reserved = bytearray(F.record())
    reserved[5] = 90
    reserved[227] = 165
    vectors.append(('existing-file-reserved5-and227-preserved', bytes(reserved)))
    for n in [1, 98, 99]:
        vectors.append(('basename-width-' + str(n), F.record(path=b'a:\\dir\\' + b'b' * n + b'.wav')))
    for label, record in vectors:
        row = sequence([('native_alarm_ValidateRecord', [DATA])], 'record-valid-' + label, writes=[(DATA, record)])
        assert row['return'] == 1
    scenarios = [('none-enabled', [F.time(), F.time(), F.time()], [F.record() for _ in range(5)], None), ('one-future', [F.time(6, 0, attr=129), F.time(), F.time()], [F.record() for _ in range(5)], None), ('equal-now-roll', [F.time(5, 34, 12, 129), F.time(), F.time()], [F.record() for _ in range(5)], None), ('periodic-mode1', [F.time(5, 0, attr=193), F.time(6, 0, attr=161), F.time(7, 0, attr=129)], [F.record() for _ in range(5)], None), ('dated-past-fallback', [F.time(), F.time(), F.time()], [F.record(t=F.time(0, 0, attr=1, days=38471)), *[F.record() for _ in range(4)]], None), ('dated-future-before-daily', [F.time(23, 59, attr=129), F.time(), F.time()], [F.record(2024, 2, 29, t=F.time(6, 1, attr=1)), *[F.record() for _ in range(4)]], None), ('eight-enabled-order', [F.time(9, 0, attr=129), F.time(8, 0, attr=129), F.time(7, 0, attr=129)], [F.record(2024, 2, 29, t=F.time(6, 59 - i, attr=1)) for i in range(5)], None), ('last-day-periodic-wrap', [F.time(23, 59, 0, 129), F.time(), F.time()], [F.record() for _ in range(5)], (59, 23, 54421))]
    for label, daily, rs, clock in scenarios:
        sequence([('native_alarm_GetNewestAlarmInfo', []), ('native_alarm_GetNewestAlarmInfo', [])], 'selection-warm-repeat-' + label, disk=F.disk_image(F.payload(daily, rs)), clock=clock)
    result = {'result': 'PASS', 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'scope': 'normal complete1524 file, valid calendar/daily/record/path/selection/repeats, actual C FS and RTC; explicit zero entry scratch for direct WriteDefaults; nonzero-tail compatibility observations retained separately; no new fault/unsafe-prefix experiments'}
    with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
        json.dump(traces, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
