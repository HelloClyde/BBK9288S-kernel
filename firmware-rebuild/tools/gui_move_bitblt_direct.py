"""Valid-buffer actual pixel-copy scenarios, factory and two caller placements.
The full ROW_STATE and DMA registers are compared after exact packed72 pointer
identity validation. Inactive native packed guard differences are retained
as separate deterministic-C observations, never counted as equality records.
"""
from pathlib import Path
import collections,random,struct,hashlib,json
from test_c_recovery import STACK
A=0x2740000;B=A+0x200;SRC=A+0x1000;DST=A+0x3000;SHADOW=A+0x5000;BUF=A+0x7000;HEAP=A+0x10000;HIGH=HEAP+0x4000
def words(*v):
    return struct.pack('<' + 'I' * len(v), *(x & 4294967295 for x in v))
def exercise(guests,lookup,out):
 G=guests;LOOK=lookup;OUT=Path(out);OUT.mkdir(parents=True,exist_ok=True)
 rng=random.Random(1045);initial=bytes(rng.getrandbits(8)for _ in range(0x8000))
 records=[];observations=[];counts=collections.Counter()
 def gc(pixels, index, clip=0):
     b = bytearray(168)
     struct.pack_into('<8i', b, 0, 160, 80, 160, 80, 1, 2, 40, 3200)
     struct.pack_into('<6i', b, 40, clip, 2, 2, 150, 70, 4)
     struct.pack_into('<I', b, 68, pixels)
     struct.pack_into('<I', b, 140, LOOK[index]['native_gui_fb2_Blit'])
     struct.pack_into('<I', b, 156, LOOK[index]['native_gui_fb2_CopyBox'])
     return b
 def case(name, args, label, clip=0, shadow=0, mode=0, origin=(0, 0), split=False):
     results = []
     for i, g in enumerate(G):
         r = g.remote
         for at, data in [(A, initial), (A, gc(SRC, i, clip)), (B, gc(DST, i, clip)), (36254444, words(shadow)), (36077724, words(SHADOW)), (37226196, words(160)), (36255596, bytes(140)), (36808592, words(HEAP, HIGH, HEAP, HIGH - 8, 0)), (36078200, words(0)), (HEAP, bytes(16384)), (STACK - 4096, bytes(8192)),(0x48230,bytes(16))]:
             r.write(at, data)
         if name == 'native_gui_BitBlt':

             def dc(gc_addr):
                 b = bytearray(212)
                 struct.pack_into('<5I', b, 0, 0, 129, 0, 0, gc_addr)
                 struct.pack_into('<2i', b, 64, *origin)
                 struct.pack_into('<9i', b, 112, mode, 2, 3, 2, 3, 0, 0, 1, 1)
                 struct.pack_into('<I', b, 192, A + 1792)
                 return b
             r.write(A + 1280, dc(A))
             r.write(A + 1536, dc(B))
             r.write(36252168, dc(B))
             if split:
                 r.write(A + 1792, words(0, 0, 60, 80, A + 1824))
                 r.write(A + 1824, words(80, 0, 160, 80, 0))
             else:
                 r.write(A + 1792, words(0, 0, 160, 80, 0))
             gal = bytearray(152)
             for offset, key in [(68, 'native_gui_gal_SetClipping'), (144, 'native_gui_gal_CopyBox'), (148, 'native_gui_gal_CrossBlit')]:
                 struct.pack_into('<I', gal, offset, LOOK[i][key])
             r.write(A + 2048, gal)
             r.write(36251068, words(A + 2048))

         def wait(r, v):
             return (0, {'op': 'wait', 'args': list(v[6:8])})

         def signal(r, v):
             return (0, {'op': 'signal', 'args': [v[6]]})
         value, events = g.run(LOOK[i][name], [x & 4294967295 for x in args], handlers={LOOK[i]['native_ros_twai_sem']: wait, LOOK[i]['native_ros_sig_sem']: signal})
         assert struct.unpack('<5I',r.read(0x231a790,20))==(HEAP,HIGH,HEAP,HIGH-8,0),'software copy temporary allocation was not fully reclaimed'
         results.append(dict(value=value, events=events, source=r.read(SRC, 3200).hex(), destination=r.read(DST, 3200).hex(), shadow=r.read(SHADOW, 3200).hex(), buffer=r.read(BUF, 512).hex(), heap_globals=r.read(36808592, 20).hex(), heap_data=r.read(HEAP, 1024).hex(), heap_table=r.read(HIGH - 64, 64).hex(),row_state=bytes(r.normalize(0x229376c,r.read(0x229376c,140))).hex(),DMA=bytes(r.normalize(0x48230,r.read(0x48230,16))).hex()))
     if results[1:] != [results[0]] * 2:
         states=[bytes.fromhex(row['row_state'])for row in results]
         last=struct.unpack_from('<i',states[0],16)[0];length=struct.unpack_from('<i',states[0],40)[0]
         differences=[{'guest':i,'offset':j,'native':x,'C':y}for i in [1,2]for j,(x,y)in enumerate(zip(states[0],states[i]))if x!=y]
         dead=set(range(56+last+1,56+length+1))
         allowed=0<=last<length<64 and differences and all(row['offset']in dead for row in differences)
         other_equal=all({k:v for k,v in row.items()if k!='row_state'}=={k:v for k,v in results[0].items()if k!='row_state'}for row in results[1:])
         if not allowed or not other_equal:
             (OUT/'first-difference.json').write_text(json.dumps(dict(name=name,args=args,label=label,results=results),indent=2));raise AssertionError((name,label))
         observations.append(dict(function=name,label=label,kind='deterministic-zero-packed-guard',normal_reachable=True,differences=differences,results=results))
         return
     records.append(dict(function=name, label=label, digest=hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()))
     counts[name] += 1
     if len(records) % 50 == 0:
         print('PASS', len(records), flush=True)
 for phase in [0, 2, 4, 6]:
     for width in [0, 1, 2, 3, 4, 7, 16, 31, 32, 63]:
         case('native_gui_packed2_UnpackRow', [SRC, phase, BUF, width], f'unpack-{phase}-{width}')
 for x in [0, 1, 2, 3, 4, 13]:
     for w in [0, 1, 4, 7, 24, 28, 60]:
         case('native_gui_packed2_GetRow', [SRC, x, 3, w, BUF], f'getrow-{x}-{w}')
 for name in ['native_gui_packed2_GetBox', 'native_gui_packed2_PutBox']:
     for x in [0, 1, 3, 4]:
         for w in [4, 8, 24, 28, 60]:
             case(name, [SRC, x, 4, w, 3, BUF, w], f'box-{x}-{w}')
 for name in ['native_gui_fb2_CopyBox', 'native_gui_fb2_Blit']:
     for x in [0, 1, 3, 8]:
         for w in [4, 8, 24, 28, 60]:
             for shadow in [0, 1]:
                 args = [A, x, 3, w, 3, x + 4, 4] if name.endswith('CopyBox') else [B, x + 4, 4, w, 3, A, x, 3]
                 case(name, args, f'fb-{x}-{w}-{shadow}', shadow=shadow)
 for name in ['native_gui_gal_CopyBox', 'native_gui_gal_CrossBlit']:
     for clip in [0, 1]:
         for sx, sy, w, h, dx, dy in [(0, 0, 8, 3, 4, 4), (3, 2, 28, 5, 8, 3), (12, 3, 24, 4, 4, 3), (150, 4, 20, 3, 130, 5), (-4, 4, 12, 3, 4, 5), (4, 4, 12, 3, -4, 5), (4, 4, 12, 3, 4, -1), (4, 4, 0, 3, 4, 5), (4, 4, 8, 0, 4, 5)]:
             args = [A, sx, sy, w, h, dx, dy] if name.endswith('CopyBox') else [A, sx, sy, w, h, B, dx, dy]
             case(name, args, f'gal-{clip}-{sx}-{sy}-{w}-{h}-{dx}-{dy}', clip)
 for src in [0, A + 1280]:
     for dst in [0, A + 1280, A + 1536]:
         for mode in [0, 1]:
             for origin in [(0, 0), (3, 2)]:
                 for split in [False, True]:
                     for sx, sy, w, h, dx, dy in [(0, 0, 8, 3, 4, 4), (3, 2, 28, 5, 8, 3), (12, 3, 24, 4, 4, 3), (148, 4, 20, 3, 130, 5), (-4, 4, 12, 3, 4, 5), (4, 4, 12, 3, -4, 5), (4, 4, 12, 3, 4, -1), (4, 4, 0, 3, 4, 5), (4, 4, 8, 0, 4, 5)]:
                         case('native_gui_BitBlt', [src, sx, sy, w, h, dst, dx, dy, 305419896], f'bitblt-{src:x}-{dst:x}-{mode}-{origin}-{split}-{sx}-{sy}-{w}-{h}-{dx}-{dy}', mode=mode, origin=origin, split=split)
 return {'result':'PASS','cases':records,'per_function':dict(counts),'input_domain_observations':observations}
