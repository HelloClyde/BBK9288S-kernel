# SPDX-License-Identifier: Apache-2.0
"""Compute synchronous stack bounds on installed C33 code.

All offsets are measured downwards from the selected function's incoming
SP. A direct CALL accounts for the four-byte return PC and the callee's
depth, a tail branch only for the latter. A verified ROS call stops at
the transfer to another task stack. No asynchronous IRQ or nested IRQ
cost is included. Blocked chains never get a numerical upper bound.
"""
import argparse
import gzip
import json
from collections import Counter, defaultdict, deque
from pathlib import Path

from elftools.elf.elffile import ELFFile
import audit_c_stack
import provider_interface
import iram_idle
import ros_stack_bounds as ros
from native_flow import Image

BASE = 0x2000000
require = ros.require
EXCLUDED = {'brk', 'int', 'halt', 'retd', 'reti', 'slp', 'ext', '.hword'}
TASKS = ('native_gui_task', 'native_runtime_StopForever', 'native_usb_task',
         'native_audio_Worker', 'native_system_IdleTask')


def scan(memory, addr, end, noreturn, permanent, halt=None):
    """Follow reachable edges. Use the independently audited SP operations."""
    frame = audit_c_stack.own_frame(memory, addr, end, noreturn_targets=noreturn,
                                    allow_closed_loops=permanent)
    deltas = {int(i['address'], 16): i['delta_bytes'] for i in frame['stack_operations']}
    depths, owner, delay = {}, {}, set()
    todo = [(addr, 0)]
    calls, unresolved = [], []
    peak = 0

    def take(pc, depth):
        nonlocal peak
        op = memory.decode(pc)
        require(op.end <= end and (op.base not in EXCLUDED or (op.base == 'halt' and pc == halt)),
                'unclassified instruction')
        for i in range(pc, op.end, 2):
            require(owner.setdefault(i, pc) == pc, 'overlapping instructions')
        depth += deltas.get(pc, 0)
        require(depth >= 0, 'SP above frame')
        peak = max(peak, depth)
        return op, depth

    while todo:
        pc, depth = todo.pop()
        if pc in depths:
            require(depths[pc] == depth, 'inconsistent SP at control-flow join')
            continue
        require(addr <= pc < end and pc not in delay, 'invalid local branch')
        depths[pc] = depth
        op, depth = take(pc, depth)
        next_pc = op.end
        if op.delayed:
            require(next_pc not in depths, 'delay slot is a branch target')
            delay.add(next_pc)
            slot, after = take(next_pc, depth)
            require(not slot.delayed and not slot.relative and slot.base not in ('ret', 'call', 'jp'),
                    'control transfer in delay slot')
            require(op.base != 'call' or depth == after, 'delayed call alters SP')
            depth, next_pc = after, slot.end
        if op.base == 'ret':
            require(depth == 0, 'nonzero return depth')
            continue
        if op.relative:
            if op.base == 'call' or not addr <= op.target < end:
                is_call = op.base == 'call'
                require(is_call or depth == 0, 'tail jump leaves a live frame')
                calls.append((pc, op.target, depth + 4 * is_call, 'call' if is_call else 'tail'))
                if is_call and op.target in noreturn:
                    continue
            else:
                todo.append((op.target, depth))
            if op.base == 'jp':
                continue
        elif op.base == 'jp':
            table = memory.switch_table(op)
            if table is None:
                unresolved.append((pc, 'indirect tail', depth))
            else:
                todo.extend((target, depth) for target in table['targets'])
            continue
        elif op.base == 'call':
            unresolved.append((pc, 'indirect call', depth+4))
        todo.append((next_pc, depth))
    require(peak == frame['machine_own_frame_max_bytes'], 'independent SP reconstruction mismatch')
    return peak, sorted(calls), sorted(unresolved)


ARITHMETIC = {'integer_divmod_signed_registers', 'integer_divmod_unsigned_registers',
              'soft_register_frame'}
BRIDGE_CALL = ARITHMETIC | {'text_layout_prior_output', 'dict_layout_prior_output',
                            'display_full_register_frame', 'skin_image_implicit_arguments'}
BRIDGE_FALLTHROUGH = {'glyph_implicit_gpr_arguments', 'dict_selection_saved_kind',
                      'dict_related_saved_line', 'dict_text_saved_kind'}
LEAVES = {'usb_halt3', 'usb_ie_clear', 'usb_ie_set'}


def bridge(index, raw, addr, desc, section):
    """Walk verified register-save boundaries, including split ELF symbols."""
    kind = desc['kind']
    name, size = index.pc[addr]
    start = addr
    end = start+size
    if kind in ARITHMETIC:
        prefix = 'sf_transfer_' if kind == 'soft_register_frame' else 'int_transfer_'
        child, length = index.pc[end]
        require(child == prefix+name and size == 4, 'arithmetic continuation')
        end += length
    where = addr - section['sh_addr']
    require(end <= section['sh_addr']+section['sh_size']
            and section.data()[where:where+end-addr] == raw[addr-BASE:end-BASE], 'bridge extent')
    body = None if kind in LEAVES else index.by_name[desc['body']]
    if body is not None:
        require(body == end, 'body adjacency')
    mem = Image(raw, BASE, start, end, index.ops)
    frame = audit_c_stack.cpu_boundary(mem, start, end, kind, body, index.sy)
    own = frame['machine_own_frame_max_bytes']
    calls = []
    if kind in BRIDGE_CALL:
        at = start
        while at < end:
            op = mem.decode(at)
            if op.base == 'call':
                require(op.relative and not op.delayed and op.target == body, 'bridge destination')
                calls.append((at, body, own+4, 'bridge call'))
            at = op.end
        require(len(calls) == 1, 'missing body call')
        if kind in ('dict_layout_prior_output', 'text_layout_prior_output',
                    'skin_image_implicit_arguments'):
            # The temporary lookup below SP ends before the outgoing CALL.
            # Keep its complete peak in own (including interrupt exposure).
            # solve() takes max(own, call-site depth + return PC + callee).
            # A synchronous bound says nothing about nested IRQ stack demand.
            contract = frame['context_frame_contract']
            peak, edges, stops = scan(mem, start, end, set(), False)
            require(peak == own and not stops and len(edges) == 1,
                    'temporary stack bridge flow')
            site, target, live, op = edges[0]
            require((site, target) == calls[0][:2] and op == 'call'
                    and contract['C_call_return_PC_bytes'] == 4
                    and live == contract['wrapper_live_bytes_at_call'] + 4
                    and 4 < live < own, 'temporary stack bridge call depth')
            calls[0] = (site, target, live, 'bridge call')
    elif kind in BRIDGE_FALLTHROUGH:
        require(not own, 'fallthrough stack adjustment')
        calls.append((start, body, 0, 'fallthrough'))
    else:
        require(kind in LEAVES, 'unmodelled CPU operation')
    return own, calls


def solve(graph):
    """Propagate verified leaves only. Do not give recursion a guessed depth."""
    callers = defaultdict(set)
    pending, bounds = {}, {}
    for addr, row in graph.items():
        pending[addr] = {dst for _, dst, _, _ in row['calls']}
        for dst in pending[addr]:
            callers[dst].add(addr)
    ready = deque(a for a, deps in pending.items() if not deps and not graph[a]['stops'])
    while ready:
        a = ready.popleft()
        row = graph[a]
        peak = row['local']
        via = None
        for site, child, live, kind in row['calls']:
            total = live + bounds[child][0]
            if total > peak:
                peak, via = total, (site, child)
        bounds[a] = (peak, via)
        for parent in sorted(callers[a]):
            pending[parent].remove(a)
            if not pending[parent] and not graph[parent]['stops']:
                ready.append(parent)
    return bounds


def analyze(elf, kernel, profile, opcodes):
    spec = json.loads(profile.read_bytes())
    raw = kernel.read_bytes()
    ros.validate_knl(raw)
    body = raw[64:]
    with elf.open('rb') as stream:
        boundary = provider_interface.inspect(ELFFile(stream), body)
    external = {int(v['target'], 16): (name, int(v['site'], 16))
                for name, v in boundary.items()}
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    index = ros.Closure(elf, body, ops, spec)
    require(not index.dupes, 'overlapping entry points')
    special = {f['name'] for f in spec['functions'] if 'cpu_boundary' in f}
    special.update(f['name'] for f in spec['cpu_support'])
    special.add(index.clock_layout['local_continuation'])
    bridge_types = {f["name"]:f["cpu_boundary"] for f in spec["functions"] if "cpu_boundary" in f}
    c = {f['name']:index.by_name[f['name']] for f in spec['functions']}
    noreturn = {c[f['name']] for f in spec['functions'] if f.get('noreturn')}
    # Re-run the CPU-aware scheduler verifier against this exact ELF.
    checked = ros.analyze(elf, kernel, profile, opcodes)
    require(checked['kernel'] == ros.sha(raw) and checked['result'] == 'PASS', 'ROS input')
    summaries = checked['functions']
    idle, _ = iram_idle.inspect(elf)
    offset = iram_idle.LMA - BASE
    require(body[offset:offset+len(idle)] == idle, 'idle load bytes differ')
    require(c[iram_idle.NAME] == iram_idle.VMA, 'incorrect idle entry')
    graph = {}
    found = set()
    by_name = {name: addr for name, addr in c.items()}
    for addr, (name, size) in sorted(index.pc.items()):
        row = graph[addr] = dict(name=name, size=size, calls=[], stops=[], local=None)
        if name == iram_idle.NAME:
            require(size == len(idle) and addr == iram_idle.VMA, 'idle symbol extent')
            memory = Image(idle, addr, addr, addr+size, ops)
            tail = [memory.decode(x).base for x in range(0x64,0x74,2)]
            require(tail == ['ld.b','sub','bset','halt','nop','nop','nop','ret'], 'idle sequence')
            data = scan(memory, addr, addr+size, set(), False, halt=0x6a)
            require(data == (0, [], []), 'idle must use no stack or calls')
            row.update(code=ros.sha(idle), local=0)
            continue
        if addr < BASE:
            row['stops'].append((addr, 'IRAM overlay', None))
            continue
        matches = [s for lo, hi, s in index.sections if lo <= addr < addr+size <= hi]
        require(len(matches) == 1, ('unmapped code', name))
        section = matches[0]
        offset = addr-section['sh_addr']
        code = section.data()[offset:offset+size]
        require(len(code) == size and code == body[addr-BASE:addr-BASE+size],
                ('instruction bytes differ', name))
        row['code'] = ros.sha(code)
        if name in index.public and name in summaries and name not in (
                ros.ENT, *ros.EXIT, ros.SAVE, ros.SELECT, ros.IRQ_END):
            require(addr == int(checked['symbols'][name]['address'],16), 'ROS address')
            row.update(local=summaries[name]['peak'], via_ros=summaries[name]['longest'])
            continue
        contract = bridge_types.get(name)
        if contract and contract['kind'] in BRIDGE_CALL | BRIDGE_FALLTHROUGH | LEAVES:
            own, edges = bridge(index, body, addr, contract, section)
            row.update(local=own, calls=edges)
            continue
        if name.startswith(('sf_transfer_native_', 'int_transfer_native_')):
            row['stops'].append((addr, 'inside register-save boundary', None))
            continue
        if name in special:
            row['stops'].append((addr, 'CPU boundary', None))
            continue
        memory = Image(body, BASE, addr, addr+size, ops)
        try:
            halt = None
            if name == 'native_system_EnterHalt2':
                require(size == 100 and [memory.decode(i).base for i in range(addr+size-10,addr+size,2)]
                        == ['halt','nop','nop','nop','ret'], 'suspend tail')
                halt = addr+size-10
            peak, edges, stops = scan(memory, addr, addr+size, noreturn, addr in noreturn, halt)
        except ValueError as failure:
            row['stops'].append((addr, 'unclassified frame: '+str(failure), None))
            continue
        row.update(local=peak, calls=edges, stops=stops)
        for site, dst, live, kind in edges:
            if dst in external:
                symbol, expected = external[dst]
                require(kind == 'call' and site == expected, 'unapproved external edge')
                found.add(symbol)
                row['stops'].append((site, 'external provider', live))
            elif dst not in index.pc:
                row['stops'].append((site, 'unknown direct target', live))
    require(found == set(boundary), 'unobserved external caller')
    # The two words passed by the public arithmetic prologues are part
    # of the same frame. No separate call to a continuation is allowed.
    continuations = {a for a,v in graph.items() if v['name'].startswith(
        ('sf_transfer_native_', 'int_transfer_native_'))}
    require(not any(dst in continuations for row in graph.values()
                    for _,dst,_,_ in row['calls']), 'direct entry inside register frame')
    bounds = solve(graph)
    rows = {}
    for addr, row in graph.items():
        calls = [dict(at=hex(site), target=hex(dst), live=live, kind=kind)
                 for site, dst, live, kind in row['calls']]
        issues = [dict(at=hex(site), reason=reason, live=live)
                  for site, reason, live in row['stops']]
        blocked_by = sorted({hex(dst) for _,dst,_,_ in row['calls'] if dst not in bounds})
        peak, via = bounds.get(addr,(None,None))
        rows[hex(addr)] = dict(name=row['name'], bytes=row['size'], code=row.get('code'),
                own_or_ros=row['local'], peak=peak, deepest_edge=([hex(i) for i in via] if via else None),
                ros_chain=row.get('via_ros'), blockers=issues, blocked_by=blocked_by, calls=calls)
    entries = [rows[hex(v)] for v in c.values()]
    apps = {q['provider']:rows[hex(c[q['provider']])]['peak'] for q in spec['ROM_builtin_app_slots']}
    summary = dict(registered=len(entries), registered_bounded=sum(v in bounds for v in c.values()),
            all_symbols=len(graph), bounded=len(bounds), call_sites=sum(len(x['calls']) for x in graph.values()),
            direct_gaps=dict(Counter(reason for r in graph.values() for _,reason,_ in r['stops'])),
            deepest_registered=sorted(((x['peak'],x['name']) for x in entries if x['peak'] is not None),reverse=True)[:12],
            tasks={n:rows[hex(by_name[n])]['peak'] for n in TASKS}, builtin_apps=apps)
    return dict(result='SCOPED_STACK_GRAPH', summary=summary, ELF=ros.digest(elf),
                kernel=ros.digest(kernel), source_profile=ros.digest(profile), instructions=ros.sha(gzip.decompress(opcodes.read_bytes())),
                tools={p.name:ros.digest(p) for p in (Path(__file__),Path(ros.__file__),
                       Path(audit_c_stack.__file__),Path(provider_interface.__file__),
                       Path(iram_idle.__file__))},
                external=boundary, functions=rows, scope=__doc__,
                whole_system_stack_bound_proven=False, interrupt_nesting_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('elf','kernel','opcodes','out'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    data = analyze(args.elf, args.kernel, Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json', args.opcodes)
    with args.out.open('x',encoding='utf8') as output:
        json.dump(data,output,indent=2,sort_keys=True)
    print(json.dumps(data['summary'],sort_keys=True))
