# SPDX-License-Identifier: Apache-2.0
"""Branch-sensitive, post-link IRQ accounting for the original firmware.

Supplement irq_stack_effect.py. Never change the unconditional graph. Bind
guards to both code and fixed RAM symbols. A single-context path requires
working non-overlapping RAM, the installed physical table, normal ABI returns,
and no interfering callback, fault, re-entrant IRQ or DMA write to the tracked
words. No claim is made about arbitrary nested delivery or external code.
"""
import argparse
import gzip
import io
import json
from collections import Counter
from pathlib import Path
from elftools.elf.elffile import ELFFile
import irq_stack_effect as irq

ros, usb, stack, require = irq.ros, irq.usb, irq.stack, irq.require
BASE = stack.BASE
RAW = 'native_usb_raw_write'
ADAPT = 'native_usb_BlockWriteCAdapter'
BLOCK = 'native_fs_block_write'
RELEASE = 'release_if_required'
BUSY = 0x2308be0
FLAG = 'native_ros_set_flg'
IFLAG = 'native_ros_iset_flg'

# Call destinations vary by link layout. Validate each complete CALL and
# target against the linked graph before zeroing its three instruction words.
# The remaining digest locks all local branches, delay slots, register
# lifetimes, immediate addresses, stack spills and stores in the decision.
DMA = {
    usb.COMMIT: ('8be6203e5db761f614ce16816bd249b4b2558e646c3586c8aa75c1192544b3ee',
                 {52: RAW, 66: 'native_usb_halt3'}),
    RAW: ('71e17a25cd9419907915deab0196232381b6461da71f53c49fb9fa041ac614f0',
          {62: ADAPT}),
    ADAPT: ('1ecd139b57eff4c9b54a2c876f0f044d739e832c9989cd2da220b72866d7e515',
            {0: BLOCK}),
    BLOCK: ('fe99285df2e8d4dd7032f6246825bb71f719cd2fd726410e5fa0b9e35c1add02',
            {82: 'native_ros_twai_sem', 128: 'write_fixed_range', 140: RELEASE,
             252: 'native_fs_WritePhysicalRange', 310: 'write_fixed_range'}),
    RELEASE: ('ae27667e4203eaf2fe81aaf561b5c0b9a048f5a003aa523e791e8ccd3c454e6f',
              {16: 'native_ros_sig_sem'}),
}


def owners(elf, spec):
    e = ELFFile(io.BytesIO(elf.read_bytes()))
    tab = e.get_section_by_name('.symtab')
    storage = {'native_usb_storage_busy': (BUSY, 4),
               'native_fs_ActiveGeometry': (0x2308bb8, 32),
               'native_ros_status': (0x2319e01, 1),
               'native_ros_pending': (0x2319e02, 1)}
    for name, (address, size) in storage.items():
        entries = tab.get_symbol_by_name(name)
        require(entries and len(entries) == 1, 'missing or ambiguous '+name)
        s, = entries
        region = e.get_section(s['st_shndx'])
        require(s['st_info']['type'] == 'STT_OBJECT' and s['st_value'] == address and
                s['st_size'] == size and region['sh_type'] == 'SHT_NOBITS' and
                region['sh_flags'] & 3 == 3 and region['sh_addr'] <= address and
                address+size <= region['sh_addr']+region['sh_size'] and
                spec['fixed_RAM_objects'][name] == dict(address=hex(address), bytes=size),
                'IRQ fixed object '+name)
    return {k: hex(v) for k, (v, _) in storage.items()}


def lock_calls(body, ops, rows, name, sha, targets):
    ptr, exact, literal, call = usb.instruction(body, ops, rows, name)
    row = rows[hex(ptr)]
    require(not row['blockers'] and len(row['calls']) == len(targets) and
            [(int(c['at'],0)-ptr, rows[c['target']]['name'], c['kind']) for c in row['calls']]
            == [(i, n, 'call') for i, n in targets.items()], 'DMA direct graph '+name)
    data = bytearray(body[ptr-BASE:ptr-BASE+row['bytes']])
    for off, expected in targets.items():
        call(off, expected)
        data[off:off+6] = bytes(6)
    require(ros.sha(bytes(data)) == sha, 'DMA decision bytes '+name)


def dma_guards(body, ops, rows):
    """Inspect each actual path from vector 25 into the block I/O services."""
    def tools(n):
        return usb.instruction(body, ops, rows, n)
    # The two raw paths either skip all work or set busy before the
    # adapter and clear it after the synchronous return. R0 is preserved.
    raw, exact, literal, call = tools(RAW)
    require(exact(6, 0x1017).target == raw+52 and exact(20, 0x161a).target == raw+72,
            'sector range paths')
    literal(52, 0, BUSY)
    for off, word in [(58,0x6c1a), (60,0x3c0a), (68,0x6c0a), (70,0x3c0a), (72,0x240)]:
        exact(off, word)
    call(62, ADAPT)
    ret = exact(74, 0x740)
    require(ret.base == 'ret' and ret.delayed, 'raw return slot')
    exact(76, 0x6c04)  # LD.W R4,0 on every normal return, even an I/O error
    commit, exact, _, call = tools(usb.COMMIT)
    # The byte mask and ACK are single C33 operations. The decision
    # digest above also pins both volatile base reloads and offsets.
    require(rows[hex(commit)]['bytes'] == 74, 'DMA commit extent')
    exact(18, 0xacb3)  # BCLR [R11],3 in enable[1]
    exact(28, 0xb0b3)  # BSET [R11],3 in flags[1]
    call(52, RAW)
    exact(58, 0x6804)
    require(exact(60, 0x1806).target == commit+72, 'commit success skips HALT')
    call(66, 'native_usb_halt3')
    exact(72, 0x640)
    adapter, exact, _, call = tools(ADAPT)
    call(0, BLOCK)
    exact(6, 0x640)
    # Count zero and all early range rejections jump directly to the
    # epilogue. The other branches converge with R1 still geometry+4.
    block, exact, literal, call = tools(BLOCK)
    literal(14, 1, 0x2308bb8+4)
    for off, word, dest in [(12,0x1843,146), (28,0x1013,66),
                            (34,0x1810,66), (48,0x1631,146), (74,0x1a09,92)]:
        require(exact(off, word).target == block+dest, 'write path to busy sample')
    im = irq.Image(body, BASE, block, block+rows[hex(block)]['bytes'], ops)
    sample = im.decode(block+66)
    require(sample.word == 0x301a and sample.ext == (36,) and
            sample.end == block+70 and 0x2308bb8+4+usb.fs.prefix(sample) == BUSY,
            'block wait reads geometry+4+36')
    exact(70, 0x5c31)
    exact(72, 0x680a)
    exact(76, 0x6c26)
    exact(78, 0x6ff7)
    call(82, 'native_ros_twai_sem')
    call(140, RELEASE)
    release, exact, literal, call = tools(RELEASE)
    literal(0, 10, BUSY)
    exact(6, 0x30aa)
    exact(8, 0x680a)
    require(exact(10, 0x1802).target == release+14, 'release only if busy is zero')
    exact(12, 0x640)
    exact(14, 0x6c26)
    call(16, 'native_ros_sig_sem')
    for name, (sha, targets) in DMA.items():
        lock_calls(body, ops, rows, name, sha, targets)
    skipped = {commit+66: 'native_usb_halt3', block+82: 'native_ros_twai_sem',
               release+16: 'native_ros_sig_sem'}
    return skipped, dict(set_busy=hex(raw+60), adapter_call=hex(raw+62),
                         block_call=hex(adapter), wait_sample=hex(block+66),
                         release_sample=hex(release+6), clear_busy=hex(raw+70),
                         delay_zero=hex(raw+76), skipped={hex(p):n for p,n in skipped.items()})


def blocked(body, ops, rows, addr, services, physical, conservative):
    skip, report = dma_guards(body, ops, rows)
    # Remove only the three guarded edges and only in this IRQ context.
    scoped = rows.copy()
    for key in (usb.COMMIT, BLOCK, RELEASE):
        pc = hex(addr[key])
        old = rows[pc]['calls']
        new = [edge for edge in old if int(edge['at'],0) not in skip]
        require(len(new) == len(old)-1, 'missing guarded edge')
        scoped[pc] = dict(rows[pc], calls=new)
    reach = irq.walk(usb.COMMIT, scoped, addr, services, physical)
    previous = set(conservative[25]['callees'])
    require(reach < previous and len(previous) == 48 and len(reach) == 31 and
            not (reach & (set(services) | set(skip.values()))) and
            not any(n.startswith('native_ros_') for n in reach), 'unexpected DMA closure')
    # Keep both NAND families, including optional copy-back when installed.
    def worst(name, active):
        require(name in reach and name not in active, 'cycle or bad DMA node')
        rec = scoped[hex(addr[name])]
        more = active | {name}
        paths = [rec['own_or_ros']]
        for edge in rec['calls']:
            paths.append(edge['live']+worst(rows[edge['target']]['name'], more))
        for b in rec['blockers']:
            targets = physical[int(b['at'],0)]
            paths.extend(b['live']+worst(rows[hex(t)]['name'], more) for t in targets)
        return max(paths)
    peak = worst(usb.COMMIT, set())
    d = conservative[25]
    total = peak + d['hardware'] + d['call'] + d['wrapper']
    require(total == d['task_extra'] == 1172, 'guard must retain deepest storage route')
    return dict(**report, guarded=sorted(reach), excluded=sorted(previous-reach),
                single_irq=total, synchronous_ros_service=False, external_wake_from_halt=False)


def usb_event_dispatch(body, ops, rows):
    """Check the single-bit device mask and timer acknowledgement and the ROS call."""
    start, exact, literal, call = usb.instruction(body, ops, rows, 'native_usb_collect_irq')
    require(rows[hex(start)]['bytes'] == 366, 'USB collection extent')
    literal(52, 13, 0x1000011)
    exact(58, 0xacd6)  # bclr [r13], 6
    call(358, IFLAG)
    start, exact, literal, _ = usb.instruction(body, ops, rows, 'native_usb_tick_irq_body')
    require(rows[hex(start)]['bytes'] == 22, 'USB timer extent')
    literal(0, 10, 0x2308c3d)
    literal(12, 10, 0x40285)
    exact(18, 0xb0a1)  # bset [r10], 1


def deferred(body, ops, rows, addr, services, physical, conservative):
    """Only ROS interrupt bodies run with the ent_int guard already active.

    A non-zero scheduler gate leaves through RETI before the R3 push.
    Keep the save/select cost on the exit path, where the guard is removed.
    """
    for name, expected in irq.GATES.items():
        p = addr[name]-BASE
        require(body[p:p+rows[hex(addr[name])]['bytes']] == bytes.fromhex(expected),
                'status byte operation '+name)
    _, exact, literal, _ = usb.instruction(body, ops, rows, ros.ENT+'_body')
    literal(12, 10, 0x2319e01)
    exact(18, 0x24ab)
    exact(20, 0x744b)
    exact(22, 0x34ab)
    gate = ros.SCHED+'_gate_body'
    _, exact, literal, _ = usb.instruction(body, ops, rows, gate)
    literal(0, 10, 0x2319e01)
    exact(6, 0x24a4)
    exact(8, 0x7074)
    literal(14, 10, 0x2319e02)
    exact(22, 0x741b)
    exact(24, 0x34ab)
    start, exact, _, call = usb.instruction(body, ops, rows, ros.SCHED)
    call(6, gate)
    exact(12, 0x6804)
    require(exact(14, 0x1802).target == start+18, 'scheduler dispatch decision')
    exact(16, 0x4c0)
    exact(18, 0x203)
    sch = services[ros.SCHED]
    a, b = sch['calls']
    require(a == dict(at=6, kind='call', name=gate, live=4, total=8, bank='entry') and
            b['name'] == ros.SAVE and b['at'] == 22 and b['kind'] == 'jp' and
            sch['peak'] == 28 and services[gate]['peak'] == 0, 'scheduler frames')
    # Validate the non-tail CALL depths with the ROS summary. Its live
    # field excludes the CALL word, unlike linked_stack's ordinary edges.
    peaks = {ros.SCHED: a['total']}
    for name in (FLAG+'_body', FLAG, IFLAG):
        row = services[name]
        cost = [row['own']]
        for edge in row['calls']:
            child = edge['name']
            base = services[child]['peak']
            require(edge['kind'] == 'call' and edge['bank'] == 'entry' and
                    edge['total'] == edge['live']+4+base, 'flag service edge')
            cost.append(edge['live']+4+peaks.get(child, base))
        peaks[name] = max(cost)
    require(list(peaks.values()) == [8,20,28,32], 'flag service bounds')
    result = {}
    for i in sorted(irq.ROS_IRQ):
        link = conservative[i]
        child, wrapper = link['body'], link['vector']
        _, exact, _, call = usb.instruction(body, ops, rows, wrapper)
        call(0, ros.ENT)
        call(6, child)
        call(12, 'native_ros_ret_int')
        exact(18, 0x640)
        require(rows[hex(addr[wrapper])]['bytes'] == 20, 'ROS interrupt wrapper')
        row = rows[hex(addr[child])]
        require(not row['blockers'], 'IRQ indirect call')
        cost = [row['own_or_ros']]
        sites = []
        for edge in row['calls']:
            name = rows[edge['target']]['name']
            route = irq.walk(name, rows, addr, services, physical)
            peak = rows[edge['target']]['peak']
            if name in (FLAG, IFLAG):
                require(peak == services[name]['peak'] and ros.SCHED in route, 'flag peak')
                peak = peaks[name]
                sites.append(edge['at'])
            else:
                require(ros.SCHED not in route and ros.SELECT not in route and
                        not set(ros.EXIT).intersection(route), 'unreviewed schedule '+name)
            cost.append(edge['live']+peak)
        require(sites and link['routes']['enter'] == 20 and link['routes']['exit'] == 84,
                'entry or exit cost')
        revised = link['hardware']+link['wrapper']+link['call']+max(cost)
        result[i] = dict(flag_calls=sites, prior_body=link['routes']['body'],
                         body=revised, enter=20, exit=84, prior=link['task_extra'],
                         scoped=max(20,84,revised))
    require([r['body'] for r in result.values()] == [48,48,160,52,68,44,44] and
            sum(len(r['flag_calls']) for r in result.values()) == 10,
            'ROS interrupt effects')
    # USB vector 90 has no ent_int. Never apply the same reduction to it.
    u = conservative[90]
    require(u['vector'] == 'native_usb_irq' and u['body'] == 'native_usb_collect_irq'
            and u['independent_dispatch'] and u['task_extra'] == 140, 'USB event dispatch')
    usb.instruction(body, ops, rows, u['vector'])[3](8, u['body'])
    usb_event_dispatch(body, ops, rows)
    return dict(peaks=peaks, vectors=result, usb_event_dispatch_excluded=True,
                usb_event_peak=u['task_extra'], IRQ_exit_dispatch_included=True)


def direct_addresses(body, ops, rows, addr, dma, flag_bodies):
    """Check exact absolute materializations, not arbitrary pointer aliases.

    Other addresses computed from indirect loads, DMA transfer buffers and
    task or event pointers must respect their declared object boundaries.
    """
    def hits(names, values):
        found = set()
        for name in sorted(names):
            start = addr[name]
            end = start+rows[hex(start)]['bytes']
            image = irq.Image(body, BASE, start, end, ops)
            pc = start
            while pc < end:
                item = image.decode(pc)
                if len(item.ext) == 2 and item.word & 0xfc00 == 0x6c00:
                    value = usb.fs.immediate(item)
                    if value in values:
                        found.add((name, pc-start, hex(value)))
                pc = item.end
            require(pc == end, 'unaligned address scan')
        return found
    # FS geometry+4 is an anchor for the checked load at displacement 36.
    access = hits(dma, {BUSY, 0x2308bbc})
    require(access == {(RAW,52,hex(BUSY)), (RELEASE,0,hex(BUSY)),
                       (BLOCK,14,'0x2308bbc')}, 'unexpected DMA busy materialization')
    gates = hits(flag_bodies, {0x2319e00, 0x2319e01})
    require(gates == {(ros.SCHED+'_gate_body',0,'0x2319e01')},
            'unexpected use of interrupt-status address')
    return dict(dma=sorted(access), flag_bodies=sorted(gates),
                computed_pointer_aliasing_excluded=False)


def analyze(elf, kernel, profile, opcodes):
    linked = stack.analyze(elf, kernel, profile, opcodes)
    summary = ros.analyze(elf, kernel, profile, opcodes)
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    spec = json.loads(profile.read_bytes())
    rows = linked['functions']
    require(linked['kernel'] == summary['kernel'] == ros.digest(kernel) and
            linked['ELF'] == summary['elf'] == ros.digest(elf), 'input mismatch')
    vectors, _ = irq.fixed_topology(elf, body, spec, rows, ops)
    _, slots = usb.fs.table(elf, body, spec, rows)
    sites = usb.nand(body, ops, rows, slots)
    services = summary['functions']
    estimates, _, _, _ = irq.classify(body, ops, spec, vectors, rows, services, slots, sites)
    counts = Counter(r['name'] for r in rows.values())
    addr = {r['name']:int(pc,0) for pc,r in rows.items() if counts[r['name']] == 1}
    physical = {p: slots[v]['providers'] for p,v in sites.items()}
    data = owners(elf, spec)
    dma = blocked(body, ops, rows, addr, services, physical, estimates)
    flags = deferred(body, ops, rows, addr, services, physical, estimates)
    calls = set().union(*(irq.walk(estimates[i]['body'], rows, addr, services, physical)
                          for i in irq.ROS_IRQ))
    materialized = direct_addresses(body, ops, rows, addr, dma['guarded'], calls)
    refs = (Path(__file__), Path(irq.__file__), Path(usb.__file__), Path(usb.fs.__file__),
            Path(usb.fs.typed_fs_physical.__file__), Path(ros.__file__).with_name('typed_timer_vectors.py'),
            Path(ros.__file__).with_name('typed_uart_vectors.py'))
    return dict(result='SCOPED_IRQ_DISPATCH_GUARDS', kernel=linked['kernel'], ELF=linked['ELF'],
                source_profile=linked['source_profile'], instructions=linked['instructions'],
                tools={**linked['tools'], **{p.name:ros.digest(p) for p in refs}},
                objects=data, dma=dma, ros=flags, direct_access=materialized,
                conservative={i:r['task_extra'] for i,r in estimates.items()},
                interrupt_nesting_proven=False, external_callback_stack_proven=False,
                whole_system_stack_bound_proven=False, scope=__doc__)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('elf','kernel','profile','opcodes','out'):
        parser.add_argument('--'+k, type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.elf, args.kernel, args.profile, args.opcodes)
    with args.out.open('x', encoding='utf-8') as output:
        json.dump(result, output, indent=2, sort_keys=True)
    print(result['result'], result['ros']['peaks'])

