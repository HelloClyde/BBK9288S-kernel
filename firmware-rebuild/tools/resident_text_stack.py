# SPDX-License-Identifier: Apache-2.0
"""Synchronous C33 stack demand for built-in memory-resident text output.

For an entire invocation every participating DC and logfont must select
the original Raw/VBF and ISO/GB2312/GBK methods. Require unchanged boot
tables and the factory GAL output. Raw GBK must use a 32-byte glyph, or
native_gui_text_font_file must stay null. This excludes both external
file reads. Values are measured from function entry, independent of the
caller's own frame. Inputs and writable destinations must be valid and
disjoint from these tables. No bound for plug-ins, IRQs, faults, or the
whole task is inferred. The unqualified graph stays unchanged.
"""
import argparse
import gzip
import json
import struct
from pathlib import Path

from elftools.elf.elffile import ELFFile
import font_image_stack as base
import linked_stack as stack
from native_flow import Image

require = stack.require
sha, digest = base.sha, base.digest
RAW = base.RAW + 'Bitmap'
BLIT = 'native_gui_text_BlitGlyph'
GLYPH = 'native_gui_text_DrawGlyph'
STRING = 'native_gui_text_DrawString'
OUTPUT = 'native_gui_TextOutLen'
FILE = 'native_fs_abs_read'
DESCENT = (base.RAW+'Descent', base.VBF+'Descent')
BITMAP = (RAW, base.VBF+'Bitmap')
OFFSET = tuple(m.replace('Length', 'Offset') for m in base.CHARSETS)

# Only six-byte direct CALLs are canonicalized. Relocation targets are
# validated both against the decoded instructions and the stack graph.
CONTRACTS = {
    GLYPH: ('11da86bacf725e8808a062f168b924175427508648a3b27e50a9e2aaab4a8cb0',
            {432:BLIT}),
    RAW: ('96d17157a6cb7460c11fc40f26ae42848c48cf0c1d64ca06bc7eb71cda360d37',
          {10:'native_gui_text_CharacterVariant', 136:'native_runtime_memset',
           302:FILE, 464:'native_runtime_memcpy', 484:'native_runtime_memset', 530:FILE}),
    STRING: ('15aae63ff9fd8943fc190b8229a8294cc792006a4518edd2fdf03eb61351542b',
             {112:base.START, 222:GLYPH}),
    OUTPUT: ('38e34b7d56ae9b3bdefa7801b81556362587f4e8a3e9897a5c28be8b8658c32f',
             {24:'native_runtime_strlen', 66:base.MEASURE, 102:'native_runtime_map_divide',
              140:'native_gui_internal_RefreshDCClip', 188:'native_runtime_map_divide',
              224:'native_runtime_map_divide', 290:'native_gui_NormalizeRect',
              304:'native_gui_IntersectRect', 338:'native_gui_DoesIntersect', 392:STRING}),
}

# Every live value already includes the saved return PC. A null-guarded
# site has no reachable call on the selected built-in tables.
SITES = {
    # Device +92 -> charset +24, repeated if the default character is used.
    RAW: ((36,28,OFFSET), (62,28,OFFSET)),
    # Device +88 -> methods. +52 is null, so width uses +0. At +226,
    # +44 is null even with style bit 2, so the +40 bitmap is mandatory.
    # +56 is always null. This bypasses both nested background methods.
    GLYPH: ((78,76,()), (102,76,base.WIDTH), (226,76,BITMAP),
            (262,76,()), (360,76,()), (388,76,())),
    # SBC and optional MBC height, descent and character length.
    STRING: ((36,88,base.HEIGHT), (54,88,DESCENT), (76,88,base.HEIGHT),
             (92,88,DESCENT), (152,88,base.CHARSETS), (180,88,base.CHARSETS)),
    OUTPUT: ((378,64,(base.CLIP,)),)
}


def validate_code(rows, sym, code, ops):
    base.instructions(sym, code, ops, rows)
    for name, (fingerprint, calls) in CONTRACTS.items():
        start = sym[name]
        row = rows[start]
        end = start + row['bytes']
        buf = bytearray(code[start-stack.BASE:end-stack.BASE])
        require(sha(buf) == row['code'] and name == row['name'], 'body '+name)
        mem = Image(code, stack.BASE, start, end, ops)
        pc, found = start, {}
        while pc < end:
            op = mem.decode(pc)
            off = pc - start
            if op.base == 'call' and op.relative:
                require(off in calls and op.end == pc+6, 'call extent '+name)
                base.vectors.call(op, sym[calls[off]])
                found[off] = rows[op.target]['name']
                buf[off:off+6] = bytes(6)
            pc = op.end
        direct = {int(v['at'],16)-start: int(v['target'],16) for v in row['calls']}
        require(direct == {off:sym[n] for off,n in calls.items()}, 'graph targets '+name)
        require(pc == end and found == calls and sha(buf) == fingerprint, 'instructions '+name)
    # RawBitmap compares GBK glyph size with 32 at +148. The branch to
    # +220 bypasses both reads. For 72 or 24 bytes, +260 and +494 load
    # the same file pointer, then +270 and +504 bypass their calls when
    # it is null. Both branches return the glyph buffer via +212.
    require(sym['native_gui_text_font_file'] == 0x2380488, 'font file slot')


def validate_tables(elf, code):
    section = elf.get_section_by_name('.symtab')
    index = {}
    for s in section.iter_symbols():
        index.setdefault(s.name,set()).add(s['st_value'])
    sym = {k:next(iter(v)) for k,v in index.items() if len(v) == 1}

    def exact(addr, size):
        hits = [s for s in elf.iter_sections() if s['sh_flags'] & 2
                and s['sh_type'] != 'SHT_NOBITS'
                and s['sh_addr'] <= addr and addr+size <= s['sh_addr']+s['sh_size']]
        require(len(hits) == 1, 'boot section')
        start = addr-hits[0]['sh_addr']
        return hits[0].data()[start:start+size]
    tables = base.sources(sym, code, exact)
    for key, table in tables.items():
        entries = section.get_symbol_by_name('native_boot_calls_'+key)
        length = 44 if key in ('raw','vbf') else table['bytes']
        require(len(entries) == 1 and entries[0]['st_size'] == length
                and entries[0]['st_info']['type'] == 'STT_OBJECT', 'boot table '+key)
        if key in ('raw','vbf'):
            i = ('raw','vbf').index(key)
            extra = {28:DESCENT[i], 40:BITMAP[i]}
        elif key in ('iso','gb2312','gbk'):
            extra = {4:OFFSET[('iso','gb2312','gbk').index(key)]}
        else:
            continue
        address = int(table['source'],16)
        data = exact(address,length)
        for off,n in extra.items():
            require(struct.unpack_from('<I',data,off)[0] == sym[n], 'font callback '+n)
            table['fields'][str(off)] = n
    return sym, tables


def graph(rows, sym, extra, resident):
    nodes, resolved, excluded = {}, {}, []
    contracts = {**base.SITES, **extra}
    for addr, row in rows.items():
        n = row['name']
        blockers = list(row['blockers'])
        calls = [(int(e['at'],16),int(e['target'],16),e['live'],e['kind']) for e in row['calls']]
        if n in contracts:
            observed = sorted((int(v['at'],16)-addr,v['live'],v['reason']) for v in blockers)
            require(addr == sym[n] and row['peak'] is None and
                    observed == [(off,live,'indirect call') for off,live,_ in contracts[n]],
                    'callback sites '+n)
            blockers.clear()
            resolved[n] = []
            for off,live,targets in contracts[n]:
                calls += [(addr+off,sym[t],live,'built-in') for t in targets]
                resolved[n].append(dict(site=hex(addr+off),live=live,targets=list(targets),
                                        null_guarded=not targets))
        if resident and n == RAW:
            excluded = [(s-addr,l) for s,t,l,_ in calls if t == sym[FILE]]
            require(excluded == [(302,28),(530,28)], 'file calls')
            calls = [e for e in calls if e[1] != sym[FILE]]
        nodes[addr] = dict(local=row['own_or_ros'],calls=calls,stops=blockers)
    require(set(resolved) == set(contracts), 'missing method caller')
    return nodes, resolved, excluded


def analyze_graph(rows,sym):
    base_bounds = stack.solve(graph(rows,sym,{},False)[0])
    methods_only = stack.solve(graph(rows,sym,SITES,False)[0])
    nodes, resolved, excluded = graph(rows,sym,SITES,True)
    resident = stack.solve(nodes)
    stock = {a:r['peak'] for a,r in rows.items() if r['peak'] is not None}
    for prev,now in ((stock,base_bounds),(base_bounds,methods_only),(methods_only,resident)):
        require(all(a in now and now[a][0]==(v if isinstance(v,int) else v[0])
                    for a,v in prev.items()), 'previous proof changed')
    require(sym[FILE] not in resident and sym[RAW] not in methods_only,
            'external font reads need a fresh review')
    roots = {}
    for name in (RAW,GLYPH,STRING,OUTPUT):
        at = sym[name]
        require(at in resident and at not in methods_only, 'peak '+name)
        path = []
        while True:
            peak,via = resident[at]
            step = dict(entry=hex(at),name=rows[at]['name'],peak=peak)
            path.append(step)
            if via is None:
                break
            site,child = via
            live = next(e[2] for e in nodes[at]['calls'] if e[:2]==via)
            require(peak == live+resident[child][0], 'peak witness')
            step.update(at=hex(site),live=live)
            at = child
        roots[name] = dict(synchronous=path[0]['peak'],witness=path)
    entries = sorted(set(resident)-set(base_bounds))
    incoming = [dict(caller=r['name'],entry=hex(a),site=e['at'],
                     live=e['live'],through=e['live']+resident[sym[OUTPUT]][0],
                     caller_bound=resident[a][0] if a in resident else None)
                for a,r in rows.items() for e in r['calls'] if int(e['target'],16)==sym[OUTPUT]]
    return dict(roots=roots,sites=resolved,excluded_file_read_offsets=excluded,
                bounds=dict(original=len(stock),with_font_image=len(base_bounds),
                            with_methods=len(methods_only),resident=len(resident),total=len(rows)),
                new=[dict(entry=hex(a),name=rows[a]['name'],synchronous=resident[a][0])
                     for a in entries],text_output_calls=incoming)


def analyze(elf,kernel,profile,opcodes):
    original = stack.analyze(elf,kernel,profile,opcodes)
    code = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    rows = {int(a,16):r for a,r in original['functions'].items()}
    with elf.open('rb') as stream:
        sym,tables = validate_tables(ELFFile(stream),code)
    validate_code(rows,sym,code,ops)
    tools = [Path(__file__),Path(base.__file__),Path(base.vectors.__file__),
             Path(stack.ros.compiler_integer_exports.__file__)]
    return dict(result='SCOPED_RESIDENT_TEXT_STACK',ELF=original['ELF'],kernel=original['kernel'],
                source_profile=original['source_profile'],instructions=original['instructions'],
                tools={**original['tools'],**{p.name:digest(p) for p in tools}},scope=__doc__,
                tables=tables,**analyze_graph(rows,sym),whole_system_stack_bound_proven=False,
                interrupt_nesting_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('elf','kernel','opcodes','out'):
        parser.add_argument('--'+field,type=Path,required=True)
    args = parser.parse_args()
    spec = Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    report = analyze(args.elf,args.kernel,spec,args.opcodes)
    with args.out.open('x') as output:
        json.dump(report,output,indent=2,sort_keys=True)
    print(report['bounds'])
