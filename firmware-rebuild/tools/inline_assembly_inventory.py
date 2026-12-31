# SPDX-License-Identifier: Apache-2.0
"""Measure inline C33 instructions including those in ordinary functions.

Use a finished firmware-rebuild tree. Only translation units that can see
inline assembly are listed again. Temporary labels around the assembler
regions are accepted only if all executable input sections and relocation
records remain identical to the corresponding production object.
"""
import source_tree
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import struct
import subprocess

from elftools.elf.elffile import ELFFile
import config
import cpu_inventory

LAYOUTS = ('system-linked', 'system-moved')
PROFILE = 'profiles/system-c-recovery-9288s.json'
# Raw retained containers and prefix/data assembler have separate audits.
# Do not count their code as inline C assembly.
CONTAINERS = set(('prefix prefix_tail data desktop ui_controls resource_manager '
                  'usb system_settings background_tasks shared unclassified').split())
NM = re.compile(r'\b(?:__asm__|__asm|asm)\b')
INCLUDE = re.compile(r'^\s*#\s*include\s+(.+)', re.M)
SPECIAL = {'<stddef.h>', '<stdarg.h>', '"Audio.h"'}
BASE = 0x02000000


def require(test, detail):
    if not test:
        raise ValueError(str(detail))


def sha(data):
    return sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def sections(raw):
    elf = ELFFile(io.BytesIO(raw))
    require(elf.elfclass == 32 and elf.little_endian, 'expected ELF32 LE')
    return {s.name: s.data() for s in elf.iter_sections()
            if s['sh_flags'] & 4 and s['sh_size']}


def rsp(path, layout):
    result = []
    for line in path.read_text(encoding='utf-8').splitlines():
        item = line.strip().strip('"').replace('\\', '/')
        if not item.endswith('.o'):
            continue
        # Recover names relative to the output directory if the archive moved.
        parts = item.split('/' + layout + '/')
        require(len(parts) == 2 and '..' not in parts[1].split('/'), line)
        result.append(parts[1])
    require(len(result) == len(set(result)) and result, 'duplicate or absent objects')
    return result


def inputs(out, audit):
    full = rsp(out / 'system-C-link.rsp', out.name)
    probe = rsp(out / 'C/C-probe-link.rsp', out.name)
    skip = {n + '.o' for n in CONTAINERS}
    require(skip <= set(full) and not skip.intersection(probe), 'legacy owners')
    code = {}
    data = {}
    for name in sorted(set(full).union(probe) - skip):
        raw = (out / name).read_bytes()
        if sections(raw):
            src = Path(name).stem + '.c'
            require(name == 'C/' + Path(src).stem + '.o' and name in full and
                    name in probe and src not in code, ('object scope', name))
            code[src] = sha(raw)
        else:
            data[name] = sha(raw)
    require(code == audit['object_sha256'], 'audited executable inputs changed')
    return dict(executable=code, data=data, excluded=sorted(skip),
                full_C=len(full) - len(skip), probe_C=len(probe),
                full_data=len(set(full).intersection(data)),
                probe_data=len(set(probe).intersection(data)),
                full_response=digest(out / 'system-C-link.rsp'),
                probe_response=digest(out / 'C/C-probe-link.rsp'))


def candidates(root, names):
    # Conservative include closure includes inactive preprocessor branches.
    # Reject unfamiliar external includes and macro-generated file names.
    text = {p.name: p.read_bytes().decode('latin1').replace('\\\n', '')
            for p in source_tree.sources(root).files.values()}
    require(set(names) <= set(text), 'missing executable C source')
    direct = {name for name, src in text.items() if NM.search(src)}
    includes = {}
    for name, src in text.items():
        local = set()
        for token in INCLUDE.findall(src):
            line = token.strip()
            if line in SPECIAL:
                continue
            match = re.match(r'["<]([^">]+)[">]', line)
            require(match and match[1] in text, ('untracked include', name, line))
            local.add(match[1])
        includes[name] = local
    seen = set(direct)
    more = True
    while more:
        more = {name for name, deps in includes.items() if seen & deps} - seen
        seen.update(more)
    return sorted(set(names) & seen), sorted(direct)


def relocations(elf):
    rows = []
    for section in elf.iter_sections():
        require(section['sh_type'] != 'SHT_REL', 'unexpected implicit addend')
        if section['sh_type'] != 'SHT_RELA':
            continue
        table = elf.get_section(section['sh_link'])
        owner = elf.get_section(section['sh_info']).name
        for entry in section.iter_relocations():
            sym = table.get_symbol(entry['r_info_sym'])
            dest = sym.name or elf.get_section(sym['st_shndx']).name
            rows.append((owner, entry['r_offset'], entry['r_info_type'], dest,
                         entry['r_addend'], sym['st_value'], sym['st_info']['type']))
    return sorted(rows)


def ranges(lines):
    opened = None
    blocks = []
    for i, line in enumerate(lines):
        if line.strip() == ';APP':
            require(opened is None, 'nested assembler group')
            opened = i
        elif line.strip() == ';NO_APP':
            require(opened is not None, 'assembler end without begin')
            blocks.append((opened, i))
            opened = None
    require(opened is None, 'assembler group left open')
    return blocks


def command(args, text=None):
    return subprocess.run(args, input=text, check=True, stdout=subprocess.PIPE).stdout


def measure(cc, root, out, name):
    from iram_idle import compile_options as idle_options
    source = source_tree.sources(root).file(name)
    path = out / 'C' / (source.stem + '.o')
    raw = path.read_bytes()
    flags = [cc, '--target=s1c33-none-elf', '-Oz', '-ffreestanding', '-fno-builtin',
             '-fno-stack-protector', '-Werror', '-Wno-invalid-source-encoding',
             *idle_options(source), *source_tree.sources(root).includes]
    listing = command(flags + ['-S', source, '-o', '-'])
    lines = listing.decode('latin1').splitlines()
    bounds = ranges(lines)
    row = dict(source=digest(source), object=sha(raw), listing=sha(listing), blocks=[])
    if not bounds:
        return row
    require(command(flags + ['-c', source, '-o', '-']) == raw, ('compiler replay', name))
    for i, (lo, hi) in enumerate(bounds):
        lines[lo] = 'audit_start_%d:' % i
        lines[hi] = 'audit_end_%d:' % i
    data = ('\n'.join(lines) + '\n').encode('latin1')
    blob = command([cc, '--target=s1c33-none-elf', '-c', '-x', 'assembler', '-', '-o', '-'], data)
    marked = ELFFile(io.BytesIO(blob))
    orig = ELFFile(io.BytesIO(raw))
    require(sections(raw) == sections(blob) and relocations(marked) == relocations(orig),
            ('temporary labels changed machine output', name))
    labels = {s.name: s for s in marked.get_section_by_name('.symtab').iter_symbols()
              if s.name.startswith('audit_')}
    require(len(labels) == 2 * len(bounds), ('assembler labels', name))
    funcs = [s for s in orig.get_section_by_name('.symtab').iter_symbols()
             if s['st_info']['type'] == 'STT_FUNC' and isinstance(s['st_shndx'], int)]
    for i, (lo, hi) in enumerate(bounds):
        x, y = labels['audit_start_%d' % i], labels['audit_end_%d' % i]
        sec = marked.get_section(x['st_shndx'])
        start, end = x['st_value'], y['st_value']
        require(x['st_shndx'] == y['st_shndx'] and start <= end and
                (end-start) % 2 == 0 and sec['sh_flags'] & 4, ('boundary', name))
        owners = [s for s in funcs if orig.get_section(s['st_shndx']).name == sec.name
                  and s['st_value'] <= start and end <= s['st_value'] + s['st_size']]
        if len(owners) != 1:
            label = next((ln.split(':')[0] for ln in reversed(lines[:lo])
                          if re.match(r'^[a-zA-Z_][a-zA-Z_0-9]*:', ln)
                          and not ln.startswith('audit_')), None)
            owners = [s for s in owners if s.name == label]
        require(len(owners) == 1, ('owner', name, sec.name, start, end))
        func = owners[0]
        ops = [' '.join(line.partition(';')[0].split()) for line in lines[lo+1:hi]
               if line.partition(';')[0].strip()]
        item = dict(section=sec.name, symbol=func.name,
                    offset=start-func['st_value'], bytes=end-start,
                    ops=ops, hash=sha(sec.data()[start:end]))
        if ops and ops[-1].startswith('jp ') and not ops[-1].startswith('jp %'):
            target = ops[-1][3:]
            refs = [r for r in relocations(orig) if r[0] == sec.name and start <= r[1] < end]
            require(len(refs) == 1 and refs[0][1:5] == (end-4, 6, target, 0),
                    ('unlinked JP', name, start))
            item['before_jump'] = sha(sec.data()[start:end-4])
        row['blocks'].append(item)
    return row


def word_type(ins, ops, source):
    op = ins.split()[0]
    if op in ('bset', 'bclr'):
        return 'atomic_bit_access'
    if op == 'nop':
        return 'timing_nop'
    if source == 'launcher_iram_power.c' and any(x.startswith(('jrgt.d ', 'jrle.d ')) for x in ops):
        require(op in ('jrgt.d', 'jrle.d', 'cmp', 'add', 'sub'), 'delay slot shape')
        return 'clock_delay_loop'
    if op in ('halt', 'slp'):
        return 'processor_wait'
    if op in ('pushn', 'popn'):
        return 'register_frame'
    if op == 'ld.w' and '%psr' in ins:
        return 'psr_transfer'
    if (re.fullmatch(r'ld.w %r\d+, 0', ins) or ins == 'or %r0, 16') and any('%psr' in x for x in ops):
        # These constants/operations have a C interpretation. They share an
        # ordered hardware transition and are not certified as replaceable.
        return 'mask_setup_in_psr_sequence'
    if source == 'input_iram_idle.c' and op in ('ext', 'ld.w'):
        return 'fixed_iram_counter_access'
    if source == 'gui_brightness.c' and op == 'ld.ub':
        return 'inherited_return_register'
    if source == 'launcher_iram_power.c' and ins == 'call %r4':
        return 'boot_stage_register_handoff'
    raise ValueError(('unclassified ordinary inline operation', source, ins))


def summary(rows):
    return dict(files=len({f for f, _ in rows}),
                functions=len({b['symbol'] for _, b in rows}),
                blocks=len(rows), zero_width=sum(not b['bytes'] for _, b in rows),
                bytes=sum(b['bytes'] for _, b in rows))


def groups(files, cpu):
    section = {v['section']: name for name, v in cpu['layouts'][0]['entries'].items()}
    require(len(section) == len(cpu['rows']), 'duplicate CPU section')
    recorded, ordinary, classes, ops = [], [], Counter(), Counter()
    cpu_bytes = Counter()
    for name, row in files.items():
        for block in row['blocks']:
            n = section.get(block['section'])
            if n is not None:
                require(cpu['rows'][n]['source'] == name, ('CPU provider', name, n))
                recorded.append((name, block))
                cpu_bytes[n] += block['bytes']
            else:
                ordinary.append((name, block))
                instructions = [op for op in block['ops'] if not op.endswith(':')]
                require(2 * len(instructions) == block['bytes'],
                        ('ordinary assembler expansion needs classification', name, block))
                for ins in instructions:
                    classes[word_type(ins, instructions, name)] += 2
                    ops[ins.split()[0]] += 1
    for n, row in cpu['rows'].items():
        require(cpu_bytes[n] == row['assembly_bytes'], ('CPU count', n, cpu_bytes[n], row))
    known, extra = summary(recorded), summary(ordinary)
    require(known['bytes'] == cpu['assembly_bytes'] and sum(classes.values()) == extra['bytes'],
            'unreconciled totals')
    by_file = {f: summary([(s, b) for s, b in ordinary if s == f]) for f, _ in ordinary}
    return dict(cpu=known, ordinary=extra, total=summary(recorded+ordinary),
                ordinary_bytes=dict(classes), ordinary_instruction_counts=dict(ops),
                ordinary_files=by_file, cpu_bytes={k: cpu_bytes[k] for k in cpu['rows']})


def function_locations(elf, names):
    result = {}
    for sym in elf.get_section_by_name('.symtab').iter_symbols():
        if sym.name not in names or sym['st_shndx'] == 'SHN_UNDEF':
            continue
        require(sym.name not in result and sym['st_info']['type'] == 'STT_FUNC',
                ('ambiguous function name', sym.name))
        result[sym.name] = sym
    require(set(result) == names, ('missing functions', names - result.keys()))
    return result


def jump(elf, sec, site, target):
    rel = elf.get_section_by_name('.rela' + sec.name)
    require(rel is not None and elf.get_section(rel['sh_info']).name == sec.name,
            'jump relocation section')
    refs = [r for r in rel.iter_relocations() if r['r_offset'] == site]
    require(len(refs) == 1 and refs[0]['r_info_type'] == 6 and not refs[0]['r_addend'],
            ('JP relocation', site))
    sym = elf.get_section(rel['sh_link']).get_symbol(refs[0]['r_info_sym'])
    require(sym.name == target.name and sym['st_value'] == target['st_value'],
            'JP destination symbol')
    off = site - sec['sh_addr']
    prefix, ins = struct.unpack_from('<HH', sec.data(), off)
    require(prefix & 0xe000 == 0xc000 and ins & 0xff00 == 0x1e00, 'expected EXT and JP')
    rel_words = ((prefix & 8191) << 8) | (ins & 255)
    delta = (rel_words ^ (1 << 20)) - (1 << 20)
    require(site + 2 + 2 * delta == target['st_value'], ('JP displacement', site, delta))
    return dict(site=hex(site), target=target.name, address=hex(target['st_value']))


def linked(path, kernel, files, expected):
    data = path.read_bytes()
    require(sha(data) == expected['elf'], 'CPU inventory and ELF mismatch')
    elf = ELFFile(io.BytesIO(data))
    loads = [p for p in elf.iter_segments() if p['p_type'] == 'PT_LOAD']
    image = kernel.read_bytes() if kernel else None
    blocks = [b for row in files.values() for b in row['blocks']]
    names = {b['symbol'] for b in blocks}
    targets = {op[3:] for b in blocks for op in b['ops'] if op.startswith('jp ') and not op.startswith('jp %')}
    funcs = function_locations(elf, names | targets)
    regions, locs, jumps, checked = [], {}, [], 0
    for b in blocks:
        name = b['symbol']
        sym = funcs[name]
        sec = elf.get_section(sym['st_shndx'])
        start = sym['st_value'] + b['offset']
        off = start - sec['sh_addr']
        size = b['bytes']
        require(sec['sh_flags'] & 6 == 6 and 0 <= off <= off+size <= sec['sh_size']
                and 0 <= b['offset'] <= b['offset']+size <= sym['st_size'],
                ('inline range', name, off, size))
        owner = '.c_support' if b['section'] == '.text' else b['section']
        require(sec.name == owner, ('final section', name, owner, sec.name))
        at = sec['sh_offset'] + off
        mapping = [p for p in loads if p['p_offset'] <= sec['sh_offset'] and
                   sec['sh_offset']+sec['sh_size'] <= p['p_offset']+p['p_filesz']]
        require(len(mapping) == 1, ('load coverage', name))
        seg = mapping[0]
        require(start == seg['p_vaddr'] + at-seg['p_offset'] and seg['p_flags'] & 1,
                ('virtual address', name))
        address = seg['p_paddr'] + at-seg['p_offset']
        locs[name] = dict(section=owner, VMA=hex(sym['st_value']), size=sym['st_size'],
                          LMA=hex(address-b['offset']))
        raw = data[at:at+size]
        if image is not None and size:
            pos = 64 + address - BASE
            require(pos >= 64 and image[pos:pos+size] == raw, ('loaded kernel', name))
        if size:
            regions.append((address, address+size, name))
        if 'before_jump' in b:
            require(b['ops'][-1].startswith('jp ') and size >= 4, 'JP shape')
            dest = funcs[b['ops'][-1][3:]]
            jumps.append(jump(elf, sec, start+size-4, dest))
            require(sha(raw[:-4]) == b['before_jump'], ('bytes before JP', name))
        else:
            require(sha(raw) == b['hash'], ('inline machine words', name, off))
        checked += size
    regions.sort()
    require(all(prev[1] <= cur[0] for prev, cur in zip(regions, regions[1:])),
            'overlapping assembly regions')
    return dict(elf=sha(data), kernel=sha(image) if image else None, bytes=checked,
                functions=locs, blocks=len(blocks), nonempty=len(regions), jumps=jumps)


def inventory(fw, cc, trial=None, jobs=1):
    build = fw / 'build'
    audit_path = build / 'c-stack-audit/C-own-stack-audit.json'
    audit = json.loads(audit_path.read_bytes())
    require(digest(cc) == audit['clang_sha256'], 'use the compiler matching the stack report')
    scope = {layout: inputs(build / layout, audit) for layout in LAYOUTS}
    programs = scope[LAYOUTS[0]]['executable']
    targets, direct = candidates(fw / 'src', programs)
    require(1 <= jobs <= 4, 'jobs must be in 1..4')
    print('Inspecting', len(targets), 'possible inline users across', len(programs),
          'code objects', flush=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = pool.map(lambda n: measure(cc, fw / 'src', build / LAYOUTS[0], n), targets)
        files = dict(zip(targets, results))
    pairs = {}
    for layout in LAYOUTS:
        out = build / layout
        pairs['full-' + layout] = (out / 'system-C.elf', out / 'kernel-system-C.bin')
    for layout in LAYOUTS:
        pairs['probe-' + layout] = (build / layout / 'C/C-probe.elf', None)
    if trial:
        for layout in LAYOUTS:
            out = trial / layout
            pairs['trial-' + layout] = (out / 'new.elf', out / 'guest-only.knl')
    first, *others = pairs.values()
    cpu = cpu_inventory.inventory(fw / PROFILE, audit_path, first[1], first[0],
                                  [p for p, _ in others])
    counts = groups(files, cpu)
    placements = {}
    for (tag, (path, image)), row in zip(pairs.items(), cpu['layouts']):
        current = linked(path, image, files, row)
        require(current['bytes'] == counts['total']['bytes'], ('placement total', tag))
        placements[tag] = current
        print(tag, current['bytes'], 'bytes checked', flush=True)
    require(placements.keys() == pairs.keys(), 'missing layout')
    return dict(result='PASS', tool=digest(Path(__file__)), cpu_tool=cpu['tooling'],
                compiler=audit['clang_sha256'], profile=cpu['profile'], audit=cpu['stack_audit'],
                direct_sources=direct, candidates=len(files), totals=counts,
                audited_objects=scope, listings=files, linked=placements,
                scope=('C33 inline asm emitted in selected C input sections. Excludes original '
                       'containers, external code, linker-generated bytes and ordinary compiler '
                       'output. Zero-width constraints do not count as instructions. '
                       'A C expression in a timed sequence can still require assembly.'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--fw', type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument('--cc', type=Path, default=config.TOOLCHAIN / 'clang.exe')
    cli.add_argument('--trial', type=Path, help='optional compact output parent with both layouts')
    cli.add_argument('--jobs', type=int, default=1)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    result = inventory(args.fw.resolve(), args.cc.resolve(), args.trial, args.jobs)
    payload = (json.dumps(result, sort_keys=True, indent=2)+'\n').encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        require(args.output.read_bytes() == payload, 'refusing to replace a different report')
    else:
        with args.output.open('xb') as handle:
            handle.write(payload)
    print('PASS', result['totals']['total'], sha(payload))

