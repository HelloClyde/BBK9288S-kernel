"""Frozen bitmap placement/transparent/clip/repeat/Button cases. No backend output fixture."""
from pathlib import Path
import json,struct,hashlib,collections
from test_c_recovery import STACK
B = 41156608
GC = B
DC = B + 512
GAL = B + 1024
NODE = B + 2048
BM = B + 2560
CLIPSTATE = B + 2816
CONTROL = B + 3072
DATA = B + 3584
RECT = B + 3840
SRC = B + 4096
PIX = B + 20480
SHADOW = B + 32768
HEAP = B + 49152
SIZE = 131072
SCREEN = 36252168
ROW = 36255596
DMA = 295472
FNS = {GC + 104: 'native_gui_gc_FillRect', GC + 108: 'native_gui_fb2_DrawPixel', GC + 116: 'native_gui_fb2_DrawHLine', GC + 144: 'native_gui_fb2_PutBox', GC + 152: 'native_gui_fb2_PutBoxMask', GAL + 28: 'native_gui_gal_BytesPerPixel', GAL + 68: 'native_gui_gal_SetClipping', GAL + 84: 'native_gui_gal_GetFgColor', GAL + 88: 'native_gui_gal_SetFgColor', GAL + 124: 'native_gui_gal_FillRect', GAL + 128: 'native_gui_gal_PutBox', GAL + 136: 'native_gui_gal_PutBoxMask', GAL + 140: 'native_gui_gal_ScaleBox'}
def put(buf, at, values):
    struct.pack_into('<' + 'I' * len(values), buf, at, *[v & 4294967295 for v in values])
def word(v):
    return struct.pack('<I', v & 4294967295)

def exercise(guests,lookup,out):
 adapters=guests;LOOK=lookup;OUT=Path(out);OUT.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()

 def case(name, width, height, x=4, y=4, key=4294967295, shadow=0, clipping=False, bounds=(4, 4, 31, 15), *, source_width=None, source_height=None, mode=0, cached=0, clip=0, sequence=False, screen=False, label=''):
     sw = source_width or width
     sh = source_height or height
     results = []
     for i, g in enumerate(adapters):
         r = g.remote
         cb = 36806340 + 48
         if not sequence:
             raw = bytearray((j * 37 + width + height & 255 for j in range(SIZE)))
             gc = bytearray(168)
             put(gc, 0, [160, 240, 160, 240, 1, 2, 40, 9600])
             put(gc, 32, [305419896, 0, 1 if clipping else 0, *bounds, 4, 0, PIX])
             raw[:168] = gc
             dc = bytearray(212)
             put(dc, 0, [0, 130 if cached else 129, 0, CONTROL if cached else 0, GC])
             put(dc, 112, [mode, 2, 3, 2, 3, 0, 0, 1, 1])
             rects = [(0, 0, 160, 240)] if clip == 0 else [(0, 0, 20, 100), (28, 0, 80, 100)] if clip == 1 else []
             bound = (min((a[0] for a in rects)), min((a[1] for a in rects)), max((a[2] for a in rects)), max((a[3] for a in rects))) if rects else (0, 0, 0, 0)
             put(dc, 176, [*bound, NODE if rects else 0, NODE + (len(rects) - 1) * 20 if rects else 0, 0])
             put(dc, 204, [CLIPSTATE, 0])
             raw[DC - B:DC - B + 212] = dc
             for j, q in enumerate(rects):
                 put(raw, NODE - B + j * 20, [*q, NODE + (j + 1) * 20 if j + 1 < len(rects) else 0])
             raw[CONTROL - B:CONTROL - B + 512] = bytes(512)
             raw[CLIPSTATE - B:CLIPSTATE - B + 32] = bytes(32)
             put(raw, CLIPSTATE - B, [*bound, NODE if rects else 0, NODE + (len(rects) - 1) * 20 if rects else 0, 0, 0])
             put(raw, CONTROL - B, [18])
             put(raw, CONTROL - B + 96, [CLIPSTATE])
             put(raw, CONTROL - B + 36, [0 if cached == 2 else 134217728])
             put(raw, CONTROL - B + 108, [BM])
             put(raw, CONTROL - B + 112, [DATA])
             put(raw, DATA - B, [0, BM])
             put(raw, RECT - B, [x, y, x + width - 1, y + height - 1])
             put(raw, BM - B, [0, sw, sh, sw])
             raw[BM - B + 16:BM - B + 20] = bytes([1, 8, 0, 0])
             put(raw, BM - B + 20, [SRC, key])
             raw[SRC - B:SRC - B + 16384] = bytes((j + j // max(sw, 1) & 3 for j in range(16384)))
             r.write(B, raw)
             r.write(SCREEN, dc)
             r.write(ROW, bytes(140))
             r.write(DMA, bytes(16))
             r.write(36254444, word(shadow))
             r.write(36077724, word(SHADOW))
             r.write(37226196, word(160))
             r.write(36251068, word(GAL))
             r.write(STACK - 4096, bytes(8192))
             cb = 36806340 + 48
             r.write(cb, word(cb) + word(cb) + bytes.fromhex('01010000'))
             r.write(36806144, bytes(2))
             v, ev = g.run(LOOK[i]['native_heap_init'], [HEAP, HEAP + 40960])
             assert v == 0 and (not ev)
             for at, fn in FNS.items():
                 r.write(at, word(LOOK[i][fn]))
         if name.endswith('FillBoxWithBitmap'):
             args = [0 if screen else DC, x, y, width, height, BM]
         elif name.endswith('button_DrawContent'):
             args = [CONTROL, DC, 128, RECT]
         elif name.endswith('PutBoxMask'):
             args = [GC, x, y, width, height, SRC] + ([sw] if '_fb2_' in name else []) + [key]
         else:
             args = [GC, x, y, width, height, SRC] + ([sw] if '_fb2_' in name else [])
         before_pixels = r.read(PIX, 9600)
         before_shadow = r.read(SHADOW, 9600)
         source_bytes = r.read(SRC, sw * sh)
         value, events = g.run(LOOK[i][name], [v & 4294967295 for v in args])
         assert r.read(36808592, 20) == struct.pack('<5I', HEAP, HEAP + 40960, HEAP, HEAP + 40960 - 8, 0), 'temporary bitmap heap allocation not released'
         if not clipping and (mode == 0 or screen) and (clip == 0) and (cached != 2):
             ew, eh = (sw, sh) if name.endswith('FillBoxWithBitmap') and (width <= 0 or height <= 0) else (width, height)
             if x >= 0 and y >= 0 and (x + ew <= 160) and (y + eh <= 240):
                 expected = bytearray(before_pixels)
                 expected_shadow = bytearray(before_shadow)
                 scaled = (name.endswith('FillBoxWithBitmap') or name.endswith('button_DrawContent')) and (ew != sw or eh != sh)
                 for py in range(eh):
                     sy = py * (65536 // eh * sh) >> 16 if scaled else py
                     for px in range(ew):
                         sx = px * (65536 // ew * sw) >> 16 if scaled else px
                         color = source_bytes[sy * sw + sx]
                         masked = name.endswith('PutBoxMask') or name.endswith('FillBoxWithBitmap') or name.endswith('button_DrawContent')
                         if masked and key != 4294967295 and (color == key):
                             continue
                         at = (y + py) * 40 + (x + px) // 4
                         shift = (3 - (x + px & 3)) * 2
                         expected[at] = expected[at] & ~(3 << shift) | (color & 3) << shift
                         if shadow:
                             expected_shadow[at] = expected_shadow[at] & ~(3 << shift) | (color & 3) << shift
                 assert r.read(PIX, 9600) == expected and r.read(SHADOW, 9600) == expected_shadow, ('independent visible bitmap pixel mismatch', name, label, i)
         assert not events
         arena = bytearray(r.read(B, SIZE))
         for at, fn in FNS.items():
             assert int.from_bytes(r.read(at, 4), 'little') == LOOK[i][fn]
             put(arena, at - B, [LOOK[0][fn]])
         state = bytes(r.normalize(ROW, r.read(ROW, 140)))
         dma = bytes(r.normalize(DMA, r.read(DMA, 16)))
         results.append({'return': value, 'arena': arena.hex(), 'row_state': state.hex(), 'DMA': dma.hex(), 'heap_global': r.read(36808592, 20).hex(), 'sem4': r.read(cb, 12).hex(), 'screenDC': r.read(SCREEN, 212).hex()})
     if results[1:] != [results[0]] * 2:
         diff = {k: [[j for j, (a, b) in enumerate(zip(bytes.fromhex(results[0][k]), bytes.fromhex(row[k]))) if a != b][:40] for row in results[1:]] for k in ['arena', 'row_state', 'DMA', 'heap_global', 'sem4', 'screenDC']}
         (OUT / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'size': [width, height], 'source_size': [sw, sh], 'xy': [x, y], 'key': key, 'diff': diff, 'return': [r['return'] for r in results]}, indent=2))
         raise AssertionError((name, label, diff))
     counts[name] += 1
     records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
     if len(records) % 25 == 0:
         print('PASS pixels', len(records), flush=True)

 for prefix in ['native_gui_fb2_PutBox', 'native_gui_gal_PutBox']:
     for masked in [False, True]:
         for width in [4, 8, 28]:
             for x in [0, 4]:
                 for height in [1, 3]:
                     for key in [0, 2, 4294967295] if masked else [4294967295]:
                         for shadow in [0, 1]:
                             case(prefix + ('Mask' if masked else ''), width, height, x, 4, key, shadow, label=f'{prefix}-{masked}-{width}-{height}-{x}-{key}-{shadow}')

 for mask in [False, True]:
     for x, y, w, h in [(-4, 4, 12, 4), (4, -2, 12, 6), (12, 4, 28, 4), (4, 12, 28, 8)]:
         for shadow in [0, 1]:
             case('native_gui_gal_PutBox' + ('Mask' if mask else ''), w, h, x, y, 1 if mask else 4294967295, shadow, True, label=f'clipped-{mask}-{x}-{y}-{w}-{h}-{shadow}')

 for mode in [0, 1]:
     for cached in [0, 1]:
         for clip in [0, 1, 2]:
             for sw, sh, w, h in [(28, 3, 0, 0), (7, 3, 28, 6)]:
                 for key in [4294967295, 0, 2]:
                     case('native_gui_FillBoxWithBitmap', w, h, 4, 4, key, mode, source_width=sw, source_height=sh, mode=mode, cached=cached, clip=clip, label=f'fill-{mode}-{cached}-{clip}-{sw}-{w}-{key}')

 for key in [4294967295, 0, 2]:
     for shadow in [0, 1]:
         case('native_gui_button_DrawContent', 28, 6, 4, 4, key, shadow, source_width=7, source_height=3, label=f'button-{key}-{shadow}')

 for key in [4294967295, 1]:
     for step in range(3):
         case('native_gui_FillBoxWithBitmap', 28, 6, 4, 4, key, 0, source_width=7, source_height=3, sequence=step > 0, label=f'repeat-{key}-{step}')

 for mode in [0, 1]:
     for key in [4294967295, 1]:
         case('native_gui_FillBoxWithBitmap', 28, 3, 4, 4, key, mode, source_width=28, source_height=3, mode=mode, screen=True, label=f'screen-hdc0-{mode}-{key}')

 case('native_gui_FillBoxWithBitmap', 28, 6, 4, 4, 4294967295, 0, source_width=7, source_height=3, cached=2, label='cached-hidden-no-draw')

 case('native_gui_FillBoxWithBitmap', 56, 0, 4, 4, 4294967295, 0, source_width=7, source_height=3, label='one-zero-defaults-both-dimensions')
 return {'result':'PASS','cases':records,'per_function':dict(counts),'input_domain_observations':[],'independent_visible_pixel_model':True,'heap_empty_after_every_call':True}
