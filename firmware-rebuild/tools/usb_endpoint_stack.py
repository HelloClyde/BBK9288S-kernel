# SPDX-License-Identifier: Apache-2.0
"""USB hardware entries and guarded CBI calls in the linked C33 image.

Run against the same ELF, kernel and opcode map as usb_stack.py. The hardware
cost starts at the interrupted SP and includes one PC/PSR frame. No nested
interrupt, alternate vector table, RAM overlay or arbitrary SDK modification
is covered. DMA requires the installed NAND family, with copy-back present
if executed. These are per-entry bounds, not a claim of free stack space.
The CBI guard proof applies to the direct poller with stable state through
the second byte read. It gives no target to an invalid HALT continuation.
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import struct

from elftools.elf.elffile import ELFFile
import typed_usb_vectors as vectors
import usb_stack as usb
from fs_stack import Image, require, stack
from usb_stack import fs

BASE = stack.BASE
DMA, CTRL = 'native_usb_dma_irq', 'native_usb_irq'
COMMIT, COLLECT = 'native_usb_commit_write', 'native_usb_collect_irq'
LEGACY = 'native_usb_task_entry'
TIMERS = ('native_usb_timer0_irq', 'native_usb_timer1_irq')
POLL, BOOT = 'native_usb_poll_endpoints', 'prepare_system_tasks'
VECTORS = {BASE+0x64: (DMA, COMMIT), BASE+0x168: (CTRL, COLLECT)}


def named(rows, name):
    values = [int(pc, 16) for pc, r in rows.items() if r['name'] == name]
    require(len(values) == 1, 'missing or ambiguous entry ' + name)
    return values[0]


def vector_words(elf, body, spec, rows):
    """Check the selected vector words and exclude unregistered CPU shims."""
    selected = {int(s['address'], 16): s['provider']
                for s in spec['ROM_interrupt_vector_slots']}
    require(len(spec['ROM_interrupt_vector_slots']) == 2 and
            selected == {p: v[0] for p, v in VECTORS.items()}, 'USB vector set')
    targets = {named(rows, n): n for n in (DMA, CTRL, *TIMERS, LEGACY)}
    with elf.open('rb') as stream:
        e = ELFFile(stream)
        sec = e.get_section_by_name('.native_prefix')
        rel = e.get_section_by_name('.rela.native_prefix')
        require(sec and sec['sh_addr'] == BASE and sec['sh_size'] >= 512 and
                sec['sh_flags'] & 3 == 2 and rel and
                e.get_section(rel['sh_info']).name == sec.name, 'USB vector region')
        tab = sec.data()[:512]
        require(tab == body[:512], 'USB vector image bytes')
        syms = e.get_section(rel['sh_link'])
        refs = []
        for item in rel.iter_relocations():
            p = item['r_offset']
            if p in VECTORS:
                symbol = syms.get_symbol(item['r_info_sym'])
                refs.append((p, item['r_info_type'], symbol.name,
                             symbol['st_value'], item['r_addend']))
    actual = {BASE+4*i: targets[v] for i, v in enumerate(struct.unpack('<128I', tab))
              if v in targets}
    require(actual == selected and sorted(refs) == sorted(
            (p, 2, name, named(rows, name), 0) for p, name in selected.items()),
            'USB vector relocation or extra registration')
    return {hex(pos): name for pos, name in sorted(selected.items())}


def cpu_entries(body, ops, spec, rows):
    contracts = {r['name']: r.get('cpu_boundary') for r in spec['functions']}
    frames = {}
    for name, callee in [*VECTORS.values(), (LEGACY, usb.TASK),
                         *((t, 'native_usb_tick_irq_body') for t in TIMERS)]:
        start = named(rows, name)
        end = start + rows[hex(start)]['bytes']
        kind = 'usb_task_register_frame' if name == LEGACY else 'usb_irq_register_frame'
        require(contracts[name] == dict(kind=kind, body_provider=callee), 'USB CPU contract')
        frame = vectors.audit_cpu_entry(Image(body, BASE, start, end, ops), start, end,
                                        kind, named(rows, callee))
        require((frame['hardware_frame_bytes'], frame['register_save_bytes'],
                 frame['normal_C_CALL_stack_bytes']) == (8, 72, 4), 'USB entry depth')
        frames[name] = dict(frame, body=callee, vector=name in (DMA, CTRL))
    return frames


def instruction(body, ops, rows, name):
    start = named(rows, name)
    end = start + rows[hex(start)]['bytes']
    memory = Image(body, BASE, start, end, ops)

    def exact(i, word):
        op = memory.decode(start+i)
        require(not op.ext and op.word == word and op.end == start+i+2,
                ('USB opcode', name, i))
        return op

    def literal(i, reg, value):
        op = memory.decode(start+i)
        require(op.word & 0xfc0f == 0x6c00+reg and op.end == start+i+6 and
                fs.immediate(op) == value, ('USB pointer', name, i))

    def call(i, dest):
        op = memory.decode(start+i)
        require(op.base == 'call' and not op.delayed and op.relative and
                op.end == start+i+6 and op.target == named(rows, dest),
                ('USB call', name, i, dest))
    return start, exact, literal, call


def registration(body, ops, rows):
    """Boot uses the ordinary task PC, not the IE/RETI shim."""
    start, exact, literal, call = instruction(body, ops, rows, BOOT)
    # R3 retains ID 3, R0 retains zero across calls by the C33 ABI.
    exact(94, 0x6c33)
    literal(96, 7, named(rows, usb.TASK))
    exact(102, 0x6c78)
    literal(104, 9, 0x2292280)
    exact(110, 0x2e36)
    call(112, 'native_ros_vcre_tsk')
    exact(118, 0x6c00)
    exact(120, 0x2e26)
    exact(122, 0x2e07)
    call(124, 'native_ros_sta_tsk')
    exact(130, 0x5006)
    exact(132, 0x2e07)
    call(134, 'native_ros_sta_tsk')
    exact(140, 0x2e36)
    exact(142, 0x2e07)
    call(144, 'native_ros_sta_tsk')
    exact(150, 0x2e16)
    exact(152, 0x2e07)
    call(154, 'native_ros_sta_tsk')
    exact(160, 0x2e36)
    call(162, 'native_ros_sus_tsk')
    return dict(task=3, pc=hex(named(rows, usb.TASK)), priority=7, top='0x2292280',
                create=hex(start+112), start=hex(start+144), suspend=hex(start+162),
                extra_IRQ_frame_on_boot_task=False)


def guard(elf, body, ops, spec, rows):
    """Resolve the two legal CBI cases, retaining the invalid-resume boundary."""
    site, table, dest = usb.cbi(elf, body, ops, spec, rows)
    poll, exact, literal, call = instruction(body, ops, rows, POLL)
    state = int(spec['fixed_RAM_objects']['native_usb_device_ram']['address'], 16)+0x34
    literal(66, 10, state)
    exact(72, 0x24aa)  # LD.UB R10, [R10]
    exact(74, 0x681a)  # CMP R10, 1
    branch = exact(76, 0x1004)
    require(branch.base == 'jrugt' and not branch.delayed and branch.target == poll+84,
            'CBI skip path')
    call(78, usb.STEP)
    callers = [(a, c) for a, row in rows.items() for c in row['calls']
               if c['target'] == hex(site-40)]
    require(callers == [(hex(poll), dict(at=hex(poll+78), target=hex(site-40),
                                        live=4, kind='call'))], 'CBI direct callers')
    plans = {}
    for index, pc in enumerate(dest):
        handler = rows[hex(pc)]
        depth = handler['peak']
        require(depth is not None and not handler['blockers'], 'CBI handler unresolved')
        plans[index] = dict(name=handler['name'], pc=hex(pc), handler=depth,
                            from_step=12+depth, from_poll=4+12+depth)
    return dict(state=hex(state), guard=hex(poll+76), direct=hex(poll+78),
                lookup=hex(site), table=hex(table), valid=plans, skipped=[2, 255],
                failed_HALT_reload_target=None)


def nand(body, ops, rows, slots):
    """Only the DMA write chain. The read-only pair is not an IRQ dependency."""
    pending = [hex(named(rows, COMMIT))]
    seen, sites, counts = set(), {}, Counter()
    while pending:
        pc = pending.pop()
        if pc in seen:
            continue
        seen.add(pc)
        r = rows[pc]
        pending.extend(r['blocked_by'])
        if not r['blockers']:
            continue
        require(r['name'] in fs.PROCEDURES and
                all(b['reason'] == 'indirect call' for b in r['blockers']),
                'unexpected DMA blocker')
        calls = {int(b['at'], 16) for b in r['blockers']}
        start = int(pc, 16)
        end = start+r['bytes']
        found = fs.recover(Image(body, BASE, start, end, ops), start, end, slots, calls)
        require(len(calls) == len(r['blockers']) and set(found) == calls and
                not sites.keys() & calls and all(v in slots for v in found.values()),
                'unresolved DMA operation')
        sites.update(found)
        counts[r['name']] += len(found)
    require(counts == dict(native_fs_WritePhysicalRange=47,
                           native_fs_MarkRejectedPhysicalBlock=1,
                           native_fs_FindFreePhysicalBlock=2), 'DMA operations')
    return sites


def chain(root, rows, bounds):
    path = []
    address = named(rows, root)
    seen = set()
    while True:
        require(address not in seen, 'cycle in deepest IRQ chain')
        seen.add(address)
        r = rows[hex(address)]
        if r['peak'] is not None:
            cost, edge = r['peak'], r['deepest_edge']
        else:
            require(r['name'] in bounds, 'unbounded IRQ descendant')
            cost, edge = bounds[r['name']]['peak'], bounds[r['name']]['via']
        path.append(dict(entry=hex(address), name=r['name'], peak=cost,
                         site=edge[0] if edge else None))
        if not edge:
            return path
        address = int(edge[1], 16)


def analyze(elf, kernel, profile, opcodes):
    base = stack.analyze(elf, kernel, profile, opcodes)
    rows = base['functions']
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    spec = json.loads(profile.read_bytes())
    vectors_seen = vector_words(elf, body, spec, rows)
    frames = cpu_entries(body, ops, spec, rows)
    task = registration(body, ops, rows)
    cbi = guard(elf, body, ops, spec, rows)
    table, slots = fs.table(elf, body, spec, rows)
    sites = nand(body, ops, rows, slots)
    plans = {}
    for mode, choice in [('family0', [0]), ('family1', [1]), ('either', [0, 1])]:
        resolved = fs.conditional(rows, sites, slots, choice)
        plan = {}
        for irq, name in VECTORS.values():
            route = chain(name, rows, resolved)
            frame = frames[irq]
            entry = sum(frame[k] for k in ('hardware_frame_bytes', 'register_save_bytes',
                                           'normal_C_CALL_stack_bytes'))
            plan[irq] = dict(frame=entry, body=route[0]['peak'], deepest=route,
                             single_irq_peak=entry+route[0]['peak'])
        plans[mode] = plan
    inputs = [Path(__file__), Path(usb.__file__), Path(fs.__file__),
              Path(fs.typed_fs_physical.__file__), Path(vectors.__file__)]
    return dict(result='SCOPED_USB_ENDPOINT_STACK', kernel=base['kernel'], ELF=base['ELF'],
                source_profile=base['source_profile'], instructions=base['instructions'],
                tools={**base['tools'], **{p.name: stack.ros.digest(p) for p in inputs}},
                vector_words=vectors_seen, entries=frames, boot=task, cbi=cbi,
                table=hex(table), physical={hex(k): dict(slot=hex(v), field=slots[v]['field'],
                providers=list(map(hex, slots[v]['providers']))) for k,v in sorted(sites.items())},
                plans=plans, scope=__doc__, hardware=False, whole_system_stack_bound_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('elf', 'kernel', 'opcodes', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    profile = Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    report = analyze(args.elf, args.kernel, profile, args.opcodes)
    with args.out.open('x', encoding='utf8') as out:
        json.dump(report, out, indent=2, sort_keys=True)
    print({k: {n: v['single_irq_peak'] for n,v in plan.items()}
           for k,plan in report['plans'].items()})

