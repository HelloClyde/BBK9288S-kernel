# SPDX-License-Identifier: Apache-2.0
"""Check the built-in format progress handlers against the factory ROM.

Run only the two registered progress handlers inside isolated QEMU guests.
Stop at the GUI boundary, without entering a format loop or mounting media.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from test_c_recovery import Guest, STACK, STOP, config


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'profiles/system-c-recovery-9288s.json'
TEST_HANDLE = 0x271b000
BOOT = 'native_gui_boot_FormatProgress'
DIALOG = 'native_format_Progress'
SAMPLES = {
    BOOT: (0, 1, 8, 9, 10, 49, 50, 98, 99, 100),
    DIALOG: (*range(101), -1, -11, 0x7fffffff, -0x80000000),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def event(remote, registers, call):
    if call == 'paint':
        return ['paint', registers[6]]
    if call == 'message':
        return ['message', *registers[6:10]]
    text = registers[8]
    require(STACK - 1024 < text <= STACK - 12, 'boot string outside local buffer')
    content = remote.read(text, 12)
    require(b'\0' in content, 'unterminated progress display')
    return ['draw', registers[6], registers[7], content.split(b'\0')[0].hex()]


def invoke(remote, start, value, targets):
    # ABI: R6 is the single int parameter, R4 the result, SP points at the return PC.
    before = [0x13579bdf ^ i * 0x01010101 for i in range(21)]
    before[6] = value & 0xffffffff
    before[15:19] = [0, start, 0, STACK]
    remote.write(STACK, struct.pack('<I', STOP))
    remote.write(STACK - 1024, b'\xae' * 16)
    remote.setregs(before)
    events = []
    for _ in range(6):
        require(remote.command('c').startswith(('T05', 'S05')), 'guest stopped unexpectedly')
        after = remote.regs()
        if after[16] == STOP:
            break
        require(after[16] in targets, 'unexpected breakpoint')
        events.append(event(remote, after, targets[after[16]]))
        # Model a successful return from the drawing or notification routine.
        # The result is ignored by both handlers.
        after[16], = struct.unpack('<I', remote.read(after[18], 4))
        after[18] += 4
        after[4] = 0
        remote.setregs(after)
    require(after[16] == STOP and after[18] == STACK + 4, 'return PC or SP changed')
    require(after[4] == 1 and after[:4] == before[:4] and after[15] == 0, 'return ABI')
    require(remote.read(STACK - 1024, 16) == b'\xae' * 16, 'guard changed')
    return events


def expected(name, value):
    if name == BOOT:
        return [['draw', 104, 40, f'{value:3d}'.encode('ascii').hex()]]
    # Match the signed 32-bit value after addition, including wrap at INT_MAX.
    following = ((value + 1 + 0x80000000) & 0xffffffff) - 0x80000000
    if following % 10:
        return []
    return [['paint', 1], ['message', TEST_HANDLE, 0xf0a4, 0, 0],
            ['message', TEST_HANDLE, 0xb1, 0, 0], ['paint', 0]]


def exercise(binary, addresses, bar, out, tag):
    calls = {addresses['native_gui_SetInstantPaint']: 'paint',
             addresses['native_gui_SendMessage']: 'message',
             addresses['native_input_DrawCalibrationText']: 'draw'}
    require(len(calls) == 3 and not set(calls) & {addresses[BOOT], addresses[DIALOG]}, 'GUI entries')
    guest = Guest(binary, out, 'progress-' + tag)
    rows = {}
    try:
        remote = guest.remote
        remote.sock.settimeout(8)
        for pc in calls:
            require(remote.command(f'Z0,{pc:x},2') == 'OK', 'GUI breakpoint')
        remote.write(bar, struct.pack('<I', TEST_HANDLE))
        for name, samples in SAMPLES.items():
            rows[name] = []
            for value in samples:
                seen = invoke(remote, addresses[name], value, calls)
                require(seen == expected(name, value), (tag, name, value, seen))
                rows[name].append([value, seen])
    finally:
        guest.close()
    return dict(kernel=digest(binary), values=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=ROOT / 'build')
    parser.add_argument('--out', type=Path, required=True, help='new directory for logs and report')
    args = parser.parse_args()
    profile = json.loads(SPEC.read_bytes())
    require(digest(config.SOURCE) == profile['source_sha256'], 'unexpected factory input')
    bar = profile['fixed_RAM_objects']['native_format_ProgressBar']
    require(bar['bytes'] == 4, 'expected a 32-bit window handle')
    address = int(bar['address'], 16)
    factory = {f['name']: int(f['start'], 16) for f in profile['functions']}
    targets = {'factory': (config.SOURCE, factory)}
    for role in ('system-linked', 'system-moved'):
        folder = args.build / role
        meta = json.loads((folder / 'kernel-system-C.json').read_bytes())
        image = folder / 'kernel-system-C.bin'
        require(digest(image) == meta['output_sha256'], 'kernel mismatch ' + role)
        targets[role] = (image, {k: int(v, 16) for k, v in meta['symbols'].items() if k in factory})
    args.out.mkdir(parents=True, exist_ok=False)
    runs = {name: exercise(path, table, address, args.out, name)
            for name, (path, table) in targets.items()}
    for role in runs:
        require(runs[role]['values'] == runs['factory']['values'], 'progress mismatch ' + role)
    count = sum(map(len, SAMPLES.values()))
    report = dict(result='PASS', vm=digest(config.QEMU), profile=digest(SPEC),
                  driver=digest(Path(__file__)), images=runs, cases_per_image=count,
                  total=count * len(runs), media_access=False, hardware=False,
                  scope='Both callbacks executed. Drawing and message calls observed only at entry.')
    with (args.out / 'progress.json').open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print('PASS', report['total'], 'callback invocations')


if __name__ == '__main__':
    main()
