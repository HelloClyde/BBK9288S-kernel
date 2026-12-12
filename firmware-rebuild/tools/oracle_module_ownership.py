"""Versioned module ownership for three distinct, stopped QEMU processes.

Only virtual address overlap between different VMs is admitted. This module
does not enlarge the firmware code window, move the heap, permit collisions
within a VM, or prove a silicon memory map / task stack budget.
"""
from pathlib import Path
from dataclasses import dataclass
import hashlib, json, weakref

POLICY = 'separate-qemu-module-ownership-v2'
START = 0x2396000
STATIC_END = 0x2395978
LIMIT = 0x2400000
PAGE = 0x1000
_OWNERS = weakref.WeakKeyDictionary()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def transport(guest):
    current = getattr(guest, 'remote', None)
    if current is None:
        raise ValueError('actual RSP transport is required for live ownership')
    seen = set()
    while getattr(current, 'remote', None) is not None:
        if id(current) in seen:
            raise ValueError('cyclic remote wrapper')
        seen.add(id(current))
        current = current.remote
    return current


def extent(module, forbidden=()):
    """Static per-VM bounds only; not authorization to load or run code."""
    size = module['bytes']
    if type(size) is not int or size <= 0:
        raise ValueError('invalid actual module byte count')
    base = int(module['address'], 16)
    end = base + size
    if base % PAGE or not STATIC_END < START <= base < end < LIMIT:
        raise ValueError('module crosses original static/code/heap bounds')
    for at, count in tuple(forbidden) + ((0x2400000, 0x400000),):
        if type(at) is not int or type(count) is not int or count <= 0:
            raise ValueError('invalid caller fixture range')
        if base < at + count and at < end:
            raise ValueError('module intersects caller fixture/application/heap range')
    return base, end


def choose_isolated_moved_address(primary):
    """Choose a different link base; actual guest ownership is still required."""
    base, end = extent(primary)
    if base != START:
        raise ValueError('primary module must use the product link base')
    moved = START + PAGE
    if moved + (end - base) >= LIMIT:
        raise ValueError('a relocated module does not fit its own original code window')
    return moved


def static_plan(primary, moved):
    p, pe = extent(primary)
    q, qe = extent(moved)
    if p != START or q == p:
        raise ValueError('primary and moved require distinct actual link bases')
    if primary['profile_sha256'] != moved['profile_sha256']:
        raise ValueError('module profiles differ')
    return {'policy': POLICY, 'result': 'STATIC_PER_VM_EXTENTS_ONLY',
            'primary_start': hex(p), 'primary_end': hex(pe),
            'moved_start': hex(q), 'moved_end': hex(qe),
            'original_heap_start': hex(LIMIT),
            'primary_bytes_before_heap': LIMIT - pe,
            'moved_bytes_before_heap': LIMIT - qe,
            'virtual_extents_overlap': p < qe and q < pe,
            'runtime_ownership_verified': False,
            'physical_memory_or_stack_acceptance': False}


def _topology(guest, image, qemu):
    process = guest.process
    if type(process.pid) is not int or process.poll() is not None:
        raise ValueError('QEMU process is not live')
    args = process.args
    if not isinstance(args, (list, tuple)):
        raise ValueError('uninspectable QEMU process arguments')
    if Path(args[0]).resolve() != qemu.resolve():
        raise ValueError('guest uses another QEMU executable')
    for flag in ('-kernel', '-gdb', '-M'):
        if args.count(flag) != 1:
            raise ValueError('ambiguous QEMU process arguments: ' + flag)
    if args[args.index('-M') + 1] != 'bbk9288s':
        raise ValueError('guest uses another machine')
    if Path(args[args.index('-kernel') + 1]).resolve() != image.resolve():
        raise ValueError('guest process loaded another kernel image')
    remote = transport(guest)
    peer = remote.sock.getpeername()
    local = remote.sock.getsockname()
    if args[args.index('-gdb') + 1] != 'tcp:' + str(peer[0]) + ':' + str(peer[1]):
        raise ValueError('RSP socket is not the declared guest transport')
    if peer[0] != '127.0.0.1' or local[0] != '127.0.0.1':
        raise ValueError('oracle transport must be local')
    return {'PID': process.pid, 'RSP_peer': list(peer), 'RSP_local': list(local),
            'actual_kernel_path': str(image.resolve()),
            'QEMU_path': str(qemu.resolve())}


def _expected_namespace(spec, module):
    from oracle_provider_aliases import (original_provider_symbols,
        selected_C_provider_symbols, expand_provider_aliases)
    if module is None:
        table = original_provider_symbols(spec)
    else:
        table = selected_C_provider_symbols(spec, {**module['symbols'],
            **module.get('CPU_labels', {}), **module.get('C_support', {})})
    return expand_provider_aliases(spec, table)


@dataclass(frozen=True)
class _Owner:
    group: object
    index: int
    topology_sha256: str
    module_sha256: str
    namespace_sha256: str
    image_sha256: str
    qemu_sha256: str
    profile_sha256: str
    kernel_path: str
    qemu_path: str


class IsolatedModuleGuests:
    """Check topology + loaded images before the only moved-module write.

    No records enter the registry until every readback has passed. Inputs are
    copied, so mutations to caller metadata never change an accepted identity.
    Call close() before disposing the guests, including on failure.
    """
    def __init__(self, guests, images, modules, lookup, spec, profile_sha256,
                 binaries, qemu, *, forbidden=()):
        if not all(len(x) == 3 for x in (guests, images, modules, lookup, binaries)):
            raise ValueError('exactly three guest identities required')
        if modules[0] is not None or binaries[0] is not None:
            raise ValueError('factory guest cannot declare a C module')
        if modules[1] is None or modules[2] is None:
            raise ValueError('linked and moved modules are required')
        self.plan = static_plan(modules[1], modules[2])
        self.guests = tuple(guests)
        self.images = tuple(Path(p).resolve() for p in images)
        self.qemu = Path(qemu).resolve()
        self.modules = json.loads(json.dumps(modules))
        self.lookup = json.loads(json.dumps(lookup))
        self.profile_sha256 = profile_sha256
        self.token = object()
        self.closed = False
        self.rows = []
        self.raw = [None]
        self.bodies = []
        self._topologies = []
        self._registered = False
        qemu_sha = digest(self.qemu.read_bytes())
        for i, (g, image, module, table, binary) in enumerate(zip(
                guests, self.images, modules, lookup, binaries)):
            topology = _topology(g, image, self.qemu)
            self._topologies.append(topology)
            raw_image = image.read_bytes()
            if len(raw_image) <= 64:
                raise ValueError('invalid loaded kernel file')
            body = raw_image[64:]
            if g.remote.read(0x2000000, len(body)) != body:
                raise ValueError('actual complete loaded kernel body differs from file')
            self.bodies.append(body)
            if table != _expected_namespace(spec, module):
                raise ValueError('guest provider namespace does not match its exact module')
            if i:
                base, end = extent(module, forbidden)
                if module['profile_sha256'] != profile_sha256:
                    raise ValueError('module profile is stale or foreign')
                raw = Path(binary).read_bytes()
                if len(raw) != module['bytes'] or digest(raw) != module['sha256']:
                    raise ValueError('actual linker binary differs from module metadata')
                for name in ('symbols', 'C_bodies', 'CPU_labels', 'C_support'):
                    if any(not base <= int(at, 16) < end for at in module.get(name, {}).values()):
                        raise ValueError('module symbol outside own loaded code extent')
                if i == 1:
                    offset = base - 0x2000000
                    if body[offset:offset + len(raw)] != raw:
                        raise ValueError('primary module is absent from the loaded candidate image')
                elif base < 0x2000000 + len(body):
                    raise ValueError('moved write would overwrite its VM original image')
                self.raw.append(raw)
            elif digest(raw_image) != spec['source_sha256']:
                raise ValueError('factory image does not match the fixed original input')
            self.rows.append({**topology, 'implementation': i,
                'kernel_sha256': digest(raw_image), 'loaded_kernel_body_sha256': digest(body),
                'loaded_kernel_body_bytes': len(body), 'QEMU_sha256': qemu_sha,
                'module_fingerprint': fingerprint(module),
                'module_sha256': None if module is None else module['sha256'],
                'namespace_sha256': fingerprint(table), 'profile_sha256': profile_sha256})
        if (len({r['PID'] for r in self.rows}) != 3
                or len({tuple(r['RSP_peer']) for r in self.rows}) != 3
                or len({id(transport(g)) for g in guests}) != 3):
            raise ValueError('three distinct actual QEMU processes and transports required')
        if any(transport(g) in _OWNERS for g in guests):
            raise ValueError('guest already belongs to another oracle group')
        # Everything above is read-only. Do not load before the whole topology
        # and all complete initial images / symbolic namespaces have passed.
        moved_base = int(modules[2]['address'], 16)
        guests[2].remote.write(moved_base, self.raw[2])
        for i, (g, module, body) in enumerate(zip(guests, modules, self.bodies)):
            if g.remote.read(0x2000000, len(body)) != body:
                raise ValueError('moved load changed a kernel image in this or another VM')
            if i and g.remote.read(int(module['address'], 16), module['bytes']) != self.raw[i]:
                raise ValueError('actual loaded C module readback differs')
        # Pin the accepted raw keys once. Cleanup must not depend on wrappers
        # whose mutation may be the very reason verification is failing.
        self._registered_transports = tuple(transport(g) for g in guests)
        for i, raw_transport in enumerate(self._registered_transports):
            row = self.rows[i]
            _OWNERS[raw_transport] = _Owner(self.token, i, fingerprint(self._topologies[i]),
                fingerprint(modules[i]), fingerprint(lookup[i]), row['kernel_sha256'],
                qemu_sha, profile_sha256, str(self.images[i]), str(self.qemu))
        self._registered = True

    def verify(self, lookup=None):
        if self.closed or not self._registered:
            raise ValueError('guest group is not active')
        tables = self.lookup if lookup is None else lookup
        rows = []
        for i, g in enumerate(self.guests):
            owner = _require(g, self.modules[i], tables[i])
            if owner.group is not self.token or owner.index != i:
                raise ValueError('guest implementation order changed')
            topology = _topology(g, self.images[i], self.qemu)
            if fingerprint(topology) != owner.topology_sha256:
                raise ValueError('actual process/transport identity changed')
            # Mutable native RAM belongs to each exercise; only code is checked
            # here. The existing scoped RAM/MMIO/reg leases remain mandatory.
            if i and digest(g.remote.read(int(self.modules[i]['address'], 16),
                    self.modules[i]['bytes'])) != self.modules[i]['sha256']:
                raise ValueError('registered guest C code changed')
            rows.append(dict(self.rows[i]))
        return {'policy': POLICY, 'result': 'PASS_LIVE_MODULE_OWNERSHIP',
                'processes': rows, 'placement': self.plan,
                'runtime_ownership_verified': True,
                'physical_memory_or_stack_acceptance': False}

    def close(self):
        if self.closed:
            return
        # Invalidate lifetime first; never inspect mutable guest.remote here.
        self.closed = True
        for raw in self._registered_transports:
            owner = _OWNERS.get(raw)
            if owner is not None and owner.group is self.token:
                del _OWNERS[raw]


def _require(guest, module, lookup=None):
    owner = _OWNERS.get(transport(guest))
    if owner is None or getattr(guest, 'process', None) is None or guest.process.poll() is not None:
        raise ValueError('module is not owned by this live QEMU guest')
    if owner.module_sha256 != fingerprint(module):
        raise ValueError('foreign or mutated module metadata')
    if lookup is not None and owner.namespace_sha256 != fingerprint(lookup):
        raise ValueError('foreign or mutated provider namespace')
    topology = _topology(guest, Path(owner.kernel_path), Path(owner.qemu_path))
    if fingerprint(topology) != owner.topology_sha256:
        raise ValueError('registered process or RSP transport identity changed')
    return owner


def validate_live_module_pair(guests, modules, lookup=None):
    """Legacy disjoint fixtures retain their old check; overlap needs ownership.

    The v2 front door registers all guests before running either placement.
    Older standalone runners may continue using disjoint, strict v1 layouts.
    """
    if len(guests) != 2 or len(modules) != 2:
        raise ValueError('a module pair is required')
    a, ae = extent(modules[0]); b, be = extent(modules[1])
    if ae <= b or be <= a:
        from oracle_module_placement import validate_moved_module_extents
        return validate_moved_module_extents(*modules)
    static_plan(*modules)
    owners = [_require(g, m, None if lookup is None else lookup[i])
              for i, (g, m) in enumerate(zip(guests, modules))]
    if (owners[0].group is not owners[1].group or [o.index for o in owners] != [1, 2]
            or guests[0].process.pid == guests[1].process.pid
            or transport(guests[0]) is transport(guests[1])):
        raise ValueError('overlap requires linked/moved modules in distinct VMs of one group')
    for g, m in zip(guests, modules):
        if digest(g.remote.read(int(m['address'], 16), m['bytes'])) != m['sha256']:
            raise ValueError('actual module bytes changed after registration')
    return {'policy': POLICY, 'result': 'PASS_LIVE_PAIR_OWNERSHIP',
            'actual_distinct_QEMU_PIDs': [g.process.pid for g in guests],
            'virtual_extents_overlap': True, 'runtime_ownership_verified': True,
            'physical_memory_or_stack_acceptance': False}


def verify_recorded_ownership(path, primary, moved, profile_sha256, kernel_sha256):
    """Offline artifact provenance only. This never registers or admits a VM."""
    path = Path(path).resolve()
    receipt = json.loads(path.read_text(encoding='utf8'))
    if (receipt.get('policy') != POLICY
            or receipt.get('result') != 'PASS_LIVE_MODULE_OWNERSHIP'
            or receipt.get('verification_stage') != 'after-exercise'
            or receipt.get('runtime_ownership_verified') is not True):
        raise ValueError('no completed actual ownership verification receipt')
    rows = receipt.get('processes', [])
    if len(rows) != 3 or [r.get('implementation') for r in rows] != [0, 1, 2]:
        raise ValueError('recorded implementation identities differ')
    if (len({r['PID'] for r in rows}) != 3
            or len({tuple(r['RSP_peer']) for r in rows}) != 3):
        raise ValueError('recorded guests are not distinct processes/transports')
    for row, module in zip(rows, (None, primary, moved)):
        if (row['module_fingerprint'] != fingerprint(module)
                or row['module_sha256'] != (None if module is None else module['sha256'])
                or row['profile_sha256'] != profile_sha256):
            raise ValueError('recorded module/profile identity is stale or foreign')
    if rows[1]['kernel_sha256'] != kernel_sha256 or rows[0]['kernel_sha256'] != rows[2]['kernel_sha256']:
        raise ValueError('recorded candidate/original image identity differs')
    if receipt.get('placement') != static_plan(primary, moved):
        raise ValueError('recorded per-VM placement differs')
    # A code identity readback alone is not an exercise acceptance. Require a
    # separate successful actual front-door proof for these same image inputs.
    proofs = []
    for name in ('system-C-differential-validation.json',
                 'runtime-service-family-validation.json',
                 'GUI-service-family-validation.json'):
        candidate = path.parent / name
        if not candidate.is_file():
            continue
        value = json.loads(candidate.read_text(encoding='utf8'))
        if (value.get('result') == 'PASS' and value.get('C_kernel_sha256') == kernel_sha256
                and value.get('profile_sha256') == profile_sha256):
            proofs.append({'path': str(candidate), 'sha256': digest(candidate.read_bytes())})
    if not proofs:
        raise ValueError('no successful actual exercise proof for recorded code identity')
    return {'policy': POLICY, 'receipt': str(path), 'receipt_sha256': digest(path.read_bytes()),
            'exercise_proofs': proofs, 'offline_evidence_only': True,
            'authorizes_live_execution': False}
