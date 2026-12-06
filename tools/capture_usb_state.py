"""Read USB reentry RAM diagnostics through the identified Debug CDC device.

No target memory writes, file transfers, USB-mode changes or stop requests.
Use the exact build's kernel.json; a different image ID is rejected.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'debugger'))
from host.client import Client, ports

FIELDS = ('phase', 'prepares', 'tick', 'task_state', 'saved_sp', 'misc',
          'usb_irq_enable', 'usb_irq_pending', 'msc_active', 'attach_started',
          'recovery', 'native_vbus_status', 'control', 'bus_suspend',
          'mailbox_master', 'mailbox_slave')
PHASES = {1: 'before disk reset', 2: 'after disk prepare',
          3: 'after disk window exit', 4: 'before Debug claim',
          5: 'native disk window event', 6: 'unplugged exit key', 7: 'preserved native cold first entry'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('metadata', type=Path, help='kernel.json from the exact build')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--port', help='Must be a detected 1209:9288 device')
    a = p.parse_args()
    meta = json.loads(a.metadata.read_text(encoding='utf-8'))
    symbols = {k: int(v, 16) for k, v in meta['symbols'].items()}
    expected = int(meta['usb_modes']['debug_image_id'], 16)
    candidates = ports()
    selected = [x for x in candidates if not a.port or x['port'].upper() == a.port.upper()]
    if len(selected) != 1:
        raise RuntimeError('Expected one matching experimental Debug device: ' + str(candidates))
    result = {'scope': __doc__, 'port': selected[0]['port'],
              'kernel_sha256': meta['output_sha256']}
    with Client(selected[0]['port'], timeout=5) as c:
        status = c.status()
        if status['image_id'] != expected:
            raise RuntimeError(f"Image mismatch: device={status['image_id']:#x}, metadata={expected:#x}")
        result.update(identity=c.identity, status=status)
        def words(address, count):
            if address & 3 or not 0x02000000 <= address <= 0x02800000 - count * 4:
                raise ValueError('Refusing invalid RAM range')
            return list(struct.unpack('<' + 'I' * count, c.read_memory(address, count * 4)))
        result['runtime'] = {k: words(symbols[k], 1)[0] for k in
                             ('debug_state', 'debug_error', 'usb_disk_error', 'usb_disk_prepares')}
        result['menu'] = words(symbols['usb_menu_diagnostic'], 6)
        address = symbols['usb_disk_trace']
        if not 0x02416000 <= address <= 0x0241f000 - 520:
            raise ValueError('Trace symbol outside reserved debug region')
        trace = words(address, 130)
        if trace[0] not in (1, 2):
            raise RuntimeError('Unsupported trace version')
        result['trace_version'], result['trace_count'] = trace[:2]
        records = []
        def decode(row, sequence):
            record = dict(zip(FIELDS, row[:16]))
            record.update(sequence=sequence, phase_name=PHASES.get(row[0], 'unknown'),
                          saved_stack=[f'0x{x:08x}' for x in row[16:28 if trace[0] == 2 else 32]],
                          native_wait_return=f'0x{row[25]:08x}')
            if trace[0] == 2:
                names = ('control', 'status', 'xcvr', 'main_status',
                         'sie_status', 'sie_enable', 'ep0_control', 'ep0_max',
                         'ep0_in', 'ep0_out', 'device_address', 'revision',
                         'setup_type', 'setup_request', 'setup_value_high', 'setup_length_low')
                values = [word >> (8 * byte) & 255 for word in row[28:32] for byte in range(4)]
                record['usb_registers_valid'] = row[28:32] != [0xffffffff] * 4
                record['usb_registers'] = dict(zip(names, values))
            return record
        for seq in range(max(0, trace[1] - 4), trace[1]):
            row = trace[2 + (seq & 3) * 32:2 + ((seq & 3) + 1) * 32]
            records.append(decode(row, seq + 1))
        if trace[0] == 2:
            live = words(address + 520, 32)
            result['last_wired_sample'] = decode(live, 0) if live[0] == 5 else None
        result['records'] = records
        if words(address + 4, 1)[0] != trace[1]:
            raise RuntimeError('Trace changed during read; capture again while the menu is idle')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f"Captured {len(records)} RAM records to {a.output.resolve()}; no target writes")


if __name__ == '__main__':
    main()
