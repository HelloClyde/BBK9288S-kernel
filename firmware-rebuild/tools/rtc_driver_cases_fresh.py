import collections,datetime,gzip,hashlib,json,random,struct
from pathlib import Path
from rtc_driver_oracle_common import *

def exercise(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    diagnostics = []
    counts = collections.Counter()
    cases = [('ReadCounters', [DATA, DATA + 1, DATA + 2, DATA + 4], 'fresh-real-second12-separate'), ('ReadCounters', [DATA, DATA, DATA, DATA], 'fresh-real-second12-aliased'), ('GetCurrDateTime', [DATA, DATA + 16], 'fresh-real-second12-SDK-layout'), ('GetCurrDateTime', [DATA, DATA], 'fresh-real-second12-output-alias'), ('GetWeek', [], 'fresh-real-week')]
    for short, args, label in cases:
        name = 'native_rtc_' + short
        values = []
        for i, g in enumerate(guests):
            assert g.remote.read(262484, 1) == b'\x0c', 'dedicated fresh RTC guests required; seconds are readonly and cannot be snapshot-restored after reset'
            g.remote.write(262481, b'\x00')
            g.remote.write(DATA, bytes([165]) * SIZE)
            g.remote.write(FLAGS, b'Z' * 16)
            g.remote.write(FLAGS + 13, b'\x01')
            ret, ops = g.run(lookup[i][name], args, trace=True, subject=name)
            if short != 'GetWeek':
                assert ['read', '0x40154', 12, 1] in ops
            values.append({'return': ret, 'RAM': g.remote.read(DATA, SIZE).hex(), 'flags': g.remote.read(FLAGS, 16).hex(), 'operations': ops})
            diagnostics.append({'function': name, 'label': label, 'guest': i, 'entry': g.entry_trace[-1], 'registers': g.raw_registers[-1], 'MMIO_instruction_groups': g.last_bus_instructions, 'extra_peeks': hardware_snapshot(g)})
        assert values[1:] == values[:1] * 2, (name, label, values)
        counts[name] += 1
        records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
    result = {'result': 'PASS', 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'scope': 'actual fresh stopped RTC second12 before reset; no hardware-read substitution'}
    with gzip.open(out / 'cases.json.gz', 'wt') as f:
        json.dump(records, f)
    with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
        json.dump(diagnostics, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
