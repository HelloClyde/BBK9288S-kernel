"""Strict fixed C-data symbol ownership checks; no linker or guest execution.

This supplements the existing table initializer/10-cell/geometry byte gates.
Those gates must still run. A correct address and payload do not prove that
the ELF symbol remains the actual C OBJECT: a linker assignment can erase it.
Whole images require section-backed OBJECTs. C-probe deliberately imports the
same fixed addresses as ABS symbols and is checked by a separate contract.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import struct


class VerificationError(ValueError):
    """A concrete ELF or linker-layout ownership contract failed."""


@dataclass(frozen=True)
class FixedData:
    name: str
    address: int
    size: int
    section: str
    object_file: str


FIXED_DATA = (
    FixedData('native_dictionary_classify_methods', 0x22066D8, 40,
              '.cdata_dictionary_classify_methods', 'dictionary_classifier_table.o'),
    FixedData('native_dictionary_open_methods', 0x22066B0, 40,
              '.native_dictionary_open_methods', 'dictionary_method_table.o'),
    FixedData('native_dictionary_count_methods', 0x2206700, 40,
              '.native_dictionary_count_methods', 'dictionary_count_table.o'),
    FixedData('native_dictionary_configure_methods', 0x2206688, 40,
              '.native_dictionary_configure_methods', 'dictionary_configure_table.o'),
    FixedData('native_fs_nand_geometries', 0x22346BC, 216,
              '.native_fs_nand_geometry', 'fs_physical_geometry.o'),
)
BY_NAME = {row.name: row for row in FIXED_DATA}


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def selected(active_names=None):
    names = list(BY_NAME) if active_names is None else list(active_names)
    require(bool(names), 'empty active fixed-data selection')
    require(len(names) == len(set(names)), 'duplicate active fixed-data selection')
    require(all(name in BY_NAME for name in names), 'unknown active fixed-data name')
    return tuple(BY_NAME[name] for name in names)


class ELF32:
    """Bounded ELF32 little-endian reader; retains every named symbol row."""

    def __init__(self, data):
        self.data = bytes(data)
        require(len(self.data) >= 52, 'truncated ELF header')
        require(self.data[:7] == b'\x7fELF\x01\x01\x01', 'expected ELF32 LE v1')
        h = struct.unpack_from('<HHIIIIIHHHHHH', self.data, 16)
        (self.etype, self.machine, version, self.entry, self.phoff, self.shoff,
         self.flags, ehsize, self.phentsize, self.phnum, shentsize, shnum,
         shstrndx) = h
        require(self.machine == 107 and version == 1, 'expected S1C33 ELF v1')
        require(ehsize == 52 and shentsize == 40, 'unexpected ELF header sizes')
        require(0 < shnum < 0xFF00 and shstrndx < shnum,
                'unsupported/invalid extended section numbering')
        self._bounds(self.shoff, 40 * shnum, 'section headers')
        self.sections = []
        for index in range(shnum):
            v = struct.unpack_from('<IIIIIIIIII', self.data, self.shoff + index * 40)
            s = dict(zip(('name_offset', 'type', 'flags', 'address', 'offset',
                          'size', 'link', 'info', 'align', 'entsize'), v))
            s['index'] = index
            if s['type'] != 8:
                self._bounds(s['offset'], s['size'], 'section payload')
            self.sections.append(s)
        strings = self.sections[shstrndx]
        require(strings['type'] == 3, 'section-name table is not STRTAB')
        for s in self.sections:
            s['name'] = self._string(strings, s['name_offset'])
        self.symbols = []
        for table in self.sections:
            if table['type'] not in (2, 11):
                continue
            require(table['entsize'] == 16 and table['size'] % 16 == 0,
                    'malformed ELF symbol table')
            require(table['link'] < shnum, 'bad symbol string-table index')
            strings = self.sections[table['link']]
            require(strings['type'] == 3, 'symbol names are not STRTAB')
            for i in range(table['size'] // 16):
                off = table['offset'] + i * 16
                name, value, size, info, other, shndx = struct.unpack_from(
                    '<IIIBBH', self.data, off)
                self.symbols.append(dict(name=self._string(strings, name),
                    value=value, size=size, type=info & 15, bind=info >> 4,
                    other=other, shndx=shndx, table=table['index'], index=i,
                    file_offset=off))

    def _bounds(self, offset, size, label):
        require(0 <= offset <= len(self.data) and
                0 <= size <= len(self.data) - offset, 'out of file: ' + label)

    def _string(self, section, offset):
        require(offset < section['size'], 'string offset outside STRTAB')
        start = section['offset'] + offset
        end = self.data.find(b'\0', start, section['offset'] + section['size'])
        require(end >= 0, 'unterminated ELF string')
        try:
            return self.data[start:end].decode('ascii')
        except UnicodeDecodeError as error:
            raise VerificationError('non-ASCII ELF name') from error

    def payload(self, section):
        require(section['type'] != 8, 'NOBITS has no file payload')
        return self.data[section['offset']:section['offset'] + section['size']]


def _one_symbol(elf, row):
    matches = [s for s in elf.symbols if s['name'] == row.name]
    require(len(matches) == 1,
            f'{row.name}: expected exactly one symbol row, got {len(matches)}')
    s = matches[0]
    require(s['bind'] == 1 and s['other'] == 0,
            row.name + ': expected GLOBAL DEFAULT (not weak/hidden)')
    return s


def verify_elf_bytes(data, *, mode='whole', active_names=None,
                     expected_payloads=None):
    """Verify whole/ET_REL ownership or deliberately external probe bindings.

    Optional expected_payloads maps selected names to exact final bytes. It
    never replaces the original relocation/provider/10-cell checks.
    """
    rows = selected(active_names)
    require(mode in ('whole', 'probe', 'object'), 'unknown ELF verification mode')
    elf = ELF32(data)
    require(elf.etype == (1 if mode == 'object' else 2), 'wrong ELF type for mode')
    if expected_payloads is not None:
        require(set(expected_payloads) == {r.name for r in rows},
                'exact payload contract must cover precisely the active names')
        require(mode != 'probe', 'probe has external bindings, no owned payload')
    checked = []
    for row in rows:
        s = _one_symbol(elf, row)
        if mode == 'probe':
            require(s['shndx'] == 0xFFF1 and s['type'] == 0 and s['size'] == 0,
                    row.name + ': probe requires ABS NOTYPE0 external binding')
            require(s['value'] == row.address, row.name + ': wrong probe address')
            require(not any(q['name'] == row.section for q in elf.sections),
                    row.name + ': probe must not also own a fixed-data section')
            checked.append(dict(name=row.name, address=hex(s['value']),
                                kind='ABS_NOTYPE_EXTERNAL_BINDING', size=0))
            continue
        require(s['type'] == 1, row.name + ': expected actual STT_OBJECT')
        require(s['size'] == row.size, row.name + ': wrong OBJECT size')
        expected_address = 0 if mode == 'object' else row.address
        require(s['value'] == expected_address, row.name + ': wrong OBJECT address')
        require(0 < s['shndx'] < len(elf.sections),
                row.name + ': OBJECT must be section-defined, never ABS/UND')
        section = elf.sections[s['shndx']]
        same = [q for q in elf.sections if q['name'] == row.section]
        require(len(same) == 1 and same[0]['index'] == s['shndx'],
                row.name + ': wrong or duplicate owning section')
        require(section['type'] == 1 and section['flags'] == 2,
                row.name + ': expected read-only ALLOC PROGBITS, not W/X/NOBITS')
        require(section['align'] == 4 and section['size'] == row.size,
                row.name + ': wrong dedicated section extent/alignment')
        require(section['address'] == expected_address,
                row.name + ': symbol/section fixed addresses disagree')
        payload = elf.payload(section)
        if expected_payloads is not None:
            require(payload == expected_payloads[row.name],
                    row.name + ': final exact payload bytes differ')
        checked.append(dict(name=row.name, address=hex(s['value']), size=s['size'],
            kind='SECTION_BACKED_GLOBAL_OBJECT', section=section['name'],
            section_index=section['index'], payload_sha256=hashlib.sha256(payload).hexdigest()))
    return dict(result='PASS_FIXED_C_DATA_SYMBOL_OWNERSHIP', mode=mode,
                ELF_sha256=hashlib.sha256(data).hexdigest(), symbols=checked,
                additional_existing_table_and_geometry_gates_required=True)


def verify_elf(path, **options):
    result = verify_elf_bytes(Path(path).read_bytes(), **options)
    return dict(result, ELF=str(Path(path).resolve()))


def verify_layout(text, *, mode='whole', active_names=None):
    """Reject whole linker reassignment; require exact probe numeric imports.

    A whole fixed C-data name must not occur on any assignment LHS, including
    PROVIDE/HIDDEN or compound assignments. Section placements remain allowed.
    """
    rows = selected(active_names)
    require(mode in ('whole', 'probe'), 'unknown layout verification mode')
    clean = re.sub(r'/\*.*?\*/|//[^\n]*', ' ', text, flags=re.S)
    checked = []
    for row in rows:
        lhs = list(re.finditer(r'\b' + re.escape(row.name) +
                   r'\s*(?:<<|>>|[+\-*/%&|^])?=(?!=)', clean))
        if mode == 'whole':
            require(not lhs, row.name + ': whole layout redeclares actual C data')
        else:
            pattern = r'(?m)^\s*' + re.escape(row.name) + r'\s*=\s*([^;]+);'
            exact = list(re.finditer(pattern, clean))
            require(len(lhs) == 1 and len(exact) == 1,
                    row.name + ': probe needs one plain external assignment')
            literal = exact[0].group(1).strip()
            require(bool(re.fullmatch(r'0[xX][0-9a-fA-F]+|[0-9]+', literal)),
                    row.name + ': probe binding must be a numeric address')
            value = int(literal, 16 if literal.lower().startswith('0x') else 10)
            require(value == row.address, row.name + ': wrong probe layout address')
        checked.append(row.name)
    return dict(result='PASS_FIXED_C_DATA_LINKER_ASSIGNMENT_POLICY', mode=mode,
                active_names=checked)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--elf', type=Path, required=True)
    parser.add_argument('--mode', choices=('whole', 'probe', 'object'), default='whole')
    parser.add_argument('--layout', type=Path)
    parser.add_argument('--active', action='append', choices=tuple(BY_NAME))
    args = parser.parse_args(argv)
    report = dict(status='FAIL', ELF=str(args.elf), mode=args.mode)
    try:
        if args.layout:
            report['layout'] = verify_layout(args.layout.read_text(encoding='utf-8'),
                                            mode=args.mode, active_names=args.active)
        report['ELF'] = verify_elf(args.elf, mode=args.mode, active_names=args.active)
    except (VerificationError, OSError) as error:
        report['error'] = str(error)
        print(json.dumps(report, indent=2))
        return 1
    report['status'] = 'PASS_STATIC_SYMBOL_OWNERSHIP_ONLY_NOT_RUNTIME'
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
