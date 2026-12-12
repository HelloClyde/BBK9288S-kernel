"""Generic KNL validation and C33 encoding, no firmware modifications.

Shared primitives extracted from the existing build tools. This module has no
backlight/SD/model/desktop implementation, private payload or publishing action.
"""
from __future__ import annotations
import struct
HEADER=64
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

def validate_knl(data: bytes) -> None:
    if len(data) < HEADER or data[:4] != b'KNL ':
        raise ValueError('not a KNL firmware')
    if struct.unpack_from('<I', data, 20)[0] != len(data) - HEADER:
        raise ValueError('KNL body size mismatch')
    if struct.unpack_from('<Q', data, 24)[0] != checksum(data[HEADER:]):
        raise ValueError('KNL checksum mismatch')
