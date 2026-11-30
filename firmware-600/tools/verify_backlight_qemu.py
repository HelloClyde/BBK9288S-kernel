"""Execute real C33 backlight routines against QEMU MMIO, without a NAND.

This proves instruction encoding, control flow and register effects. QEMU
does not model the physical 600 backlight circuit; hardware acceptance is
separate. No existing emulator instance or physical device is contacted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import time

from patch_firmware import INIT, SET, GET, CALLS, validate_knl

REGS = (0x00300F46, 0x00300F47, 0x00300021, 0x00300049,
        0x000402D9, 0x000402DA)
SENTINEL = 0x027FF000
STACK = 0x00003E00


class Remote:
    def __init__(self, port):
        self.sock = socket.create_connection(('127.0.0.1', port), timeout=5)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.command('qSupported')

    def recv_exact(self, size):
        result = b''
        while len(result) < size:
            part = self.sock.recv(size - len(result))
            if not part:
                raise RuntimeError('QEMU GDB connection closed')
            result += part
        return result

    def command(self, command):
        raw = command.encode()
        self.sock.sendall(b'$' + raw + b'#' + f'{sum(raw) & 255:02x}'.encode())
        assert self.recv_exact(1) == b'+'
        while self.recv_exact(1) != b'$':
            pass
        payload = b''
        while True:
            byte = self.recv_exact(1)
            if byte == b'#':
                break
            payload += byte
        assert int(self.recv_exact(2), 16) == sum(payload) & 255
        self.sock.sendall(b'+')
        return payload.decode()

    def write(self, addr, data):
        reply = self.command(f'M{addr:x},{len(data):x}:' + data.hex())
        assert reply == 'OK', (hex(addr), reply)

    def read(self, addr, size=1):
        return bytes.fromhex(self.command(f'm{addr:x},{size:x}'))

    def invoke(self, address, argument=0, return_to=SENTINEL):
        self.write(STACK, struct.pack('<I', return_to))
        values = [0] * 21
        values[6] = argument
        values[16], values[18] = address, STACK
        assert self.command('G' + struct.pack('<21I', *values).hex()) == 'OK'
        assert self.command(f'Z0,{return_to:x},2') == 'OK'
        stop = self.command('c')
        assert stop.startswith(('T05', 'S05')), stop
        registers = struct.unpack('<21I', bytes.fromhex(self.command('g')))
        assert registers[16] == return_to, registers[16]
        assert self.command(f'z0,{return_to:x},2') == 'OK'
        return registers


def run(qemu: Path, kernel: Path, donor=False, machine='bbk9288s'):
    with socket.socket() as reserve:
        reserve.bind(('127.0.0.1', 0))
        port = reserve.getsockname()[1]
    log_path = kernel.parent / ('qemu-600-reference.log' if donor else 'qemu-backlight.log')
    environment = dict(os.environ)
    environment['PATH'] = str(qemu.parent) + os.pathsep + environment.get('PATH', '')
    checks = []
    with log_path.open('w', encoding='utf-8') as log:
        process = subprocess.Popen(
            [str(qemu), '-M', machine, '-kernel', str(kernel), '-S',
             '-display', 'none', '-monitor', 'none', '-serial', 'none',
             '-gdb', f'tcp:127.0.0.1:{port}'],
            stderr=log, stdout=subprocess.DEVNULL, env=environment,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        remote = None
        try:
            deadline = time.monotonic() + 10
            while True:
                try:
                    remote = Remote(port)
                    break
                except ConnectionRefusedError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError(f'QEMU failed to start; see {log_path}')
                    time.sleep(0.05)
            init = 0x0200A26E if donor else INIT
            setter = 0x0200A2A0 if donor else SET
            for seed in (0x00, 0xFF, 0x55, 0xAA):
                for address in REGS:
                    remote.write(address, bytes([seed]))
                remote.invoke(init)
                actual = {f'{a:08x}': remote.read(a)[0] for a in REGS}
                assert actual['00300f47'] == seed | 0x10
                assert actual['00300021'] == seed | 0x20
                assert actual['00300049'] == (seed & ~0x08) | 0x04
                assert actual['000402da'] == seed | 0x08
                assert actual['000402d9'] & 0x08
                assert actual['00300f46'] & 0x10
                checks.append({'seed': seed, 'init': actual})
                # The actual 600 reference exposes three brightness modes;
                # only 0/1 correspond to the original 9288S boolean API.
                for argument in ((1, 0, 1, 0) if donor else (1, 0, 255, 0)):
                    before = {a: remote.read(a)[0] for a in REGS}
                    remote.invoke(setter, argument)
                    expected = before[REGS[0]] & ~0x10 if argument else before[REGS[0]] | 0x10
                    assert remote.read(REGS[0])[0] == expected
                    for address in REGS[1:]:
                        assert remote.read(address)[0] == before[address]
                    if not donor:
                        returned = remote.invoke(GET)[4]
                        assert returned == int(bool(argument)), returned
                    checks.append({'seed': seed, 'set': argument, 'control': expected})
            if not donor:
                for call_start in CALLS:
                    # Run each actual redirected call and stop immediately
                    # after it returns, before unrelated caller instructions.
                    remote.invoke(call_start, 1, call_start + 6)
                    assert not (remote.read(REGS[0])[0] & 0x10)
                    checks.append({'direct_call': hex(call_start), 'result': 'returned; light on'})
            return checks
        finally:
            if remote:
                remote.sock.close()
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qemu', required=True, type=Path)
    parser.add_argument('--kernel', required=True, type=Path)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--machine', default='bbk9288s')
    args = parser.parse_args()
    validate_knl(args.kernel.read_bytes())
    report = {'scope': 'native instructions + MMIO; no physical 600 validation',
              'qemu': str(args.qemu.resolve()), 'machine': args.machine,
              'qemu_sha256': hashlib.sha256(args.qemu.read_bytes()).hexdigest(),
              'kernel_sha256': hashlib.sha256(args.kernel.read_bytes()).hexdigest(),
              'patched': run(args.qemu.resolve(), args.kernel.resolve(), machine=args.machine)}
    if args.reference:
        # Keep diagnostic logs out of the original firmware directory.
        copy = args.kernel.parent / 'reference-600-for-test.bin'
        if copy.exists():
            raise ValueError(f'reference test copy already exists: {copy}')
        copy.write_bytes(args.reference.read_bytes())
        report['reference'] = run(args.qemu.resolve(), copy.resolve(), donor=True, machine=args.machine)
        copy.unlink()
    output = args.kernel.with_suffix('.qemu-validation.json')
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {len(report["patched"])} patched cases; ' +
          f'{len(report.get("reference", []))} original 600 cases. {output}')


if __name__ == '__main__':
    main()
