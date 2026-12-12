import collections,datetime,gzip,hashlib,json,random,struct
from pathlib import Path
from rtc_driver_oracle_common import *
from rtc_driver_image_inputs import checked_SDK_slot
TABLE=0x2000324
SLOTS={'SetCurrDateTime':0x200089c,'GetCurrDateTime':0x20008a0,'DisableAlarmTime':0x20008a8,'GetWeek':0x20008ac}

def exercise(guests, lookup, out, probe, code):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    observations = []
    counts = collections.Counter()
    diagnostics = []
    slots = []
    symbols = {n: int(a, 16) for n, a in probe['symbols'].items()}
    for i, g in enumerate(guests):
        g.remote.write(SDK_BASE, code)
        g.void_entries.update((a for n, a in symbols.items() if n != 'rtc_probe_SDK_Week'))
        for short, slot in SLOTS.items():
            old = g.remote.read(slot, 4)
            target=lookup[i]['native_rtc_'+short]
            g.sdk_input_ledger.append(checked_SDK_slot(g,slot,'native_rtc_'+short,target,old))
            slots.append((g,slot,old,word(target)))
            if old!=word(target):g.remote.write(slot,word(target))

    def one(short, label, args=(), caller=None, time=None, date=None, clock=(34, 5, 44984), changes=(), stimulus=None, expected=None):
        initialize(guests, lookup, *clock)
        values = []
        name = 'native_rtc_' + short
        for i, g in enumerate(guests):
            (out / 'active-case.json').write_text(json.dumps({'function': name, 'label': label, 'guest': i, 'completed': len(records)}))
            g.remote.write(DATA, bytes([165]) * SIZE)
            if time is not None:
                g.remote.write(DATA + 256, time)
            if date is not None:
                g.remote.write(DATA + 288, date)
            for address, data in changes:
                g.remote.write(address, data)
            address = symbols[caller] if caller else lookup[i][name]
            callargs = [TABLE, DATA + 256, DATA + 288] if caller == 'rtc_probe_SDK_Set' else [TABLE, *args] if caller in ['rtc_probe_SDK_Get', 'rtc_probe_SDK_Week', 'rtc_probe_SDK_Disable'] else [lookup[i][name], DATA + 256] if caller == 'rtc_probe_Alarm' else list(args)
            ret, operations = g.run(address, callargs, trace=True, subject=name, stimulus=stimulus)
            entry = g.entry_trace[-1]
            if caller == 'rtc_probe_SDK_Set':
                assert bytes.fromhex(entry['entry_stack32'])[4:18] == time + date, ('actual 14B byvalue input', entry, time.hex(), date.hex())
            if caller == 'rtc_probe_Alarm':
                assert bytes.fromhex(entry['entry_stack32'])[4:12] == time
            if expected is not None:
                assert ret == expected
            values.append({'return': ret, 'RAM': g.remote.read(DATA, SIZE).hex(), 'flags': g.remote.read(FLAGS, 16).hex(), 'operations': operations})
            diagnostics.append({'function': name, 'label': label, 'guest': i, 'entry': entry, 'registers': g.raw_registers[-1], 'MMIO_instruction_groups': g.last_bus_instructions, 'external_MMIO_stimuli': g.last_stimuli, 'extra_MMIO_peeks_not_function_outputs': hardware_snapshot(g)})
        if values[1:] != values[:1] * 2:
            difference = {'function': name, 'label': label, 'values': values}
            (out / 'first-difference.json').write_text(json.dumps(difference, indent=2))
            raise AssertionError((name, label))
        counts[name] += 1
        records.append({'function': name, 'label': label, 'return': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
            json.dump(diagnostics, f)
        (out / 'progress.json').write_text(json.dumps(records, indent=2))
        print('RTC SDK PASS', len(records), label, flush=True)

    def tm(h, m, s=37, a=195, ms=42330, days=23205):
        return struct.pack('<BBBBHH', h, m, s, a, ms, days)

    def dt(y, m, d, w=105, r=150):
        return struct.pack('<HBBBB', y, m, d, w, r)
    try:
        one('SetCurrDateTime', 'sdk-set-unchanged-hour-minute-day-ignored-second-padding', caller='rtc_probe_SDK_Set', time=tm(5, 34), date=dt(2024, 2, 29))
        for h, m, s, y, mo, d in [(5, 35, 0, 2024, 2, 29), (0, 0, 59, 1901, 1, 1), (23, 59, 255, 2049, 12, 31), (23, 59, 255, 2050, 1, 1), (8, 7, 6, 2000, 2, 29), (255, 255, 255, 2024, 1, 1), (1, 2, 3, 0, 1, 1), (9, 8, 7, 2100, 1, 1), (7, 6, 5, 2024, 0, 0), (7, 6, 5, 2024, 255, 255)]:
            one('SetCurrDateTime', f'sdk-set-{h}-{m}-{s}-{y}-{mo}-{d}', caller='rtc_probe_SDK_Set', time=tm(h, m, s), date=dt(y, mo, d))
        for salt in [0, 255, 90]:
            one('SetCurrDateTime', 'sdk-set-all-unconsumed-lanes-' + str(salt), caller='rtc_probe_SDK_Set', time=tm(6, 7, salt, salt, salt * 257, salt * 257), date=dt(2024, 2, 29, salt, salt))
        for pointers in [(DATA, DATA + 16), (DATA + 2, DATA + 18), (DATA, DATA), (DATA, DATA + 2), (DATA + 2, DATA)]:
            one('GetCurrDateTime', 'sdk-get-preserved-fields-alias-' + str(pointers), args=pointers, caller='rtc_probe_SDK_Get')
        for clock in [(0, 0, 0), (59, 23, 54421), (34, 5, 65535), (255, 255, 44984)]:
            one('GetCurrDateTime', 'sdk-get-clock-' + str(clock), args=(DATA, DATA + 16), caller='rtc_probe_SDK_Get', clock=clock)
        for h, m in [(5, 34), (5, 35), (0, 0), (23, 59), (255, 255)]:
            for suppress in [0, 1]:
                one('SetAlarmTime', f'private-alarm-{h}-{m}-suppress-{suppress}', caller='rtc_probe_Alarm', time=tm(h, m), changes=[(FLAGS + 10, b'\x00'), (FLAGS + 13, bytes([suppress]))])
        one('SetAlarmTime', 'private-alarm-nonmatch-retains-prior-match-flag', caller='rtc_probe_Alarm', time=tm(7, 8), changes=[(FLAGS + 10, b'\x7f')])
        for clock in [(34, 5, 44984), (59, 5, 44984), (59, 23, 44984), (59, 23, 54421), (0, 0, 65535)]:
            one('ArmNextMinute', 'next-minute-' + str(clock), clock=clock)
        for days in [0, 44984, 54421, 65535]:
            one('GetWeek', 'sdk-week-' + str(days), caller='rtc_probe_SDK_Week', clock=(34, 5, days), expected=(days + 1) % 7)
        one('DisableAlarmTime', 'sdk-disable-software-gate-only', caller='rtc_probe_SDK_Disable')
        result = {'result': 'PASS', 'cases': records, 'case_count': len(records), 'per_function': dict(counts), 'live_input_observation_count': len(observations), 'scope': 'real SDK 22-header typed callers, actual 14B Set and 8B private Alarm entry stack checks, real MMIO bus accesses; extra async peeks diagnostics only; unequal live hardware inputs kept outside differential PASS counts'}
        with gzip.open(out / 'cases.json.gz', 'wt') as f:
            json.dump(records, f)
        (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
        return result
    finally:
        for g, slot, old, new in reversed(slots):
            assert g.remote.read(slot,4)==new
            if old!=new:g.remote.write(slot,old)
            assert g.remote.read(slot,4)==old
