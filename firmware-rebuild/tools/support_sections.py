# SPDX-License-Identifier: Apache-2.0
"""Separate the C33 helper text from constants in the development link.

Retain the load order and S1C33 linker fill. The leading ADP file mode
has alignment 4. The remaining pool contains double-aligned inputs, so
combining the two read-only outputs would move the first literal when
the end of the text is 4 mod 8. If it is 0 mod 8, a separate prefix
would insert a spurious four-byte gap, so keep the mode in the pool.
Choose using actual linked addresses. Do not lower any input alignment.
"""
from collections import Counter
from pathlib import Path
import re
from elftools.elf.elffile import ELFFile

OLD = ' .c_support : { *(.text*) *(.rodata*) . = ALIGN(4); }'
SPLIT = """ .c_support : ALIGN(8) { *(.text*) . = ALIGN(4); }
 .ro_adp_mode : { *audio_adp_open.o(.rodata) . = ALIGN(4); } =0x60006000
 .ro_support : { *(.rodata*) . = ALIGN(4); } =0x60006000"""
TEXT, MODE, DATA = '.c_support', '.ro_adp_mode', '.ro_support'
LINE = re.compile(r'\s*([a-f0-9]+)\s+([a-f0-9]+)\s+([a-f0-9]+)\s+(\d+)\s+(.+?\.o|<internal>):\(([^)]+)\)')


def require(ok, why):
    if not ok:
        raise ValueError('support sections: ' + why)


def separate(script):
    require(script.splitlines().count(OLD) == 1 and script.count(OLD) == 1 and
            MODE not in script and DATA not in script, 'unknown layout')
    return script.replace(OLD, SPLIT)


def aligned_layout(elf, script):
    """Use one R section only for an already double-aligned constant pool."""
    with elf.open('rb') as stream:
        linked = ELFFile(stream)
        text, mode, data = (linked.get_section_by_name(n) for n in (TEXT, MODE, DATA))
        require(text and mode and data, 'missing provisional section')
        stop = text['sh_addr'] + text['sh_size']
        require(stop % 4 == 0 and mode['sh_addr'] == stop and mode['sh_size'] == 4 and
                data['sh_addr'] == ((stop + 4 + 7) & ~7), 'provisional alignment')
    if stop % 8:
        return None
    prefix = SPLIT.splitlines(keepends=True)[1]
    require(script.count(SPLIT) == 1 and script.count(prefix) == 1, 'provisional script')
    return script.replace(prefix, '')


def audit(elf, report, objects):
    """Check output permissions, map ownership, constant alignment and padding."""
    bounds, raw = {}, {}
    totals = Counter()
    paths = {Path(obj) for obj in objects}
    with elf.open('rb') as stream:
        linked = ELFFile(stream)
        loads = [p for p in linked.iter_segments() if p['p_type'] == 'PT_LOAD']
        prefix = linked.get_section_by_name(MODE) is not None
        outputs = [(TEXT, 6, 5)] + ([(MODE, 2, 4)] if prefix else []) + [(DATA, 50, 4)]
        for name, flags, mode in outputs:
            sec = linked.get_section_by_name(name)
            require(sec and sec['sh_type'] == 'SHT_PROGBITS' and sec['sh_flags'] == flags,
                    'type or flags ' + name)
            start, size = sec['sh_addr'], sec['sh_size']
            require(start % sec['sh_addralign'] == 0 and size > 0, 'extent ' + name)
            hosts = [p for p in loads if p['p_vaddr'] < start + size and
                     start < p['p_vaddr'] + p['p_memsz']]
            require(len(hosts) == 1 and hosts[0]['p_flags'] == mode and
                    hosts[0].section_in_segment(sec), 'load permissions ' + name)
            bounds[name] = (start, start + size)
            raw[name] = sec.data()
        pool = bounds[TEXT][1]
        require(pool % 4 == 0 and prefix == (pool % 8 == 4), 'pool choice')
        if prefix:
            require(bounds[MODE] == (pool, pool + 4), 'mode placement')
        require(bounds[DATA][0] == pool + (4 if prefix else 0), 'layout order')
        for sym in linked.get_section_by_name('.symtab').iter_symbols():
            if sym['st_info']['type'] not in ('STT_FUNC', 'STT_OBJECT'):
                continue
            a = sym['st_value']
            if bounds[TEXT][0] <= a < bounds[DATA][1]:
                name = linked.get_section(sym['st_shndx']).name
                require(name in bounds and bounds[name][0] <= a and
                        a + sym['st_size'] <= bounds[name][1] and
                        (sym['st_info']['type'] == 'STT_FUNC') == (name == TEXT),
                        'symbol class ' + sym.name)
    spans = {k: [] for k in bounds}
    first_mode = []
    for line in report.read_text('utf-8').splitlines():
        m = LINE.fullmatch(line)
        if not m:
            continue
        vma, start, size = (int(m[i], 16) for i in (1, 2, 3))
        if not size or not bounds[TEXT][0] <= start < bounds[DATA][1]:
            continue
        align, owner, tag = int(m[4]), m[5], m[6]
        require(owner == '<internal>' or Path(owner) in paths, 'unexpected input ' + owner)
        require(start == vma and align and not align & (align-1) and start % align == 0,
                'input alignment ' + tag)
        if tag.startswith('.text'):
            require(owner != '<internal>', 'synthesized executable')
            name = TEXT
        else:
            require(tag.startswith('.rodata'), 'unexpected input section ' + tag)
            mode_input = Path(owner).name == 'audio_adp_open.o' and tag == '.rodata'
            if mode_input:
                first_mode.append((start, size, align))
            name = MODE if prefix and mode_input else DATA
        spans[name].append((start, start + size))
        totals['text_bytes' if name == TEXT else 'constant_bytes'] += size
    require(first_mode == [(pool, 3, 4)], 'first constant')
    for name, (base, end) in bounds.items():
        require(spans[name], 'no inputs ' + name)
        pos = base
        for start, stop in sorted(spans[name]) + [(end, end)]:
            require(pos <= start <= stop <= end, 'input order or section ' + name)
            padding = raw[name][pos-base:start-base]
            require(len(padding) < 8 and padding == (b'\x60\x00' * 4)[:len(padding)],
                    'padding ' + name)
            totals['padding_bytes'] += len(padding)
            pos = stop
    require(sum(totals.values()) == sum(map(len, raw.values())), 'accounting')
    return dict(totals, text_inputs=len(spans[TEXT]),
                constant_inputs=len(spans.get(MODE, ())) + len(spans[DATA]),
                text_start=hex(bounds[TEXT][0]), constants_start=hex(pool),
                constants_end=hex(bounds[DATA][1]))
