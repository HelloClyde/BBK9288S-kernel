# SPDX-License-Identifier: Apache-2.0
"""USB task synchronous stack with installed NAND operations and valid CBI state.

The physical callbacks must belong to the chosen installed family, including
copy-back when invoked. The CBI byte used for the final table lookup must be
0 or 1, also after HALT returns. No bound applies to an invalid continuation,
corrupt RAM, nested IRQs, an overlay replacement or arbitrary SDK callbacks.
"""
import argparse
import gzip
import json
from collections import Counter
from pathlib import Path
import struct

from elftools.elf.elffile import ELFFile
import fs_stack as fs
from fs_stack import require, stack, Image

STEP = 'native_usb_cbi_step'
HANDLERS = ('native_usb_cbi_status_start', 'native_usb_cbi_status_wait')
TASK = 'native_usb_task'


def cbi(elf, body, ops, spec, functions):
    """Match the two control-flow paths and the relocated read-only table."""
    def location(name):
        matches = [int(a, 16) for a, row in functions.items() if row['name'] == name]
        require(len(matches) == 1, 'missing or ambiguous CBI entry')
        return matches[0]

    start = location(STEP)
    halt = location('native_usb_halt3')
    dest = list(map(location, HANDLERS))
    row = functions[hex(start)]
    require(row['bytes'] == 46 and row['own_or_ros'] == 8, 'CBI frame')
    require(row['blockers'] == [dict(at=hex(start+40), live=12, reason='indirect call')],
            'CBI callback frame')
    require(row['calls'] == [dict(at=hex(start+16), target=hex(halt), live=12, kind='call')],
            'CBI HALT route')
    state = int(spec['fixed_RAM_objects']['native_usb_device_ram']['address'], 16)+0x34
    memory = Image(body, stack.BASE, start, start+46, ops)
    def op(offset):
        return memory.decode(start+offset)
    # The split immediates can move. Bind the surrounding instructions,
    # including the byte reload after HALT and index multiplication by four.
    raw = body[start-stack.BASE:start-stack.BASE+46]
    require(raw[:2].hex() == '0102' and raw[8:16].hex() == '012421680614366c'
            and raw[22:28].hex() == '0124ffc01a32'
            and raw[34:].hex() == '2a8cba22a030000641024006', 'CBI guard or lookup')
    require(op(12).target == start+24 and op(16).end == start+22 and op(16).target == halt,
            'CBI reload path')
    def literal(offset, reg):
        ins = op(offset)
        require(ins.end == start+offset+6 and ins.word & 0xfc0f == 0x6c00+reg, 'CBI immediate')
        return fs.immediate(ins)
    require(literal(2, 0) == state, 'CBI status address')
    table = literal(28, 11)
    with elf.open('rb') as handle:
        image = ELFFile(handle)
        syms = image.get_section_by_name('.symtab')
        symbols = syms.get_symbol_by_name(STEP+'.callbacks')
        require(symbols and len(symbols) == 1 and symbols[0]['st_size'] == 8
                and symbols[0]['st_value'] == table, 'CBI table symbol')
        sec = image.get_section(symbols[0]['st_shndx'])
        offset = table-sec['sh_addr']
        require(sec['sh_flags'] & 3 == 2 and 0 <= offset <= sec.data_size-8, 'CBI table section')
        data = struct.pack('<II', *dest)
        require(data == sec.data()[offset:offset+8]
                == body[table-stack.BASE:table-stack.BASE+8], 'CBI table words')
        def relocations(name, base, size):
            section = image.get_section_by_name('.rela'+name)
            require(section and image.get_section(section['sh_info']).name == name, 'CBI relocation section')
            result = []
            for rel in section.iter_relocations():
                pos = rel['r_offset']-base
                if 0 <= pos < size:
                    sym = syms.get_symbol(rel['r_info_sym'])
                    result.append((pos, rel['r_info_type'], sym['st_value']+rel['r_addend']))
            return sorted(result)
        require(relocations(sec.name, table, 8) == [(0, 2, dest[0]), (4, 2, dest[1])],
                'CBI handler relocations')
        expected = [(off+2*i, kind+i, value) for off, kind, value in
                    [(2, 3, state), (16, 7, halt), (28, 3, table)] for i in range(3)]
        require(relocations('.c_'+STEP, start, 46) == expected, 'CBI split relocations')
    return start+40, table, dest


def analyze(elf, kernel, profile, opcodes):
    base = stack.analyze(elf, kernel, profile, opcodes)
    rows = base['functions']
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    spec = json.loads(profile.read_bytes())
    pc, table, dest = cbi(elf, body, ops, spec, rows)
    _, slots = fs.table(elf, body, spec, rows)
    tasks = [a for a, row in rows.items() if row['name'] == TASK]
    require(len(tasks) == 1 and rows[tasks[0]]['peak'] is None, 'USB task entry')
    pending = tasks[:]
    seen, sites, counts = set(), {}, Counter()
    while pending:
        a = pending.pop()
        if a in seen:
            continue
        seen.add(a)
        require(a in rows, 'unknown USB callee')
        row = rows[a]
        pending.extend(row['blocked_by'])
        if not row['blockers'] or row['name'] == STEP:
            continue
        require(row['name'] in fs.PROCEDURES and all(b['reason']=='indirect call'
                for b in row['blockers']), 'extra USB dependency')
        calls = {int(b['at'], 16) for b in row['blockers']}
        start = int(a, 16)
        end = start+row['bytes']
        found = fs.recover(Image(body, stack.BASE, start, end, ops), start, end, slots, calls)
        require(calls == set(found) and None not in found.values() and not sites.keys() & calls,
                'unresolved physical operations')
        sites.update(found)
        counts[row['name']] += len(found)
    require(counts == {'native_fs_ReadPhysicalSector':2, 'native_fs_WritePhysicalRange':47,
                       'native_fs_FindFreePhysicalBlock':2, 'native_fs_MarkRejectedPhysicalBlock':1}
            and pc not in sites, 'USB operation counts')
    plans = {}
    for mode, choice in [('family0', [0]), ('family1', [1]), ('either', [0,1])]:
        graph = {}
        for a, row in rows.items():
            calls = [(int(c['at'],16), int(c['target'],16), c['live'], c['kind']) for c in row['calls']]
            stops = []
            for issue in row['blockers']:
                site = int(issue['at'], 16)
                if site == pc:
                    targets = dest
                elif site in sites:
                    targets = [slots[sites[site]]['providers'][k] for k in choice]
                else:
                    stops.append(issue)
                    continue
                calls.extend((site, addr, issue['live'], 'conditional') for addr in targets)
            graph[int(a, 16)] = dict(local=row['own_or_ros'], calls=calls, stops=stops)
        bounds = stack.solve(graph)
        root = int(tasks[0], 16)
        require(root in bounds and bounds[pc-40][0] == 16, 'USB dispatch bound')
        chain = []
        point = root
        while True:
            peak, via = bounds[point]
            chain.append(dict(name=rows[hex(point)]['name'], at=hex(point), peak=peak,
                              site=hex(via[0]) if via else None))
            if not via:
                break
            point = via[1]
        plans[mode] = dict(peak=bounds[root][0], deepest=chain)
    return dict(result='SCOPED_USB_STACK', kernel=base['kernel'], ELF=base['ELF'],
                source_profile=base['source_profile'], instructions=base['instructions'],
                tools={**base['tools'], **{p.name: stack.ros.digest(p) for p in
                       (Path(__file__), Path(fs.__file__), Path(fs.typed_fs_physical.__file__))}},
                cbi=dict(site=hex(pc), table=hex(table), targets=list(map(hex, dest)), peak=16),
                physical={hex(a):slots[value]['field'] for a,value in sorted(sites.items())},
                plans=plans, scope=__doc__, hardware=False, whole_system_stack_bound_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('elf', 'kernel', 'opcodes', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    profile = Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    report = analyze(args.elf, args.kernel, profile, args.opcodes)
    with args.out.open('x', encoding='utf8') as out:
        json.dump(report, out, indent=2, sort_keys=True)
    print({k:v['peak'] for k,v in report['plans'].items()})
