"""Unchanged frozen GAL12 exercise; caller owns guests/modules. No private loaders."""
from pathlib import Path
import collections, hashlib, json, random, struct
from gui_row_lifetime_oracle import trace_rows
BASE = 41156608
SIZE = 32768
GC = BASE + 256
FB = BASE + 4096
SHADOW = BASE + 16384
STATE = 36255596
FLAG = 36254444
SPTR = 36077724
WIDTH = 37226196
DMA = 295472
HW = 33575730
POINTERS = [(100, 'native_gui_gc_ClipPoint'), (104, 'native_gui_gc_FillRect'), (108, 'native_gui_fb2_DrawPixel'), (116, 'native_gui_fb2_DrawHLine'), (128, 'native_gui_fb2_DrawVLine')]
NEW_NAMES = ('gal_FillRect', 'gal_DrawHLine', 'gal_DrawVLine', 'gal_DrawLine', 'gal_DrawRect', 'gc_DrawRect', 'gc_DrawLine', 'gc_DrawHSpan', 'gc_DrawVSpan', 'gc_ClipHLine', 'gc_ClipVLine', 'gc_ClipBox')
ROW_NAMES = ('packed2_CopyRow', 'packed2_BlitRow', 'packed2_SolidRow', 'fb2_DrawHLine', 'fb2_DrawVLine', 'gc_FillRect')

def word(v):
    return struct.pack('<I', v & 4294967295)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def exercise(guests, lookup, contracts, out):
    rng = random.Random(2458438162)
    records = []
    counts = collections.Counter()
    observations = []
    owners = [[] for _ in guests]
    tracked = [{**{'native_gui_' + name: table['native_gui_' + name] for name in NEW_NAMES + ROW_NAMES}, 'native_gui_hw_CopyBytes': table.get('native_gui_hw_CopyBytes',HW)} for table in lookup]

    def one(short, args, *, clip=0, bounds=(2, 3, 120, 40), shadow=0, fix=(), label='', reset=True):
        name = 'native_gui_' + short
        arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
        state = bytes((rng.getrandbits(8) for _ in range(140)))
        struct.pack_into('<18I', arena, GC - BASE, 160, 48, 160, 48, 1, 2, 40, 1920, 2712847106, 7, clip, *(v & 4294967295 for v in bounds), 4, 5, FB)
        values = []
        raw = []
        for index, g in enumerate(guests):
            r = g.remote
            if reset:
                owners[index].clear()
                for at, data in [(BASE, arena), (STATE, state), (FLAG, word(shadow)), (SPTR, word(SHADOW)), (WIDTH, word(160)), (DMA, bytes(16)), *fix]:
                    r.write(at, data)
                for offset, symbol in POINTERS:
                    r.write(GC + offset, word(lookup[index][symbol]))
            value, events, trace = trace_rows(g, lookup[index][name], [v & 4294967295 for v in args], tracked[index], contracts[index], retired_ranges=[(row['pattern'], row['pattern_end']) for row in owners[index]])
            frames = [row['data'] for row in trace['solid_frames_raw']]
            for frame in frames:
                assert frame['pattern_initialized'] and frame['retired_after_all_DMA_completed'] and (frame['active_DMA'] == 0)
                assert frame['pattern_end'] - frame['pattern'] == 62
            owners[index].extend(frames)
            pixels = bytearray(r.read(BASE, SIZE))
            row = bytearray(r.read(STATE, 140))
            ports = bytearray(r.read(DMA, 16))
            for offset, symbol in POINTERS:
                assert struct.unpack_from('<I', pixels, GC - BASE + offset)[0] == lookup[index][symbol]
                struct.pack_into('<I', pixels, GC - BASE + offset, lookup[0][symbol])
            normalized = []
            if owners[index]:
                owner = owners[index][-1]
                source = struct.unpack_from('<I', row, 132)[0]
                assert source == owner['pattern'], 'stored source is not the last actually proved pattern owner'
                assert struct.unpack_from('<I', ports, 12)[0] & 1 == 0
                for offset in [0, 132]:
                    pointer = struct.unpack_from('<I', row, offset)[0]
                    if source <= pointer < source + 62:
                        if offset == 0:
                            assert any((h['source_identity'].startswith('SolidRow.pattern+') for h in trace['hardware_logical'])) or not frames
                        normalized.append({'field': 'row+' + str(offset), 'raw': hex(pointer), 'owner_pattern': hex(source)})
                        struct.pack_into('<I', row, offset, 2130706432 + pointer - source)
                dma_source = struct.unpack_from('<I', ports, 4)[0]
                pointer = dma_source & 268435455
                if source <= pointer < source + 62:
                    assert any((h['source_identity'].startswith('SolidRow.pattern+') for h in trace['hardware_logical'])) or not frames
                    normalized.append({'field': 'DMA+4', 'raw': hex(dma_source), 'owner_pattern': hex(source)})
                    struct.pack_into('<I', ports, 4, dma_source & 4026531840 | 133169152 | pointer - source)
            values.append({'return': value, 'arena': pixels.hex(), 'row_state': row.hex(), 'DMA': ports.hex(), 'globals': [r.read(at, 4).hex() for at in [FLAG, SPTR, WIDTH]], 'logical_hardware': trace['hardware_logical'], 'actual_SolidRow_invocations': len(frames)})
            raw.append({'entry_order': events, 'lifetime': trace, 'normalized_exact_owned_fields': normalized})
        if not values[0] == values[1] == values[2]:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'args': args, 'clip': clip, 'bounds': bounds, 'shadow': shadow, 'fix': [(hex(a), bytes(data).hex()) for a, data in fix], 'reset': reset, 'values': values, 'raw_observations': raw}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label + '; see first-difference.json')
        counts[name] += 1
        records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        observations.append({'function': name, 'label': label, 'per_guest_raw': raw})
        if len(records) % 100 == 0:
            print('GAL real raster closure three-way PASS', len(records), flush=True)
    for clip in [0, 1]:
        for width in [-1, 0, 1, 2, 3, 23, 24, 25, 40, 159, 160]:
            for x in [-2, 0, 1, 119, 159]:
                one('gal_DrawHLine', [GC, x, 5, width, 2], clip=clip, shadow=x + width & 1, label=f'H-{clip}-{x}-{width}')
        for height in [-1, 0, 1, 2, 3, 24, 25, 47, 48]:
            for x in [0, 2, 119, 159]:
                one('gal_DrawVLine', [GC, x, 2, height, 3], clip=clip, shadow=x + height & 1, label=f'V-{clip}-{x}-{height}')
        for width in [-1, 0, 1, 2, 3, 24, 25, 40, 160]:
            for height in [-1, 0, 1, 2, 4]:
                one('gal_FillRect', [GC, 1, 2, width, height, 2], clip=clip, shadow=width + height & 1, label=f'fill-{clip}-{width}-{height}')
    spans = [(-5, -1), (-5, 0), (-5, 1), (-2, 3), (0, 0), (0, 1), (1, 0), (2, 119), (119, 120), (120, 120), (120, 121), (159, 160), (160, 161)]
    for clip in [0, 1, 2147483648]:
        for a, b in spans:
            for fixed in [2, 3, 40, 47]:
                one('gc_DrawHSpan', [GC, a, b, fixed], clip=clip, label=f'Hspan-{clip:x}-{a}-{b}-{fixed}')
                one('gc_DrawVSpan', [GC, fixed, a, b], clip=clip, label=f'Vspan-{clip:x}-{a}-{b}-{fixed}')
    rectangles = [(0, 0, 0, 0), (1, 2, 40, 20), (40, 20, 1, 2), (-5, -5, 4, 4), (-10, 1, 170, 3), (2, 3, 120, 40), (119, 39, 121, 41), (159, 47, 160, 48)]
    for clip in [0, 1, 2147483648]:
        for i, rect in enumerate(rectangles):
            one('gc_DrawRect', [GC, *rect], clip=clip, shadow=i & 1, label=f'raw-rect-{clip:x}-{i}')
            one('gal_DrawRect', [GC, *rect, 3], clip=clip, shadow=i & 1, label=f'GAL-rect-{clip:x}-{i}')
    endpoints = []
    for dx, dy in [(1, 1), (6, 2), (2, 6), (0, 8), (8, 0), (4, 4), (13, 5), (5, 13)]:
        for sx, sy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
            endpoints.append((80, 24, 80 + dx * sx, 24 + dy * sy))
    endpoints += [(0, 0, 159, 47), (159, 47, 0, 0), (80, -20, 80, 70), (-20, 24, 180, 24), (-20, -10, 180, 60), (0, 47, 159, 0), (2, 3, 3, 3), (4, 4, 4, 4)]
    for clip in [0, 1, 2147483648]:
        for i, line in enumerate(endpoints):
            for draw_last in [0, 1]:
                one('gc_DrawLine', [GC, *line, draw_last], clip=clip, shadow=i & 1, label=f'raw-line-{clip:x}-{i}-{draw_last}')
            one('gal_DrawLine', [GC, *line, 3], clip=clip, shadow=i & 1, label=f'GAL-line-{clip:x}-{i}')
    for i in range(160):
        line = [rng.randrange(-20, 181), rng.randrange(-10, 59), rng.randrange(-20, 181), rng.randrange(-10, 59)]
        one('gc_DrawLine', [GC, *line, i & 1], clip=i % 3 and 1 or 0, shadow=i & 1, label=f'random-raw-line-{i}')
        one('gal_DrawLine', [GC, *line, rng.getrandbits(32)], clip=i % 3 and 1 or 0, shadow=i & 1, label=f'random-GAL-line-{i}')
    for i in range(16):
        line = [0, 0, 3, 1] if i & 1 else [3, 1, 0, 0]
        for kind in ['gc_DrawLine', 'gal_DrawLine']:
            one(kind, [GC, *line, 1 if kind == 'gc_DrawLine' else i], shadow=1, fix=[(SPTR, word(GC + 32))], label=f'foreground-shadow-alias-{kind}-{i}')
    one('gal_FillRect', [GC, 1, 2, 40, 3, 2], shadow=1, label='sequence-fill')
    one('gal_DrawLine', [GC, 1, 2, 15, 8, 3], reset=False, label='sequence-line-preserved-row-source')
    one('gal_DrawRect', [GC, 1, 2, 40, 8, 1], reset=False, label='sequence-rect-replaces-pattern')
    one('gal_DrawHLine', [GC, 1, 9, 25, 2], reset=False, label='sequence-new-row-owner')
    return {'result': 'PASS', 'case_count': len(records), 'cases': records, 'per_function': dict(counts), 'raw_body_and_lifetime_observations': observations, 'real_frozen_row_pixel_and_DMA_bodies': True, 'original_entry_negative_guards': True, 'normalization': 'Only five proved GC callback slots and three exact fields inside the actual62-byte retired synchronous pattern; raw observations retained.', 'native_hardware_boundary': '02005332..02005388 DMA PSR/MMIO leaf, not recovered as C'}
