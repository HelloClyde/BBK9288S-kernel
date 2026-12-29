# SPDX-License-Identifier: Apache-2.0
"""Conditional C33 stack checks for built-in font measurement and image drawing.

These are synchronous bounds for the named entries, relative to entry SP.
Assume the boot tables were copied intact and remain unchanged for the
entire request. Every selected font must use the stock Raw or VBF ops
and ISO, GB2312 or GBK charset. GAL must still point at the stock output
table and all active image GCs must retain their FB2 PutImageArea method.
This does not constrain plug-ins or caller supplied methods. Interrupt
stack demand is additional at every instruction, including temporary
low points. Neither asynchronous nor whole-system limits are proven.
"""
import argparse
import gzip
import json
import struct
from pathlib import Path

from elftools.elf.elffile import ELFFile
import linked_stack as stack
from native_flow import Image
import typed_timer_vectors as vectors

require = stack.require
sha = stack.ros.sha
digest = stack.ros.digest
ROM, RAM = 0x225270c, 0x2380000

# Each checksum covers the complete installed instruction stream except
# the exact six-byte CALLs listed beside it. Verify these calls by target
# and by machine encoding (including both EXT words) before masking.
FINGERPRINTS = \
{'native_gui_text_StartString': ('e7a20dba8d39f1ce39c23bb752b5a3fc8c04479be64e3df5f9f782ac8a041c31', {}),
 'native_gui_text_Measure': ('eda1123aba68343c5c5917c53a88130de9bcd06d8ee1019ca76d9cd2c3c6fff7',
                             {60: 'native_gui_text_StartString', 166: 'native_gui_text_CharAdvance'}),
 'native_gui_text_CharAdvance': ('d73112d3c3d779c4c932652da5ad56faf5e9f4e0608d327ac6d4c00f7f6ca8e7', {}),
 'native_gui_PutImageArea': ('3b39f23d2009351ae37bd2acb150c8a0be9607bfa19d0911a9798c07c361e61f',
                             {44: 'native_gui_internal_RefreshDCClip',
                              118: 'image_map',
                              136: 'image_map',
                              150: 'image_map',
                              164: 'image_map',
                              192: 'native_gui_NormalizeRect',
                              218: 'native_gui_IntersectRect',
                              258: 'native_gui_DoesIntersect'}),
 'image_area': ('1788bd903019ffe9a4f65c6907edf2bcef9bc9ad675bba8d8c61f42ef9a093c4', {}),
 'native_gui_gal_PutImageArea': ('6562b1740d28a2890962b583b459e46d2d7b26b3c464eabae741c6d1379edea3',
                                 {42: 'image_area'}),
 'native_gui_gc_Open': ('f6651a9771237ba4e328ae65a24613403039e72df22678ce06031f94853f0b7f', {}),
 'native_gui_gal_InitOutput': ('8ba0fb63eb1932c305d2ba1ea6f8352b0b50b0b8452a79b550dbd598c3514f9d',
                               {142: 'native_gui_gal_MapColor',
                                154: 'native_gui_gal_SetColorfulPalette',
                                184: 'native_gui_gal_SetClipping'})}

START = 'native_gui_text_StartString'
MEASURE = 'native_gui_text_Measure'
ADVANCE = 'native_gui_text_CharAdvance'
IMAGE = 'native_gui_PutImageArea'
ROOTS = ('native_dictionary_LayoutDictView', 'native_dictionary_LayoutTextView',
         'native_gui_DrawSkinImage')
RAW, VBF = 'native_gui_text_Raw', 'native_gui_vbf_'
CHARSETS = ('native_gui_text_ISOCharLength', 'native_gui_text_GB2312CharLength',
            'native_gui_text_GBKCharLength')
HEIGHT = (RAW+'Height', VBF+'Height')
WIDTH = (RAW+'CharWidth', VBF+'CharWidth')
CLIP = 'native_gui_gal_SetClipping'
GAL = 'native_gui_gal_PutImageArea'
FB2 = 'native_gui_fb2_PutImageArea'

# (offset, live bytes including saved return PC, targets)
# An empty target set requires a proven null guard in the built-in tables.
# The original unqualified stack graph never loses an unresolved site.
SITES = {
    # The tests of devfont+88 -> font_ops+48 guard start_str_output.
    START: ((0x1c, 16, ()), (0x2e, 16, ())),
    # The conditional at +0x12 bypasses both bbox at +52 and advance
    # at +56 when bbox is null. The else arm reads get_char_width at +0.
    ADVANCE: ((0x24, 44, ()), (0x3a, 44, ()), (0x46, 44, WIDTH)),
    # Both font height reads at +16. Both charset length reads at +20.
    MEASURE: ((0x22, 48, HEIGHT), (0x34, 48, HEIGHT),
              (0x76, 48, CHARSETS), (0x90, 48, CHARSETS)),
    # GAL+68, GAL+212. The inner method is GC+164 from FB2 driver+84.
    IMAGE: ((0x130, 64, (CLIP,)), (0x148, 64, (GAL,))),
    'image_area': ((0x13a, 32, (FB2,)),)
}


def instructions(sym, code, ops, rows):
    for n, (check, calls) in FINGERPRINTS.items():
        start = sym[n]
        row = rows[start]
        end = start + row['bytes']
        image = Image(code, stack.BASE, start, end, ops)
        data = bytearray(code[start-stack.BASE:end-stack.BASE])
        require(sha(data) == row['code'], 'code mismatch '+n)
        seen = {}
        pc = start
        while pc < end:
            op = image.decode(pc)
            if op.base == 'call' and op.relative:
                offset = pc - start
                require(offset in calls and op.end == pc+6, 'unexpected direct call '+n)
                target = sym[calls[offset]]
                vectors.call(op, target)
                seen[offset] = rows[target]['name']
                data[offset:offset+6] = bytes(6)
            pc = op.end
        require(pc == end and seen == calls and sha(data) == check, 'unverified code '+n)


def sources(sym, code, exact):
    result = {}

    def read(address, size):
        expected = exact(address, size)
        require(len(expected) == size and expected == code[address-stack.BASE:address-stack.BASE+size],
                'inconsistent boot source')
        return expected

    def table(key, size, fields, owner=None, displacement=0):
        start = sym['native_boot_calls_'+key]
        ram = start-ROM+RAM
        if owner:
            require(sym[owner]+displacement == ram, 'boot receiver '+key)
        data = read(start, size)
        for offset, name in fields.items():
            actual, = struct.unpack_from('<I', data, offset)
            target = sym[name] if name else 0
            require(actual == target, 'callback or null guard '+key+'+'+str(offset))
        result[key] = dict(source=hex(start), destination=hex(ram), sha256=sha(data),
                           bytes=size, fields={str(k): v for k, v in fields.items()})

    for i, (key, owner) in enumerate((('raw','native_gui_font_raw_ops'),
                                      ('vbf','native_gui_vbf_methods'))):
        # The last six slots are zero initialization, not extra functions.
        table(key, 68, {0:WIDTH[i], 16:HEIGHT[i], 44:None, 48:None, 52:None, 56:None, 60:None, 64:None}, owner)
    for charset, name in zip(('iso', 'gb2312', 'gbk'), CHARSETS):
        table(charset, 28, {0:name})
    table('gal_draw', 160, {8:CLIP, 152:GAL}, 'native_gui_output_template', 60)
    table('framebuffer', 72, {68:FB2}, 'native_gui_fb2_driver', 16)
    require(sym['native_gui_gal_output'] == 0x22925bc and
            sym['native_gui_fb2_driver_pointer'] == 0x2268148, 'GAL pointer slot')
    return result


def conditional(rows, sym):
    # Follow only the named roots. Substitution is local to this analysis,
    # never a new global bound on any user-supplied font or graphics method.
    queue = [sym[n] for n in ROOTS]
    graph, resolved = {}, {}
    while queue:
        a = queue.pop()
        if a in graph:
            continue
        row = rows[a]
        n = row['name']
        calls = [(int(e['at'],16), int(e['target'],16), e['live'], e['kind'])
                 for e in row['calls']]
        if n in SITES:
            require(a == sym[n] and row['peak'] is None, 'consumer identity '+n)
            seen = sorted((int(s['at'],16)-a, s['live'], s['reason']) for s in row['blockers'])
            require(seen == [(off,live,'indirect call') for off,live,_ in SITES[n]],
                    'unexpected callback site '+n)
            resolved[n] = []
            for off,live,methods in SITES[n]:
                calls += [(a+off,sym[m],live,'built-in') for m in methods]
                resolved[n].append(dict(site=hex(a+off), live=live, targets=list(methods),
                                        null_guarded=not methods))
        else:
            require(not row['blockers'], 'additional unresolved call '+n)
        graph[a] = dict(local=row['own_or_ros'], calls=calls, stops=[])
        queue.extend(t for _,t,_,_ in calls)
    require(set(resolved) == set(SITES), 'missing consumer')
    bounds = stack.solve(graph)
    require(set(bounds) == set(graph), 'unresolved graph')
    for a,(peak,via) in bounds.items():
        if rows[a]['peak'] is not None:
            require(rows[a]['peak'] == peak, 'existing bound changed')
    report = {}
    for name in ROOTS:
        a = sym[name]
        row = rows[a]
        require(row['peak'] is None and len(row['calls']) == 1, 'public boundary')
        edge = row['calls'][0]
        child = int(edge['target'],16)
        require(child == sym[name+'_body'] and edge['kind'] == 'bridge call', 'body')
        local = row['own_or_ros']
        require((local, edge['live']) == ((276,8), (288,8), (24,12))[ROOTS.index(name)],
                'wrapper stack contract')
        with_body = edge['live'] + bounds[child][0]
        require(bounds[a][0] == max(local, with_body), 'independent peak')
        report[name] = dict(temporary=local, live=edge['live'], body=bounds[child][0],
                            with_body=with_body, synchronous=max(local, with_body))
    return dict(roots=report, sites=resolved, nodes=len(graph),
                calls=sum(len(row['calls']) for row in graph.values()))


def analyze(elf, kernel, profile, opcodes):
    original = stack.analyze(elf, kernel, profile, opcodes)
    code = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    rows = {int(k,16):v for k,v in original['functions'].items()}
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        by_name = {}
        for symbol in image.get_section_by_name('.symtab').iter_symbols():
            if symbol.name:
                by_name.setdefault(symbol.name, set()).add(symbol['st_value'])
        sym = {n:next(iter(values)) for n,values in by_name.items() if len(values) == 1}
        # Symbol lengths cover the C callback records. The two font
        # records are followed by six null slots in the copied boot data.
        for key, length in (('raw',44),('vbf',44),('iso',28),('gb2312',28),
                            ('gbk',28),('gal_draw',160),('framebuffer',72)):
            entries = image.get_section_by_name('.symtab').get_symbol_by_name(
                'native_boot_calls_'+key)
            require(entries and len(entries) == 1 and entries[0]['st_size'] == length
                    and entries[0]['st_info']['type'] == 'STT_OBJECT', 'boot table metadata')
        def exact(a, size):
            hits = [s for s in image.iter_sections() if s['sh_flags'] & 2
                    and s['sh_type'] != 'SHT_NOBITS'
                    and s['sh_addr'] <= a and a+size <= s['sh_addr']+s['sh_size']]
            require(len(hits) == 1, 'table extent')
            off = a-hits[0]['sh_addr']
            return hits[0].data()[off:off+size]
        tables = sources(sym, code, exact)
    instructions(sym, code, ops, rows)
    values = conditional(rows, sym)
    return dict(result='SCOPED_FONT_IMAGE_STACK', ELF=original['ELF'], kernel=original['kernel'],
                instructions=original['instructions'], source_profile=original['source_profile'],
                tools={**original['tools'], Path(__file__).name:digest(Path(__file__)),
                       **{p.name:digest(p) for p in (Path(vectors.__file__), Path(stack.ros.compiler_integer_exports.__file__))}},
                scope=__doc__, tables=tables, **values, whole_system_stack_bound_proven=False,
                interrupt_nesting_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('elf', 'kernel', 'opcodes', 'out'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    spec = Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    report = analyze(args.elf, args.kernel, spec, args.opcodes)
    with args.out.open('x') as output:
        json.dump(report, output, sort_keys=True, indent=2)
    print(report['roots'])
