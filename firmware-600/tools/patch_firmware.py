"""Build the TSW600 backlight adaptation of the 2006-08-02 9288S KNL.

This stage does not enable drive B. No input firmware or NAND is overwritten.
Only Python's standard library is needed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct

SOURCE_SHA256 = '767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BASE = 0x02000000
HEADER = 64
INIT = 0x02008412
OLD_SET = 0x02008428
SET = 0x02008436
GET = 0x0200844A
END = 0x0200845A
CALLS = (0x02008840, 0x02008940, 0x0204381A)
TABLE_SLOT = 0x02000A50


def words(*values: int) -> bytes:
    return struct.pack('<' + 'H' * len(values), *values)


def load(reg: int, value: int) -> bytes:
    return words(0xC000 | (value >> 19),
                 0xC000 | ((value >> 6) & 0x1FFF),
                 0x6C00 | ((value & 63) << 4) | reg)


def call(start: int, target: int) -> bytes:
    displacement = (target - (start + 4)) & 0xFFFFFFFF
    if displacement & 1:
        raise ValueError('unaligned S1C33 call')
    return words(0xC000 | (((displacement >> 22) << 3) & 0x1FFF),
                 0xC000 | ((displacement >> 9) & 0x1FFF),
                 0x1C00 | ((displacement >> 1) & 255))


def checksum(body: bytes) -> int:
    """KNL stores the 64-bit sum of squared SIGNED little-endian halfwords.

    Confirmed against both stock kernels, and the native loader's MAC
    instruction at 0x026070d4 (B260), returning ALR/AHR.
    """
    if len(body) & 1:
        raise ValueError('odd KNL body length')
    return sum(value * value for (value,) in struct.iter_unpack('<h', body))


def backlight_code() -> bytes:
    # INIT: configure the additional 600 output and board mux. Keep P2.3
    # high; normal on/off is F46.4 active low on this model.
    init = (load(5, 0x00300F47)
            + words(0xB054)             # bset [r5], 4
            + words(0xC03C, 0x6665)     # sub r5, 0xf26 -> 0x300021
            + words(0xB055)             # bset [r5], 5
            + words(0xC000, 0x6285)     # add r5, 0x28 -> 0x300049
            + words(0xAC53, 0xB052)     # clear bit 3, set bit 2
            + load(5, 0x000402DA)
            + words(0xB053, 0x6415, 0xB053)  # IOC2.3=1; P2D.3=1
            + words(0x6C06))            # r6=0; fall through to SET
    assert len(init) == SET - INIT
    # Preserve the 9288S API's boolean argument: 0 off, nonzero on.
    setter = (load(5, 0x00300F46)
              + words(0x6806, 0x1803,   # cmp r6,0; jreq +6
                      0xAC54, 0x0640,   # bclr [r5],4; ret (on)
                      0xB054, 0x0640))  # bset [r5],4; ret (off)
    assert len(setter) == 18
    getter = (load(4, 0x00300F46)
              + words(0x2444, 0x8844, 0x7814, 0x7014, 0x0640))
    code = init + setter + words(0) + getter
    assert INIT + len(code) == END
    return code


def validate_knl(data: bytes) -> None:
    if len(data) < HEADER or data[:4] != b'KNL ':
        raise ValueError('not a KNL firmware')
    if struct.unpack_from('<I', data, 20)[0] != len(data) - HEADER:
        raise ValueError('KNL body size mismatch')
    if struct.unpack_from('<Q', data, 24)[0] != checksum(data[HEADER:]):
        raise ValueError('KNL checksum mismatch')


def patch(data: bytes) -> tuple[bytes, dict]:
    validate_knl(data)
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError('unsupported source: expected the stock 200608021118 9288S kernel')
    result = bytearray(data)
    changes = []

    def replace(va: int, old: bytes, new: bytes, reason: str) -> None:
        off = va - BASE + HEADER
        if len(old) != len(new) or result[off:off+len(old)] != old:
            raise ValueError(f'original instruction mismatch at {va:#x}')
        result[off:off+len(new)] = new
        changes.append({'address': f'0x{va:08x}', 'file_offset': off,
                        'before': old.hex(), 'after': new.hex(), 'reason': reason})

    original = bytes.fromhex(
        '06c001c0956c53ac00c00bd0a56d53b0156453b04006'
        '66a50668071a00c00bd0956d5424081f847400c00bd0956d542403c0747354344006'
        '00c00bd0946d44243488147814704006')
    replace(INIT, original, backlight_code(), '600 backlight init/set/get in original 72 bytes')
    for address in CALLS:
        replace(address, call(address, OLD_SET), call(address, SET), 'relocate direct backlight call')
    replace(TABLE_SLOT, struct.pack('<I', OLD_SET), struct.pack('<I', SET), 'GUI API backlight table')
    value = checksum(result[HEADER:])
    struct.pack_into('<Q', result, 24, value)
    validate_knl(result)
    manifest = {
        'stage': 'backlight-only', 'target': 'TSW600',
        'source_sha256': SOURCE_SHA256,
        'output_sha256': hashlib.sha256(result).hexdigest(),
        'bytes': len(result), 'knl_checksum': f'0x{value:016x}',
        'backlight': {'init': hex(INIT), 'set': hex(SET), 'get': hex(GET),
                      'control': '0x00300f46 bit 4, active low'},
        'sd_drive_b': 'not implemented',
        'hardware_validation': 'pending',
        'changes': changes,
    }
    return bytes(result), manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error('source and output must be different')
    if args.output.exists() or args.output.with_suffix('.json').exists():
        parser.error('output already exists; use a new output name')
    data, manifest = patch(args.source.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    args.output.with_suffix('.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'Built {args.output} (backlight only; B drive pending)')
    print(f'SHA256 {manifest["output_sha256"]}')


if __name__ == '__main__':
    main()
