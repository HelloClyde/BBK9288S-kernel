"""Normal GDI fill scenarios; caller owns all guests and actual lookup.
Full pixel/DC/GC/row-state/MMIO comparisons; exact temporary identity only.
"""
from pathlib import Path
import collections,struct,random,hashlib,json
from test_c_recovery import STACK
BASE=0x2740000;GC=BASE;DC=BASE+0x200;GAL=BASE+0x400;NODES=BASE+0x600;PIX=BASE+0x1000;SHADOW=BASE+0x4000;SCREEN=0x2292a08
FNS={GC+104:'native_gui_gc_FillRect',GC+108:'native_gui_fb2_DrawPixel',GC+116:'native_gui_fb2_DrawHLine',GAL+68:'native_gui_gal_SetClipping',GAL+84:'native_gui_gal_GetFgColor',GAL+88:'native_gui_gal_SetFgColor',GAL+124:'native_gui_gal_FillRect'}
def word(v):
    return struct.pack('<I', v & 4294967295)
def put(b, at, values):
    struct.pack_into('<' + 'I' * len(values), b, at, *[v & 4294967295 for v in values])
def exercise(guests,lookup,out):
 adapters=guests;LOOK=lookup;OUT=Path(out);OUT.mkdir(parents=True,exist_ok=True)
 rng=random.Random(1046);RAW=bytes(rng.getrandbits(8)for _ in range(0x7000));records=[];counts=collections.Counter()
 def case(x, y, width, height, label, *, mode=0, origin=(0, 0), clip=0, color=2, optional=True, shadow=0, screen=False, sequence=False):
     results = []
     for i, g in enumerate(adapters):
         r = g.remote
         if not sequence:
             r.write(BASE, RAW)
             r.write(36255596, bytes(140))
             r.write(295472, bytes(16))
             r.write(STACK - 4096, bytes(8192))
             gc = bytearray(168)
             put(gc, 0, [160, 240, 160, 240, 1, 2, 40, 9600])
             put(gc, 32, [305419896, 2864434397, 0, 0, 0, 159, 239, 4, 0, PIX])
             r.write(GC, gc)
             dc = bytearray(212)
             put(dc, 0, [0, 129, 0, 0, GC])
             put(dc, 32, [color])
             put(dc, 64, list(origin))
             put(dc, 112, [mode, 2, 3, 2, 3, 0, 0, 1, 1])
             rects = [(0, 0, 160, 240)] if clip == 0 else [(2, 3, 41, 80), (70, 5, 160, 100)] if clip == 1 else []
             bound = (min((a[0] for a in rects)), min((a[1] for a in rects)), max((a[2] for a in rects)), max((a[3] for a in rects))) if rects else (0, 0, 0, 0)
             put(dc, 176, [*bound, NODES if rects else 0, NODES + (len(rects) - 1) * 20 if rects else 0, 0])
             r.write(DC, dc)
             r.write(SCREEN, dc)
             for n, coords in enumerate(rects):
                 r.write(NODES + n * 20, b''.join((word(v) for v in [*coords, NODES + (n + 1) * 20 if n + 1 < len(rects) else 0])))
             r.write(GAL, bytes(152))
             r.write(36251068, word(GAL))
             r.write(37226196, word(160))
             r.write(36254444, word(shadow))
             r.write(36077724, word(SHADOW))
             for field, name in FNS.items():
                 r.write(field, word(LOOK[i][name] if optional or field != GAL + 88 else 0))
         args = [0 if screen else DC, x, y, width, height]
         value, events = g.run(LOOK[i]['native_gui_FillBox'], [v & 4294967295 for v in args])
         assert int.from_bytes(r.read(GC + 32, 4), 'little') == 305419896, 'FillBox failed to restore foreground'
         arena = bytearray(r.read(BASE, 28672))
         for field, name in FNS.items():
             expected = LOOK[i][name] if optional or field != GAL + 88 else 0
             assert int.from_bytes(r.read(field, 4), 'little') == expected, 'typed real callback slot changed'
             put(arena, field - BASE, [LOOK[0][name] if expected else 0])
         state = bytes(r.normalize(36255596, r.read(36255596, 140)))
         dma = bytes(r.normalize(295472, r.read(295472, 16)))
         pixels = r.read(PIX, 9600)
         if mode == 0 and origin == (0, 0) and (clip == 0) and (width > 0) and (height > 0) and (x >= 0) and (y >= 0) and (x + width <= 160) and (y + height <= 240) and (not sequence):
             expected = bytearray(RAW[PIX - BASE:PIX - BASE + 9600])
             for py in range(max(0, y), min(240, y + height)):
                 for px in range(max(0, x), min(160, x + width)):
                     offset = py * 40 + px // 4
                     shift = (3 - (px & 3)) * 2
                     expected[offset] = expected[offset] & ~(3 << shift) | (color & 3) << shift
             assert pixels == expected, ('visible pixel rectangle mismatch', label, i)
         results.append({'return': value, 'events': events, 'arena': arena.hex(), 'DC': r.read(DC, 212).hex(), 'screenDC': r.read(SCREEN, 212).hex(), 'row_state': state.hex(), 'DMA': dma.hex()})
     if results[1:] != [results[0]] * 2:
         (OUT / 'first-difference.json').write_text(json.dumps({'label': label, 'args': [x, y, width, height], 'results': results}, indent=2))
         raise AssertionError(label)
     counts['native_gui_FillBox'] += 1
     records.append({'function': 'native_gui_FillBox', 'label': label, 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
     if len(records) % 100 == 0:
         print('PASS', len(records), flush=True)
 for width in [1, 2, 3, 4, 7, 23, 24, 25, 31, 40, 60, 160]:
     for x in [0, 1, 3, 140]:
         for color in [0, 1, 2, 3]:
             case(x, 4, width, 3, f'width-{width}-x{x}-color{color}', color=color)
 for mode in [0, 1]:
     for origin in [(0, 0), (3, 2)]:
         for clip in [0, 1, 2]:
             for optional in [False, True]:
                 for shadow in [0, 1]:
                     for x, y, w, h in [(-4, -2, 12, 7), (8, 9, 40, 4), (146, 230, 20, 20), (0, 0, 0, 0)]:
                         case(x, y, w, h, f'map-{mode}-{origin}-{clip}-{optional}-{shadow}-{x}-{y}-{w}-{h}', mode=mode, origin=origin, clip=clip, optional=optional, shadow=shadow, screen=False)
 for phase in range(4):
     case(phase, 2, 28, 3, f'sequence-{phase}-first')
     case(phase + 3, 3, 24, 4, f'sequence-{phase}-second', sequence=True)
     case(phase + 5, 4, 40, 2, f'sequence-{phase}-third', sequence=True)
 return {'result':'PASS','cases':records,'per_function':dict(counts),'input_domain_observations':[]}
