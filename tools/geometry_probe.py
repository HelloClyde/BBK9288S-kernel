# SPDX-License-Identifier: Apache-2.0
"""Fixed 9 x 24 byte NAND geometry in the C probe and full image.

The probe compiles exactly the full build's C initializer, outside C/*.o.
Load C-geometries.bin at its declared address in isolated media tests.
There is no dependency on the factory image for this table.
"""
import hashlib
from pathlib import Path
import subprocess

import fixed_c_data_symbols as owners
from fixed_c_data_symbols import require
import typed_fs_physical as physical

NAME = 'native_fs_nand_geometries'
ROW = owners.BY_NAME[NAME]
FILENAME = 'C-geometries.bin'
REMOVE = '--remove-section=' + ROW.section


def enabled(spec):
    if not physical.physical_profile(spec):
        return False
    require((ROW.address, ROW.address + ROW.size, ROW.size) ==
            (physical.GEOMETRY, physical.GEOMETRY_END, 9*24), 'NAND catalog mismatch')
    return True


def layout():
    return (f' {ROW.section} {ROW.address:#x} : {{ KEEP(*({ROW.section})) }}\n'
            f' ASSERT(SIZEOF({ROW.section}) == {ROW.size} && {NAME} == {ROW.address:#x}, '
            '"invalid fixed NAND geometry")\n')


def object_path(out):
    return out/'geometry'/ROW.object_file


def compile_object(src, out, clang):
    obj = object_path(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang, '--target=s1c33-none-elf', '-O0', '-ffreestanding',
                    '-fno-builtin', '-Werror', '-I', src, '-c',
                    src/'fs_physical_geometry.c', '-o', obj], check=True)
    extract(obj, 'object')
    return obj


def extract(elf, mode):
    data = elf.read_bytes()
    owners.verify_elf_bytes(data, mode=mode, active_names=[NAME])
    image = owners.ELF32(data)
    section, = [s for s in image.sections if s['name'] == ROW.section]
    require(not any(s['type'] in (4, 9) and s['info'] == section['index']
                    for s in image.sections), 'unexpected NAND table relocation')
    payload = image.payload(section)
    require(hashlib.sha256(payload).hexdigest() == physical.EXPECT_GEOMETRY_SHA,
            'NAND geometry payload changed')
    return payload


def contract():
    return dict(file=FILENAME, address=hex(ROW.address), bytes=ROW.size,
                rows=9, stride=24, sha256=physical.EXPECT_GEOMETRY_SHA)


def split(elf):
    payload = extract(elf, 'probe')
    elf.with_name(FILENAME).write_bytes(payload)
    return contract()


def compare(out, body, base, fragment):
    folder = out/'C'
    payload = extract(folder/'C-probe.elf', 'probe')
    start = ROW.address-base
    require(start >= 0 and fragment == contract() and
            payload == (folder/FILENAME).read_bytes() ==
            extract(out/'system-C.elf', 'whole') == body[start:start+ROW.size],
            'NAND geometry ELF, fragment or kernel mismatch')
    require(object_path(folder).read_bytes() == (out/ROW.object_file).read_bytes(),
            'NAND geometry input objects differ')
    return fragment


def retired(old, new):
    """A portable package may still have the historical, exact probe binding."""
    require(enabled(new), 'missing physical profile')
    require(NAME not in old.get('imports', {}), 'old NAND import')
    prior = old['bindings']
    if NAME not in prior:
        return {}
    require(prior[NAME] == hex(ROW.address), 'redirected legacy NAND binding')
    return {NAME: prior[NAME]}

