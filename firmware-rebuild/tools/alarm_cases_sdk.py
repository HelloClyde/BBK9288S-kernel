import collections,datetime,gzip,hashlib,json,struct
from pathlib import Path
from alarm_service_oracle_common import *
import alarm_service_fs_fixture as F
from alarm_image_inputs import checked_slot,SLOT,PROVIDER
def exercise(guests, lookup, out, meta, code):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    diagnostics = []
    ledger = []
    saved = []
    for i, g in enumerate(guests):
        old = g.remote.read(SLOT, 4)
        target = lookup[i][PROVIDER]
        ledger.append(checked_slot(g, target, old))
        saved.append((g, old, word(target)))
        if old != word(target):
            g.remote.write(SLOT, word(target))
        g.remote.write(SDK_BASE, code)
    try:
        for label, daily in [('disabled', [F.time(), F.time(), F.time()]), ('future', [F.time(6, 0, attr=129), F.time(), F.time()])]:
            values = []
            for i, g in enumerate(guests):
                F.mount(g, lookup[i], F.disk_image(F.payload(daily)))
                g.remote.write(16320, b'\xa5' * 8)
                ret, ops = g.run(SDK_BASE, [33555236], subject=PROVIDER, trace=True)
                values.append({'return': ret, **F.snapshot(g), 'MMIO': ops})
                diagnostics.append({'function': PROVIDER, 'label': 'real-SDK-' + label, 'guest': i, 'entry': g.entry_trace[-1], 'raw21': g.raw_registers[-1]})
            assert values[1:] == values[:1] * 2 and values[0]['return'] == (label == 'future'), (label, values)
            records.append({'function': PROVIDER, 'label': 'actual-SDK-int-void-' + label, 'return': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        result = {'result': 'PASS', 'cases': records, 'case_count': len(records), 'per_function': {PROVIDER: len(records)}, 'SDK_caller': meta, 'actual_ROM_inputs': ledger, 'scope': 'actual real22 SDK header int(void) caller; real FS/RTC, physical blocks only'}
        with gzip.open(out / 'cases.json.gz', 'wt') as f:
            json.dump(records, f)
        with gzip.open(out / 'diagnostics.json.gz', 'wt') as f:
            json.dump(diagnostics, f)
        (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
        return result
    finally:
        for g, old, new in reversed(saved):
            assert g.remote.read(SLOT, 4) == new
            if old != new:
                g.remote.write(SLOT, old)
            assert g.remote.read(SLOT, 4) == old
