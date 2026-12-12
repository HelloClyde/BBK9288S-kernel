import collections,datetime,gzip,hashlib,json,random,struct
from pathlib import Path
from rtc_driver_oracle_common import *
FILTER=None

def exercise(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    counts = collections.Counter()
    diagnostics = []

    def one(short, args, label, writes=(), trace=False, setup=None, expected=None, psr=0, stimulus=None):
        if FILTER and FILTER not in label:
            return
        name = 'native_rtc_' + short
        initialize(guests, lookup)
        if setup:
            setup()
        values = []
        for i, g in enumerate(guests):
            (out / 'active-case.json').write_text(json.dumps({'function': name, 'label': label, 'guest': i, 'completed': len(records)}))
            g.remote.write(DATA, bytes([165]) * SIZE)
            for at, data in writes:
                g.remote.write(at, data)
            before = len(g.entry_trace)
            result, operations = g.run(lookup[i][name], args, trace=trace, psr=psr, subject=name, stimulus=stimulus)
            assert len(g.entry_trace) == before + 1
            if expected is not None:
                assert result == expected, (name, label, result, expected)
            value = {'return': result, 'RAM': g.remote.read(DATA, SIZE).hex(), 'flags': g.remote.read(FLAGS, 16).hex(), 'operations': operations}
            values.append(value)
            diagnostics.append({'function': name, 'label': label, 'guest': i, 'entry': g.entry_trace[-1], 'registers': g.raw_registers[-1], 'MMIO_instruction_groups': g.last_bus_instructions, 'external_MMIO_stimuli': g.last_stimuli, 'extra_MMIO_peeks_not_function_outputs': hardware_snapshot(g)})
        if values[1:] != values[:1] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'args': args, 'values': values}, indent=2))
            raise AssertionError((name, label))
        counts[name] += 1
        records.append({'function': name, 'label': label, 'args': args, 'return': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
            json.dump(diagnostics, f)
        (out / 'progress.json').write_text(json.dumps(records, indent=2))
        if len(records) % 50 == 0:
            print('RTC PASS', len(records), flush=True)
    for year in [0, 1, 4, 100, 400, 1600, 1601, 1700, 1800, 1900, 1901, 1996, 1999, 2000, 2004, 2024, 2049, 2050, 2100, 2400, 65535, 65536, 4294967295]:
        y = year & 65535
        expected = int(y % 4 == 0 and (y % 100 != 0 or y % 400 == 0))
        one('IsLeapYear', [year], 'leap-' + str(year), expected=expected)
    for year in [1601, 1700, 1900, 1901, 1999, 2000, 2004, 2024, 2049, 2050]:
        for month in range(1, 13):
            first = datetime.date(year, month, 1)
            next_month = datetime.date(year + 1, 1, 1) if month == 12 else datetime.date(year, month + 1, 1)
            for day in [1, (next_month - first).days]:
                expected = (datetime.date(year, month, day) - datetime.date(1601, 1, 1)).days
                one('DaysFrom1601', [year, month, day], f'days-{year}-{month}-{day}', expected=expected)
    for args in [(0, 1, 1), (1600, 1, 1), (2000, 0, 0), (2000, 13, 1), (2000, 255, 255), (65535, 1, 65535), (65536, 1, 1), (4294967295, 65537, 65537)]:
        one('DaysFrom1601', list(args), 'days-width-' + str(args))
    for year in [1900, 1901, 1904, 1999, 2000, 2024, 2049, 2050, 2051]:
        for month in [1, 2, 3, 12]:
            for day in [0, 1, 28, 29, 31, 32]:
                try:
                    d = datetime.date(year, month, day)
                    expected = d.weekday() if 1901 <= year <= 2050 else 0
                except ValueError:
                    expected = 0
                one('WeekForDate', [year, month, day], f'week-{year}-{month}-{day}', expected=expected)
    days = [0, 1, 30, 31, 58, 59, 60, 365, 366, 1094, 1095, 1096, 36524, 36525, 44983, 44984, 44985, 54420, 54421, 54422, 54423, 54786, 65534, 65535]
    for day in days:
        for pointers in [(DATA, DATA + 1, DATA + 2), (DATA, DATA, DATA), (DATA + 2, DATA + 3, DATA), (DATA, DATA + 2, DATA + 2)]:
            one('DateFromCounter', [day, *pointers], 'decode-day-' + str(day) + '-' + str(pointers))
    for pointers in [(DATA, DATA + 1, DATA + 2, DATA + 4), (DATA, DATA, DATA, DATA), (DATA + 2, DATA + 1, DATA, DATA + 2)]:
        one('ReadCounters', list(pointers), 'real-raw-read-' + str(pointers), trace=True)
    for args in [[0, 0, 0, 0], [59, 34, 5, 44984], [255, 59, 23, 54421], [4294967295, 256, 257, 65537], [7, 255, 255, 65535]]:
        one('WriteCounters', args, 'real-raw-write-' + str(args), trace=True)
    for name in ['ClearAlarmIRQ', 'EnableAlarmIRQ', 'DisableAlarmTime', 'EnableAlarmTime']:
        one(name, [], name + '-real-byte-effect', trace=True)
    for pointers in [(DATA, DATA + 16), (DATA + 2, DATA + 18), (DATA, DATA), (DATA, DATA + 2), (DATA + 2, DATA)]:
        one('GetCurrDateTime', list(pointers), 'real-get-' + str(pointers), trace=True)
    for days in [0, 65535, 54421]:
        one('GetWeek', [], 'live-week-' + str(days), trace=True, setup=lambda days=days: [g.run(lookup[i]['native_rtc_WriteCounters'], [0, 0, 0, days]) for i, g in enumerate(guests)], expected=(days + 1) % 7)
    result = {'result': 'PASS', 'case_count': len(records), 'per_function': dict(counts), 'cases': records, 'scope': 'real MMIO byte accesses observed after execution; no device response or function-result emulation; initial matrix excludes aggregate SDK setters until compiled caller is loaded'}
    with gzip.open(out / 'cases.json.gz', 'wt') as f:
        json.dump(records, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
