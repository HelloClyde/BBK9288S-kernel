# SPDX-License-Identifier: Apache-2.0
"""Validate the linked callers of the two opaque provider functions.

Only inspect C-origin instructions at declared call sites. This proves the
interface and the link, not the semantics or stack use of the external code.
"""
import struct
from native_flow import displacement

EXTERNAL = '.recovered_0346'
PROVIDERS = {
    'native_user_RecoveryProvider': ('recovery_refresh', '.c_support', 0x2065AEA),
    'native_user_ApplyRecovery': ('native_user_RecoveryProc', '.c_native_user_RecoveryProc', 0x2066468),
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def inspect(elf, image, *, section_defined=None):
    # Historical references bind both names as ABS. An editable link must
    # use the actual provider object. Never accept a mixture of the two.
    owner = elf.get_section_index(EXTERNAL)
    mode = section_defined
    section = elf.get_section_by_name(EXTERNAL)
    require(section is not None and section['sh_addr'] == 0x2065AD6
            and section['sh_size'] == 3186 and section['sh_flags'] == 6
            and section['sh_type'] == 'SHT_PROGBITS', 'external provider extent')
    table = elf.get_section_by_name('.symtab')
    require(table is not None and elf.elfclass == 32 and elf.little_endian
            and elf['e_machine'] == 'EM_SE_C33' and elf['e_type'] == 'ET_EXEC',
            'expected linked C33 kernel')
    names = set(PROVIDERS) | {x[0] for x in PROVIDERS.values()}
    indexes = {}
    found = {}
    symbols = table.data()
    strings = elf.get_section(table['sh_link']).data()
    for j, (off, value, size, flags, _, ix) in enumerate(struct.iter_unpack('<IIIBBH', symbols)):
        if not off:
            continue
        name = strings[off:strings.index(b'\0', off)].decode()
        if name not in names:
            continue
        require(name not in found, 'ambiguous provider symbol')
        found[name] = value, size, flags, ix
        if name in PROVIDERS:
            indexes[j] = name
            if mode is None:
                mode = ix != 0xFFF1
            expected = (18, owner) if mode else (16, 0xFFF1)
            require((value, size, flags, ix) == (PROVIDERS[name][2], 0, *expected),
                    'provider export address, binding or section')
            if mode:
                require(section['sh_addr'] <= value < section['sh_addr'] + section['sh_size'],
                        'provider entry outside section')
    require(found.keys() == names, 'missing provider or caller')
    triples = {n: [] for n in PROVIDERS}
    for rel in elf.iter_sections():
        if rel['sh_type'] != 'SHT_RELA':
            require(rel['sh_type'] != 'SHT_REL', 'unexpected implicit relocation')
            continue
        require(elf.get_section(rel['sh_link'])['sh_offset'] == table['sh_offset']
                and rel['sh_entsize'] == 12, 'unexpected relocation format')
        for at, info, add in struct.iter_unpack('<IIi', rel.data()):
            name = indexes.get(info >> 8)
            if name:
                triples[name].append((at, info & 255, add, rel['sh_info']))
    result = {}
    for name, (caller, expected, target) in PROVIDERS.items():
        first, size, flags, ix = found[caller]
        code = elf.get_section(ix)
        require(flags & 15 == 2 and size and code.name == expected and code['sh_flags'] & 6 == 6,
                'provider caller not in a C function')
        refs = triples[name]
        require(len(refs) == 3, 'unexpected provider references')
        at = refs[0][0]
        require(refs == [(at + i*2, 7 + i, 0, ix) for i in range(3)] and not at & 1
                and first <= at and at + 6 <= first + size, 'bad provider relocation')
        pos = at - code['sh_addr']
        data = code.data()[pos:pos+6]
        require(data == image[at-0x2000000:at-0x2000000+6], 'caller does not match image')
        high, mid, low = struct.unpack('<3H', data)
        require(high & 0xe000 == mid & 0xe000 == 0xc000 and low & 0xfe00 == 0x1c00,
                'provider reference must be a direct C33 call')
        require(at + 4 + displacement(low, (high & 8191, mid & 8191)) == target,
                'incorrect linked call destination')
        result[name] = dict(caller=caller, site=hex(at), target=hex(target), section=expected)
    return result
