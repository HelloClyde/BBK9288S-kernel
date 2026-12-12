import collections,datetime,gzip,hashlib,json,random,struct
from pathlib import Path
from rtc_driver_oracle_common import *

def exercise(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    diagnostics = []
    counts = collections.Counter()

    def one(name, args, label, clock=(34, 5, 44984), stimulus=None, reads=None, observe=(), regions=()):
        initialize(guests, lookup, *clock)
        values = []
        for i, g in enumerate(guests):
            (out / 'active-case.json').write_text(json.dumps({'function': name, 'label': label, 'guest': i, 'completed': len(records)}))
            g.remote.write(DATA, bytes([165]) * SIZE)
            for at, size in regions:
                g.remote.write(at, bytes([105]) * size)
            at = len(g.entry_trace)
            ret, ops = g.run(lookup[i][name], args, trace=True, subject=name, observe=observe, stimulus=stimulus)
            entries = g.entry_trace[at:]
            if reads is not None:
                assert len([op for op in ops if op[0] == 'read' and 262484 <= int(op[1], 16) <= 262488]) == reads
            if observe:
                assert set(observe) <= {x['subject'] for x in entries}, ('expected actual C chain entries absent', entries)
            values.append({'return': ret, 'RAM': g.remote.read(DATA, SIZE).hex(), 'flags': g.remote.read(FLAGS, 16).hex(), 'operations': ops, 'regions': [g.remote.read(a, n).hex() for a, n in regions]})
            diagnostics.append({'function': name, 'label': label, 'guest': i, 'actual_entries': entries, 'registers': g.raw_registers[-1], 'MMIO_instruction_groups': g.last_bus_instructions, 'external_MMIO_stimuli': g.last_stimuli, 'extra_peeks': hardware_snapshot(g)})
        if values[1:] != values[:1] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'values': values}, indent=2))
            raise AssertionError((name, label))
        counts[name] += 1
        records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
            json.dump(diagnostics, f)
        (out / 'progress.json').write_text(json.dumps(records, indent=2))
        print('RTC CHAIN PASS', len(records), label, flush=True)
    for mismatches in [1, 3, 254, 255]:

        def perturb(bus, address, n=mismatches):
            if bus.read_count % 10 == 5 and bus.read_count // 10 < n:
                value = 35 if bus.read_count // 10 % 2 == 0 else 34
                bus.r.write(262485, bytes([value]))
                assert bus.r.read(262485, 1) == bytes([value])
                bus.inputs.append({'after_CPU_read_count': bus.read_count, 'actual_external_write': ['0x40155', value, 1]})
        one('native_rtc_ReadCounters', [DATA, DATA + 1, DATA + 2, DATA + 4], 'real-device-coherency-mismatches-' + str(mismatches), stimulus=perturb, reads=min(mismatches + 1, 255) * 10)
    for pointers in [(DATA, DATA + 4, DATA + 8, DATA + 12, DATA + 16, DATA + 20), (DATA, DATA, DATA, DATA, DATA, DATA)]:
        one('native_time_ReadClock', list(pointers), 'actual-TimeReadClock-six-output-order-' + str(pointers), observe=('native_rtc_GetCurrDateTime', 'native_rtc_ReadCounters', 'native_rtc_DateFromCounter', 'native_rtc_WeekForDate'))
    for args in [[42, 35, 5, 29, 2, 2024], [255, 59, 23, 31, 12, 2049], [12, 34, 5, 29, 2, 2024], [4294967295, 256, 257, 65537, 65537, 67437]]:
        changed = args != [12, 34, 5, 29, 2, 2024]
        targets = ['native_rtc_SetCurrDateTime', 'native_rtc_GetCurrDateTime', 'native_rtc_ReadCounters']
        if changed:
            targets += ['native_rtc_WriteCounters', 'native_rtc_ArmNextMinute', 'native_rtc_SetAlarmTime']
        one('native_time_WriteClock', args, 'actual-TimeWriteClock-six-scalars-' + str(args), observe=targets)
    for clock in [(34, 5, 44984), (0, 0, 0), (59, 23, 54421), (34, 5, 65535)]:
        one('native_fs_read_clock_record', [DATA], 'actual-FS-clock-record-' + str(clock), clock=clock, observe=('native_rtc_GetCurrDateTime', 'native_rtc_ReadCounters', 'native_rtc_DateFromCounter', 'native_rtc_WeekForDate'))
    result = {'result': 'PASS', 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'scope': 'actual counter retry stimuli are external byte writes to real MMIO, no read/result substitution; actual existing Time40 and FS C provider chains, old C entry guards active; consumer cases separate from new RTC15 subject coverage'}
    with gzip.open(out / 'cases.json.gz', 'wt') as f:
        json.dump(records, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
