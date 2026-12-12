"""Frozen normal scale/GAL-byte cases; caller supplies guests and namespace."""
from pathlib import Path
import json,struct,hashlib,collections
BASE=0x2740000

def exercise(guests,lookup,out):
 LOOK=lookup;OUT=Path(out);OUT.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()

 def case(name, bits, sw=0, sh=0, dw=0, dh=0):
     raw = bytearray((j * 37 + bits + sw & 255 for j in range(32768)))
     struct.pack_into('<8i', raw, 0, 160, 240, 160, 240, 1, bits, 40, 9600)
     expected = bytearray(raw)
     args = [BASE]
     if name.endswith('BytesPerPixel'):
         ret = (bits + 7) // 8
     else:
         args += [sw, sh, BASE + 4096, dw, dh, BASE + 16384]
         ret = 0
         bytespp = (bits + 7) // 8
         if dw and dh:
             dx = 65536 // dw * sw
             dy = 65536 // dh * sh
             for y in range(dh):
                 for x in range(dw):
                     origin = 4096 + ((y * dy >> 16) * sw + (x * dx >> 16)) * bytespp
                     dest = 16384 + (y * dw + x) * bytespp
                     expected[dest:dest + bytespp] = raw[origin:origin + bytespp]
     results = []
     for i, g in enumerate(guests):
         g.remote.write(BASE, raw)
         value, events = g.run(LOOK[i][name], args)
         actual = g.remote.read(BASE, len(raw))
         assert value == ret and (not events), (name, bits, sw, sh, dw, dh, i, value)
         results.append(actual)
     assert results[0] == expected, (name, bits, sw, sh, dw, dh, 'native expected pixel mismatch')
     if results[1:] != [results[0]] * 2:
         (OUT / 'first-difference.json').write_text(json.dumps({'function': name, 'bits': bits, 'size': [sw, sh, dw, dh], 'changed': [[j for j, (a, b) in enumerate(zip(results[0], row)) if a != b][:20] for row in results[1:]]}, indent=2))
         raise AssertionError((name, bits, sw, sh, dw, dh))
     records.append({'function': name, 'label': f'{bits}-{sw}-{sh}-{dw}-{dh}', 'digest': hashlib.sha256(results[0] + struct.pack('<I', ret)).hexdigest()})
     counts[name] += 1
     if len(records) % 100 == 0:
         print('PASS', len(records), flush=True)

 for bits in [1, 2, 4, 8, 16, 24, 32]:
     case('native_gui_gal_BytesPerPixel', bits)

 for bits in [8, 16, 24, 32]:
     for sw in [1, 2, 3, 7, 8, 9, 16]:
         for sh in [1, 2, 3]:
             for dw, dh in [(0, 1), (1, 0), (1, 1), (3, 4), (8, 6), (24, 6)]:
                 for name in ['native_gui_bitmap_Scale', 'native_gui_gal_ScaleBox']:
                     case(name, bits, sw, sh, dw, dh)
 return {'result':'PASS','cases':records,'per_function':dict(counts),'input_domain_observations':[],'normal_independent_nearest_model':True}
