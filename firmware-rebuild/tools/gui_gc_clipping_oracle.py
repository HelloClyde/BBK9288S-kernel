"""Unchanged frozen GAL12 exercise; caller owns guests/modules. No private loaders."""
from pathlib import Path
import collections, hashlib, json, random, struct
BASE = 41156608
SIZE = 8192
GC = BASE + 256
OUT = BASE + 1280

def word(v):
    return struct.pack('<I', v & 4294967295)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def exercise(guests, lookup, out):
    rng = random.Random(2458435871)
    records = []
    counts = collections.Counter()

    def one(short, values, clip=1, bounds=(2, 3, 120, 40), dimensions=(160, 48), pointers=None, label=''):
        name = 'native_gui_gc_' + short
        arena = bytearray((rng.getrandbits(8) for _ in range(SIZE)))
        struct.pack_into('<18I', arena, GC - BASE, dimensions[0] & 4294967295, dimensions[1] & 4294967295, 160, 48, 1, 2, 40, 1920, 3, 0, clip, *(v & 4294967295 for v in bounds), 4, 5, BASE + 4096)
        if pointers is None:
            pointers = [OUT + 4 * i for i in range(len(values))]
        for pointer, value in zip(pointers, values):
            struct.pack_into('<I', arena, pointer - BASE, value & 4294967295)
        results = []
        for i, g in enumerate(guests):
            g.remote.write(BASE, arena)
            ret, events = g.run(lookup[i][name], [GC, *pointers])
            results.append({'return': ret, 'events': events, 'arena': g.remote.read(BASE, SIZE).hex()})
        if not results[0] == results[1] == results[2]:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'values': values, 'clip': clip, 'bounds': bounds, 'dimensions': dimensions, 'pointers': list(map(hex, pointers)), 'results': results}, indent=2) + '\n')
            raise AssertionError(name + ' ' + label)
        counts[name] += 1
        records.append({'function': name, 'label': label, 'digest': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 500 == 0:
            print('Clipped policy strict three-way PASS', len(records), flush=True)
    edge = [-2147483648, -161, -3, -1, 0, 1, 2, 3, 39, 40, 41, 119, 120, 121, 159, 160, 161, 2147483647]
    for short in ['ClipHLine', 'ClipVLine', 'ClipBox']:
        arity = 4 if short == 'ClipBox' else 3
        for clip in [0, 1, 2147483648]:
            for i in range(200):
                values = [rng.choice(edge) if i < 120 else rng.randrange(-8, 170) for _ in range(arity)]
                bounds = rng.choice([(2, 3, 120, 40), (0, 0, 159, 47), (5, 8, 3, 2), (-4, -5, 7, 9)])
                one(short, values, clip, bounds, label=f'ordinary-{clip:x}-{i}')
        aliases = [OUT, OUT + 4, GC, GC + 4, GC + 40, GC + 44, GC + 48, GC + 52, GC + 56]
        for i in range(400):
            pointers = [rng.choice(aliases) for _ in range(arity)]
            if i < len(aliases):
                pointers = [aliases[i]] * arity
            values = [rng.choice(edge) if i < 100 else rng.randrange(-4, 170) for _ in range(arity)]
            one(short, values, clip=i % 3 and 1 or 0, pointers=pointers, label=f'ordered-output-alias-{i}')
    return {'cases': records, 'case_count': len(records), 'per_function': dict(counts)}
