# SPDX-License-Identifier: Apache-2.0
"""Offline stack increments for the 17 installed normal hardware vectors.

Inputs match linked_stack.py. Check the real ELF against the kernel, follow
normal calls and both NAND families, and verify PSR writes separately from
CPU frame creation. Count only the interrupted stack up to return, a new
task's SP, callback entry or the dispatcher's empty-ready idle loop. The ROS
IRQ save bank has its own SP. A transfer to an application callback is not
a normal C call. Neither its body nor arbitrary re-entry is bounded here.
"""
import argparse
import io
import json
import gzip
import re
import struct
from collections import Counter
from pathlib import Path
from elftools.elf.elffile import ELFFile

import linked_stack as stack
import usb_endpoint_stack as usb
import ros_stack_bounds as ros
import audit_c_stack as cpu
from native_flow import Image
from storage_check import nand_psr_path

BASE = stack.BASE
require = ros.require
R = 'native_ros_'
REGISTRY = {R + n: BASE + 0xaec + 4*i
            for i, n in enumerate(('def_cyc', 'act_cyc', 'def_alm', 'ret_tmr'))}
VECTOR_KEYS = ('ROM_interrupt_vector_slots', 'ROM_input_interrupt_vector_slots',
               'ROM_uart_interrupt_vector_slots', 'ROM_timer_interrupt_vector_slots')
ROS_IRQ = {19, 38, 42, 46, 53, 57, 58}
PLAIN_IRQ = {20, 25, 30, 50, 56, 65, 68, 69, 70, 90}
GATES = {
    'native_ros_ent_int_body':
        '46c078c60a6ca4241460a43446c078c61a6cab244b74ab344006',
    'native_ros_schedule_gate_body':
        '46c078c61a6ca42474700468071846c078c62a6cab241b74ab344006',
}


def direct_producers(body, ops, rows, addrs):
    """Reject internal direct branches and fixed SDK-slot loads to registrars.

    Skip the low-VMA IRAM overlays. These are outside this ROM-vector audit.
    Table-base arithmetic and addresses computed at run time remain open.
    """
    heads = {addrs[k]:k for k in REGISTRY}
    literals = set(heads) | set(REGISTRY.values())
    found = set()
    named = 0
    decoded = 0
    for key, row in rows.items():
        start = int(key,0)
        if start < BASE:
            continue
        end = start+row['bytes']
        image = Image(body, BASE, start, end, ops)
        named += 1
        pc = start
        while pc < end:
            inst = image.decode(pc)
            if inst.relative and inst.target in heads:
                require(inst.base != 'call' and start <= inst.target < end,
                        ('internal timer entry target', row['name'], hex(pc), heads[inst.target]))
            if len(inst.ext) == 2 and inst.word & 0xfc00 == 0x6c00:
                value = usb.fs.immediate(inst)
                if value in literals:
                    found.add((row['name'],hex(pc),hex(value)))
            pc = inst.end
            decoded += 1
        require(pc == end, 'instruction alignment '+row['name'])
    require(not found, ('absolute timer entry load', sorted(found)))
    return dict(functions=named, instructions=decoded, literal_references=0,
                IRAM_covered=False, computed_targets_covered=False)


def fixed_topology(elf, body, spec, rows, ops):
    """Bind the hardware vectors, SDK entries, queue heads and all callers.

    Do not infer an installed timer callback merely from an exported API.
    Look for address escapes as well as calls. Conditional on named linked
    providers, no runtime writes to the table and well-formed ROS objects.
    """
    binary = ELFFile(io.BytesIO(elf.read_bytes()))
    table = binary.get_section_by_name('.symtab')
    text = binary.get_section(table['sh_link']).data()
    names = [(text[k:text.index(b'\0', k)].decode(), a, n, section)
             for k, a, n, info, other, section in struct.iter_unpack('<IIIBBH', table.data())]
    units = [r for group in VECTOR_KEYS for r in spec[group]]
    vectors = {(int(r['address'], 0)-BASE)//4: r['provider'] for r in units}
    require(set(vectors) == ROS_IRQ | PLAIN_IRQ and len(units) == 17, 'normal vector set')
    faults = {(int(q['address'], 0)-BASE)//4: q['provider']
              for q in spec['ROM_fault_vector_slots']}
    region = {0: 'native_system_ResetEntry', **faults, **vectors}
    require(len(faults) == 81 and len(region) == 99, 'fault, reset and normal vectors')
    words = struct.unpack_from('<128I', body)
    live = {i: rows[hex(v)]['name'] for i, v in enumerate(words)
            if v not in (0, 0xffffffff) and hex(v) in rows}
    require(live == region and sum(v not in (0, 0xffffffff) for v in words) == 99,
            'unknown or unregistered live vector')
    prefix = binary.get_section_by_name('.native_prefix')
    api = binary.get_section_by_name('.native_api_ros')
    require(prefix['sh_addr'] == BASE and prefix.data()[:512] == body[:512] and
            api['sh_addr'] == BASE+0xa7c and api['sh_size'] == 228 and
            api.data() == body[0xa7c:0xb60], 'vector or API payload')
    # Table providers are indexed from one. Four API slots, five record
    # bases and three queue pointers have distinct ownership requirements.
    ro = ('define_cyclic_root', 'activate_cyclic_root', 'define_alarm_root',
          'query_cyclic_root', 'query_alarm_root')
    ram = {'init_cyclic': (0x231a550, 288), 'init_alarm': (0x231a670, 288),
           'pending_callbacks': (0x2319e68, 8), 'callback_queue': (0x2319e60, 8),
           'current_callback': (0x2319dfc, 4)}
    objects = {R+n: v for n, v in ram.items()}
    objects.update({R+n: (0x2252414+4*i, 4) for i, n in enumerate(ro)})
    watched = set(objects) | set(REGISTRY) | {n+'_body' for n in REGISTRY}
    watched.update((R+'callback_insert', R+'callback_insert_body'))
    selected = [(n, a, size, s) for n, a, size, s in names if n in watched]
    require(Counter(n for n, *_ in selected) == Counter(sorted(watched)),
            'ambiguous callback object or entry')
    addrs = {}
    for n, a, size, s in selected:
        if n in objects:
            require((a, size) == objects[n], 'timer object '+n)
            if n[len(R):] in ram:
                require(binary.get_section(s)['sh_type'] == 'SHT_NOBITS' and
                        spec['fixed_RAM_objects'][n] == {'address': hex(a), 'bytes': size},
                        'RAM timer storage '+n)
        else:
            require(rows[hex(a)]['name'] == n and rows[hex(a)]['bytes'] == size,
                    'timer executable symbol '+n)
        addrs[n] = a
    origins = {v: n for n,v in addrs.items()}
    expected_slots = {BASE+4*i: n for i,n in vectors.items()}
    expected_slots.update({slot: n for n,slot in REGISTRY.items()})
    data_slots = {}
    for i, label in enumerate(ro):
        data_slots[addrs[R+label]] = R+('init_cyclic' if 'cyclic' in label else 'init_alarm')
    code_refs = []
    direct = Counter()
    absolute = Counter()
    raw_refs = Counter()
    for sec in binary.iter_sections():
        if sec['sh_type'] != 'SHT_RELA':
            continue
        require(binary.get_section(sec['sh_link']).name == '.symtab',
                'unknown symbol table')
        dest = binary.get_section(sec['sh_info'])
        reloc = {at: (info & 255, info >> 8, delta) for at,info,delta in
                 struct.iter_unpack('<IIi', sec.data())}
        require(len(reloc)*12 == sec['sh_size'], 'duplicate relocation offset')
        for at, (kind, idx, extra) in reloc.items():
            name, base, *_ = names[idx]
            if at in expected_slots or at in data_slots:
                owner = expected_slots.get(at, data_slots.get(at))
                adjustment = -36 if at in data_slots else 0
                require(kind == 2 and name == owner and extra == adjustment and
                        struct.unpack_from('<I', body, at-BASE)[0] == base+extra and
                        dest.name == ('.ros_roots' if adjustment else
                                      '.native_prefix' if at < BASE+512 else '.native_api_ros'),
                        ('table slot', hex(at), name))
                raw_refs[at] += 1
                continue
            if name not in watched and base+extra not in origins:
                continue
            require(name in watched and extra == 0 and base == addrs[name],
                    'unexpected callback address alias')
            require(kind in range(3, 6) or kind in range(7, 10), 'callback pointer escape '+name)
            first = 3 if kind < 6 else 7
            start = at - (kind-first)*2
            require(all(reloc.get(start+2*j) == (first+j, idx, 0) for j in range(3)),
                    'incomplete callback relocation '+name)
            if at != start:
                continue
            owner = dest.name
            require(owner.startswith(('.c_native_ros_', '.c_body_native_ros_')),
                    'unexpected timer consumer '+owner)
            caller = owner.split('native_ros_',1)[1] + ('_body' if owner.startswith('.c_body_') else '')
            # Verify the actual words independently of the symbolic name.
            a,b,c = struct.unpack_from('<HHH', body, at-BASE)
            require(a >> 13 == b >> 13 == 6, 'missing EXT pair')
            if first == 7:
                delta = base-(at+4)  # PC is the final CALL word after both EXT
                require(c & 0xff00 == 0x1c00 and
                        (a & 8191, b & 8191, c & 255) ==
                        ((delta >> 19) & 8191, (delta >> 9) & 8191, (delta >> 1) & 255),
                        'callback CALL bytes '+name)
                direct[caller, name[len(R):]] += 1
            else:
                value = (((a & 8191) << 19) | ((b & 8191) << 6) | ((c >> 4) & 63))
                require(c & 0xfc00 == 0x6c00 and value == base, 'callback RAM address '+name)
                absolute[caller, name[len(R):]] += 1
            code_refs.append((caller, name, hex(at)))
    require(raw_refs == Counter(sorted([*expected_slots, *data_slots])), 'missing vector or API slots')
    incoming = Counter((n[len(R):], n[len(R):]+'_body') for n in REGISTRY)
    incoming.update((k+'_body', 'callback_insert') for k in ('def_cyc', 'act_cyc', 'def_alm'))
    incoming.update((k, 'callback_insert_body') for k in ('callback_insert','ret_int_body','ret_tmr_body'))
    require(direct == incoming, ('internal timer registrations', direct))
    expected = Counter()
    for dest, callers in {
        'init_cyclic': ['sys_ini'], 'init_alarm': ['sys_ini'],
        'pending_callbacks': ['sys_ini', 'sys_clk_body', 'ret_int_body', 'ret_tmr_body'],
        'callback_queue': ['sys_ini', 'sys_clk_body', 'callback_insert_body'],
        'current_callback': ['ret_int_body', 'ret_tmr_body'],
        ro[0]: ['def_cyc_body']*2, ro[1]: ['act_cyc_body'], ro[2]: ['def_alm_body']*2,
        ro[3]: ['ref_cyc_body'], ro[4]: ['ref_alm_body'],
    }.items():
        expected.update((caller, dest) for caller in callers)
    require(absolute == expected, ('timer queue users', absolute))
    # This supplements the relocation checks. Do not interpret unrelated
    # raw firmware data as an instruction or follow external application code.
    for name, slot in REGISTRY.items():
        for addr, expected in [(addrs[name], [slot]), (slot, [])]:
            matches = [BASE+m.start() for m in re.finditer(
                       re.escape(struct.pack('<I', addr)), body) if not m.start() & 1]
            require(matches == expected, ('timer pointer words', name, matches))
    return vectors, dict(scan=direct_producers(body,ops,rows,addrs),
                         api={n: hex(v) for n,v in REGISTRY.items()}, objects=objects,
                         references=sorted(code_refs), queue_accesses=absolute.total(),
                         direct_calls=direct.total(), internal_direct_registrations=0,
                         external_registration_permitted=True,
                         arbitrary_indirect_registration_excluded=False)


# Reviewed non-ROS status writers in the installed paths. The integer
# bodies modify only DS, carry and arithmetic flags, with masks ~0x41 and
# ~0x4f. Only the four DMA transfer routines clear PSR and restore the saved
# value on either outcome. Their direct CALLs are checked before normalizing.
ARITH = {
    'map_divide': 'bfd2587fb3e3ce63306d4dca9660b7fcd108658bd3209cd6cbb27e7a5b970068',
    'signed_divide': 'e8552a79faf47ecb519191cad115f3d1ba9e6ca7dc888451e525ce69bfebc0d8',
    'unsigned_remainder': 'fdaead0223b6eb53e3adce0027af66ed3b6beec467422ccc69c977ce9a2179c9',
}
# These signatures omit only the two verified helpers for a program
# operation or the verified WaitReady helper for a read. The four DMA
# providers now reuse a live zero register instead of loading it again.
NAND = {
    '0ProgramData': ([234,248], '0474b7c22e11fc6fa6226010e8d84ce896d4af6118953c4d1f16e944e01c51ad'),
    '1ProgramData': ([246,260], '8cfacdf38e336e140f58109cd85295763f31f56f58012e551206120ae570c843'),
    '0ReadData': ([52], 'a505c2accd87888ae05f2ce3457bc27a73252a65a8a27da9ddc9983a6b7a29c5'),
    '1ReadData': ([82], '6155894c72c4550b7aa5c3a3a02b2f30a4f0c9b9f83406b5fefab11ba31aa7a0'),
}


def dma_policy(tag, body, ops, rows, addr):
    """Verify fixed CALL sites and destinations before normalizing them."""
    offsets, expected = NAND[tag]
    root = 'native_fs_Nand'
    n = root+tag
    start = addr[n]
    row = rows[hex(start)]
    family = int(tag[0])
    reading = tag[1:] == 'ReadData'
    operation = 'Read' if reading else 'Program'
    size = ((254,288) if reading else (330,342))[family]
    require(row['name']==n and row['bytes']==size, 'DMA provider extent '+n)
    data = bytearray(body[start-BASE:start-BASE+size])
    mem = Image(body, BASE, start, start+size, ops)
    helpers = ('WaitReady',) if reading else ('WaitReady','ReadStatus')
    items = row['calls']
    require([int(i['at'],0)-start for i in items]==offsets and
            len(offsets)==len(helpers), 'DMA provider calls '+n)
    for off, target, edge in zip(offsets, helpers, items):
        ins = mem.decode(start+off)
        expected_target = addr[root+tag[0]+target]
        require(ins.base=='call' and ins.relative and not ins.delayed and
                ins.end==start+off+6 and edge['kind']=='call' and
                ins.target==int(edge['target'],0)==expected_target,
                'DMA transfer helper '+n+' '+target)
        data[off:off+6] = bytes(6)
    require(ros.sha(bytes(data))==expected, 'DMA status save and restore '+n)
    # Decode both branches with the same PSR and zero-input provenance
    # contract used in the storage audit. Pin the instruction slots too.
    path = nand_psr_path(mem, addr, family, operation)
    if reading:
        x,y,mask = (90,196,0xa030) if not family else (118,228,0xa000)
        slots = [(x,mask),(y,0xa0d0),(y+42,0xa0d0)]
    else:
        x = 124 if family else 112
        slots = [(x,0xa0c0),(x+106,0xa0e0),(x+192,0xa0e0)]
    require([int(p,16)-start for p in [path['mask'],*path['restore']]]==
            [p for p,w in slots], 'DMA PSR edge offsets '+n)
    return slots


def sensitive(raw, address, size, ops):
    """Decode real instructions, not halfword matches inside EXT pairs."""
    mem = Image(raw, BASE, address, address+size, ops)
    p = address
    found = []
    while p < address+size:
        i = mem.decode(p)
        require(i.base not in ('int','brk','slp','retd','.hword'), 'unmodeled CPU transfer')
        if (i.word & 0xff0f) == 0xa000 or i.base in ('reti','halt'):
            require(not i.ext, 'prefix on PSR operation')
            found.append((p-address, i.word))
        p = i.end
    require(p == address+size, 'IRQ instruction extent')
    return found


def check_policy(body, ops, rows, addr, reached):
    """Validate interrupt gates and the complete set of status-changing words.

    ROS service templates, dispatcher entry and both stack banks are
    checked separately by ros_stack_bounds.analyze. The schedule guard
    tests status & 7. Normal ROS IRQ entry sets bit 2 before its body.
    The full USB frames use neither ent_int nor this deferral guarantee.
    """
    def code(n):
        a = addr[n]-BASE
        return body[a:a+rows[hex(addr[n])]['bytes']]

    for name, raw in GATES.items():
        require(name in reached and code(name) == bytes.fromhex(raw), 'ROS IRQ guard '+name)
    writes = {}
    policies = {}

    def add(name, offsets, policy):
        require(name in reached, 'missing IRQ writer '+name)
        writes[name] = offsets
        policies[name] = policy

    add(ros.ENT, [(50,0xa050),(116,0xa050)], 'clear IE then restore IRQ status')
    add(ros.IRQ_END, [(82,0x4c0),(108,0x4c0)], 'callback at IPL7 or interrupted context')
    add(ros.SCHED, [(16,0x4c0)], 'resume deferred caller')
    add(ros.SELECT, [(12,0xa000),(38,0x4c0),(50,0x4c0)], 'idle IE=1 or selected context')
    add('ros_clock_masked', [(10,0xa000),(20,0xa000)], 'clock IPL7 then restore')
    for k in ros.EXIT:
        add(k, [(12,0xa000)], 'IPL7 before exit decision')
    for suffix in ('set_flg','sig_sem','twai_sem'):
        add(R+suffix, [(14,0xa040),(22,0x4c0)], 'service IPL7 then RETI')
    for suffix in ('queue_move','queue_remove','timer_insert'):
        add(R+suffix, [(20,0xa050),(40,0xa050)], 'clear IE then restore current TCB PSR')
    add('native_usb_halt3', [(0,0x80),(2,0x80),(4,0x80)], 'requires external wake progress')
    for k,h in ARITH.items():
        prefix = 'native_runtime_'+k
        require(ros.sha(code(prefix+'_body')) == h, 'integer IE/IPL policy '+k)
        add('int_transfer_'+prefix, [(22 if k == 'map_divide' else 20,0xa040)],
            'integer flags preserve IE and IPL')
    for tag in NAND:
        n = 'native_fs_Nand'+tag
        slots = dma_policy(tag, body, ops, rows, addr)
        add(n, slots, 'zero then restore saved PSR on both branches')
    for n in sorted(reached):
        p = addr[n]
        actual = sensitive(body, p, len(code(n)), ops)
        require(actual == writes.get(n, []), ('extra or missing PSR transfer', n, actual))
    return {k: dict(policy=policies[k], words=writes[k]) for k in sorted(writes)}


def walk(root, rows, addr, services, physical):
    visited = set()
    pending = [root]
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        row = rows[hex(addr[name])]
        if name in services:
            pending.extend(q['name'] for q in services[name]['calls'])
            if name == R+'sys_clk':
                pending.append('ros_clock_masked')
            continue
        if name == 'ros_clock_masked' or name.startswith('int_transfer_'):
            # Their CALLs are inside the public bridge and included there.
            continue
        pending.extend(rows[e['target']]['name'] for e in row['calls'])
        if 'int_transfer_'+name in addr:
            pending.append('int_transfer_'+name)
        for b in row['blockers']:
            site = int(b['at'], 0)
            require(b['reason'] == 'indirect call' and site in physical,
                    ('unresolved interrupt target',name,b))
            pending.extend(rows[hex(target)]['name'] for target in physical[site])
    return visited


def classify(body, ops, spec, vectors, rows, services, slots, sites):
    counts = Counter(r['name'] for r in rows.values())
    addr = {r['name']:int(pc,0) for pc,r in rows.items() if counts[r['name']] == 1}
    physical = {p: slots[v]['providers'] for p,v in sites.items()}
    bounded = usb.fs.conditional(rows, sites, slots, [0,1])
    defs = {d['name']: d['cpu_boundary'] for d in spec['functions'] if 'cpu_boundary' in d}
    by_vector, visited = {}, set()
    require(services[ros.ENT]['bank'] == 72 and services[ros.ENT]['peak'] == 8 and
            services[R+'ret_int']['peak'] == 72 and services[ros.IRQ_END]['bank'] == 68,
            'ROS hardware entry or exit consumption')
    for i, n in sorted(vectors.items()):
        desc = defs[n]
        child = desc.get('body', desc.get('body_provider'))
        a = addr[n]
        end = a + rows[hex(a)]['bytes']
        memory = Image(body, BASE, a, end, ops)
        contract = cpu.cpu_boundary(memory, a, end, desc['kind'], addr[child], addr)
        own = contract['machine_own_frame_max_bytes']
        is_ros = i in ROS_IRQ
        require((own == 0) == is_ros, ('frame family', i, own))
        peak = rows[hex(addr[child])]['peak']
        if i == 25:
            require(child == usb.COMMIT and peak is None, 'unexpected USB DMA root')
            peak = bounded[child]['peak']
        require(peak is not None, ('unresolved IRQ body', i))
        entry = 8+own+4  # hardware PSR/PC + wrapper + CALL PC
        routes = {'body': entry+peak}
        seen = walk(child, rows, addr, services, physical)
        if is_ros:
            for root in (ros.ENT, *ros.EXIT):
                seen.update(walk(root, rows, addr, services, physical))
            routes['enter'] = 8+4+services[ros.ENT]['peak']
            routes['exit'] = 8+4+services[R+'ret_int']['peak']
        require(not seen.intersection(REGISTRY.keys()-{R+'ret_tmr'}), 'IRQ timer registration')
        visited.update(seen)
        by_vector[i] = dict(vector=n, body=child, form=desc['kind'],
                            hardware=8, wrapper=own, call=4, body_peak=peak,
                            task_extra=max(routes.values()), routes=routes,
                            irq_bank=72 if is_ros else 0,
                            callback_boundary=is_ros, callees=sorted(seen),
                            independent_dispatch=i in (25,90))
    policies = check_policy(body, ops, rows, addr, visited)
    idle = rows[hex(addr['native_system_IdleTask'])]
    require(idle['peak'] == 4 and len(idle['calls']) == 1 and
            rows[idle['calls'][0]['target']]['name'] == stack.iram_idle.NAME,
            'firmware idle task')
    require(rows[hex(addr[stack.iram_idle.NAME])]['peak'] == 0, 'IRAM idle stack cost')
    return by_vector, policies, len(visited), idle['peak']


def analyze(elf, kernel, profile, opcodes):
    linked = stack.analyze(elf, kernel, profile, opcodes)
    summary = ros.analyze(elf, kernel, profile, opcodes)
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    spec = json.loads(profile.read_bytes())
    rows = linked['functions']
    require(linked['kernel'] == summary['kernel'] == ros.digest(kernel) and
            linked['ELF'] == summary['elf'] == ros.digest(elf), 'input mismatch')
    vectors, timers = fixed_topology(elf, body, spec, rows, ops)
    table, slots = usb.fs.table(elf, body, spec, rows)
    sites = usb.nand(body, ops, rows, slots)
    by_vector, policies, units, idle = classify(body, ops, spec, vectors, rows,
                                               summary['functions'], slots, sites)
    paths = {i: info['task_extra'] for i,info in by_vector.items()}
    normal = max(paths.values())
    other = max(v for i,v in paths.items() if i not in (25,90))
    import storage_check, storage_map
    sources = (Path(__file__), Path(storage_check.__file__), Path(storage_map.__file__),
               Path(usb.__file__), Path(usb.fs.__file__),
               Path(usb.fs.typed_fs_physical.__file__), Path(ros.__file__).with_name('typed_timer_vectors.py'),
               Path(ros.__file__).with_name('typed_uart_vectors.py'))
    return dict(result='SCOPED_INTERRUPT_STACK', kernel=linked['kernel'], ELF=linked['ELF'],
                source_profile=linked['source_profile'], instructions=linked['instructions'],
                tools={**linked['tools'], **{p.name:ros.digest(p) for p in sources}},
                vectors=by_vector, timer_registration=timers, policies=policies, inspected_units=units,
                dma_sites=len(sites), dispatch_table=hex(table),
                single_entry=dict(task_extra=normal, without_usb=other,
                                  irq_bank=max(q['irq_bank'] for q in by_vector.values()),
                                  idle_task=idle, idle_plus_single_entry=idle+normal),
                requires_stable_ready_state=True, external_callback_stack_proven=False,
                interrupt_nesting_proven=False, whole_system_stack_bound_proven=False,
                scope=__doc__)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('elf','kernel','opcodes','out'):
        parser.add_argument('--'+k, type=Path, required=True)
    args = parser.parse_args()
    profile = Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    result = analyze(args.elf, args.kernel, profile, args.opcodes)
    with args.out.open('x',encoding='utf-8') as output:
        json.dump(result, output, indent=2, sort_keys=True)
    print(result['single_entry'])

