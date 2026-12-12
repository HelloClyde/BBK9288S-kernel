import collections,datetime,gzip,hashlib,json,struct
from pathlib import Path
from alarm_service_oracle_common import *
import alarm_service_fs_fixture as F
def s32(v):
    return (v & 2147483647) - (v & 2147483648)

def q(a, b):
    return abs(a) // abs(b) * (-1 if (a < 0) != (b < 0) else 1)

def days(y, m, d):
    p = s32(y - 1)
    v = s32(s32(p * 365) + q(p, 4) - q(p, 100) + q(p, 400))
    if m == 1:
        return s32(v + d) & 4294967295
    if m == 2:
        return s32(v + 31 + d) & 4294967295
    x = q(s32(13 * s32(m + 1)), 5)
    x = s32(x + s32(28 * s32(m - 1)) + d + int(y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)))
    return s32(v - 7 + x) & 4294967295

def exercise(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    rows = []
    counts = collections.Counter()
    diagnostics = []

    def one(short, args, label, writes=(), expected=None):
        name = 'native_alarm_' + short
        values = []
        for i, g in enumerate(guests):
            g.remote.write(DATA, b'\xa5' * SIZE)
            for a, data in writes:
                g.remote.write(a, data)
            ret, ops = g.run(lookup[i][name], [x & 4294967295 for x in args], subject=name)
            if expected is not None:
                assert ret == expected, (name, label, ret, expected)
            values.append({'return': ret, 'RAM': g.remote.read(DATA, SIZE).hex()})
            diagnostics.append({'function': name, 'label': label, 'guest': i, 'entry': g.entry_trace[-1], 'raw21': g.raw_registers[-1]})
        if values[1:] != values[:1] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'values': values}, indent=2))
            raise AssertionError((name, label))
        counts[name] += 1
        rows.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
    for y in [1, 1601, 1901, 2000, 2006, 2024, 2049]:
        for m in [1, 2, 3, 5, 12]:
            for d in [1, 28]:
                one('DaysFromOrigin', [y, m, d], f'ordinal-{y}-{m}-{d}', expected=days(y, m, d))
    for y, m, d in [(-2147483648, 3, 1), (-400, 2, 29), (-1, 1, 1), (0, 3, 1), (2147483647, 12, 31), (2006, -1, 0), (2006, 13, -1), (2006, 2147483647, 2147483647)]:
        one('DaysFromOrigin', [y, m, d], f'ordinal-raw-{y}-{m}-{d}', expected=days(y, m, d))
    valid = [1901, 1, 1, 0, 0, 0]
    for args in [valid, [2000, 2, 29, 23, 59, 59], [2024, 2, 29, 12, 30, 30], [2049, 12, 31, 23, 59, 59]]:
        one('ValidDateTime', args, 'valid-six-' + str(args), expected=1)
    for index, values in [(0, [1900, 2050, -1, 2147483647]), (1, [0, 13, -1]), (2, [0, 32, -1]), (3, [-1, 24]), (4, [-1, 60]), (5, [-1, 60])]:
        for v in values:
            args = valid[:]
            args[index] = v
            one('ValidDateTime', args, 'invalid-six-' + str(args), expected=0)
    for args in [[1900, 2, 29, 0, 0, 0], [2001, 2, 29, 0, 0, 0], [2000, 2, 30, 0, 0, 0]]:
        one('ValidDateTime', args, 'invalid-leap-' + str(args), expected=0)
    values = [(0, 0, 0, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (54421, 23, 59, 59)]
    for a in values:
        for b in values:

            def tm(x):
                return struct.pack('<BBBBHH', x[1], x[2], x[3], 165, 23205, x[0])
            one('TimeAfter', [DATA, DATA + 16], 'time-order-' + str((a, b)), writes=[(DATA, tm(a)), (DATA + 16, tm(b))], expected=int(a > b))
    for text in [b'', b'file', b'file.ext', b'a:\\file.ext', b'a:\\dir\\file.ext', b'\\', b'a:\\dir\\', bytes.fromhex('613a5cd6d0cec45cd6d0cec42e626461'), b'a:\\x\\a.b.c']:
        for alias in [False, True]:
            source = DATA + 512
            dest = source if alias else DATA + 1280
            one('CopyDirectoryPrefix', [dest, source], 'directory-prefix-' + str((text.hex(), alias)), writes=[(source, text + b'\x00')], expected=dest)
    result = {'result': 'PASS', 'case_count': len(rows), 'cases': rows, 'per_function': dict(counts), 'scope': 'ordinary first calendar, six-argument stack ABI, time ordering and directory prefix only; no file service safety candidates claimed'}
    with gzip.open(out / 'cases.json.gz', 'wt') as f:
        json.dump(rows, f)
    with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
        json.dump(diagnostics, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
