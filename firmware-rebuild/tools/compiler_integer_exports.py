# SPDX-License-Identifier: Apache-2.0
"""Check that compiler division and remainder calls use the C33 runtime's own entries."""
import re
import struct
from elftools.elf.elffile import ELFFile

# The two quotient providers have historical names. Keep the operation signedness
# of the actual C bodies, including the unsigned division named signed_divide.
EXPORTS = {
    '__divsi3': 'native_runtime_map_divide',
    '__udivsi3': 'native_runtime_signed_divide',
    '__modsi3': 'native_runtime_signed_remainder',
    '__umodsi3': 'native_runtime_unsigned_remainder',
}


def require(ok, message):
    if not ok:
        raise ValueError('integer exports: ' + message)


def owned(spec):
    providers = {row['name'] for row in spec['functions']}
    present = providers.intersection(EXPORTS.values())
    if not present:
        return False
    require(present == set(EXPORTS.values()), 'incomplete integer implementation')
    for name in ('imports', 'bindings'):
        require(EXPORTS.keys().isdisjoint(spec.get(name, {})), 'conflicting ' + name)
    require(EXPORTS.keys().isdisjoint(providers), 'duplicate function declaration')
    return True


def verify(elf, spec, script=None):
    """Return only names proven interchangeable for same-address ELF accounting."""
    if not owned(spec):
        return {}
    if script is not None:
        text = script.read_text(encoding='utf8')
        for alias in EXPORTS:
            require(not re.search(r'\b' + alias + r'\s*=', text), 'linker assignment ' + alias)
    wanted = set(EXPORTS) | set(EXPORTS.values())
    with elf.open('rb') as stream:
        obj = ELFFile(stream)
        require(obj.elfclass == 32 and obj.little_endian and obj['e_machine'] == 'EM_SE_C33'
                and obj['e_type'] in ('ET_REL', 'ET_EXEC'), 'C33 input')
        syms = obj.get_section_by_name('.symtab')
        require(syms is not None and syms['sh_entsize'] == 16, 'symbol table')
        raw = obj.get_section(syms['sh_link']).data()
        found = {}
        for start, addr, size, info, other, index in struct.iter_unpack('<IIIBBH', syms.data()):
            if not start:
                continue
            name = raw[start:raw.index(b'\0', start)].decode('ascii')
            if name not in wanted:
                continue
            require(name not in found, 'multiple definitions ' + name)
            require(info == 0x12 and not other and 0 < index < obj.num_sections(),
                    'global function required for ' + name)
            found[name] = (addr, size, index)
        require(found.keys() == wanted, 'missing compiler or runtime symbol')
        for alias, provider in EXPORTS.items():
            require(found[alias] == found[provider], 'different implementation for ' + alias)
            addr, size, index = found[provider]
            section = obj.get_section(index)
            # The four-byte CPU prefix falls through to a compiler-generated
            # continuation. Only the prefix belongs to the public entry symbol.
            require(section.name == '.c_' + provider and section['sh_type'] == 'SHT_PROGBITS'
                    and section['sh_flags'] == 6 and addr == section['sh_addr']
                    and size == 4 and section.data_size > size, 'runtime section ' + provider)
        require(len({found[x] for x in EXPORTS}) == len(EXPORTS), 'merged operations')
    return dict(EXPORTS)
