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
# The four vcre_tsk entry PCs, in prepare_system_tasks creation order.
TASKS = ('native_gui_task', 'native_audio_Worker', 'native_system_IdleTask', 'native_usb_task')


def entry_summary(rows, by_name):
    """Keep unbounded tasks as None. The runtime stop loop has no task of its own."""
    def peak(name):
        row = rows[hex(by_name[name])]
        require(row['name'] == name, 'stack entry mismatch: ' + name)
        require(row['peak'] is None or not (row['blockers'] or row['blocked_by']),
                'unresolved stack entry: ' + name)
        return row['peak']

    stop = 'native_runtime_StopForever'
    return dict(tasks={name: peak(name) for name in TASKS}, terminal_entries={stop: peak(stop)})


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


def power_prefix(index, raw, addr, desc):
    """Only the first CALL belongs to the incoming task stack."""
    name, size = index.pc[addr]
    require(name == 'native_launcher_backend_audio' and size == 42 and
            desc['body'] == name + '_body', 'power entry identity')
    symbols = index.by_name
    body = symbols[desc['body']]
    stage = symbols['native_launcher_power_Stage']
    low = symbols['native_launcher_iram_EnterPower']
    require(body == addr + size and index.pc[stage][1] == 22 and low == 0x1584,
            'power entry layout')
    # cpu_boundary checks all three calls, both SP operations and the
    # separate staging leaf in the installed image, not just the prologue.
    memory = Image(raw, BASE, BASE, BASE + len(raw), index.ops)
    frame = audit_c_stack.cpu_boundary(memory, addr, addr+size, desc['kind'], body, symbols)
    state = frame['context_frame_contract']
    own = state['old_stack_local_bytes']
    pc = state['old_stack_C_call_PC_bytes']
    require(frame['context_transfer_exit_paths'] == 1 and not frame['balanced_exit_paths']
            and not state['ordinary_caller_return_claimed'] and own == 16 and pc == 4
            and frame['machine_own_frame_max_bytes'] == own, 'power task frame')
    require(state['handoff_SP'] == '0x3f80' and state['C_staging_leaf_frame_bytes'] == 0
            and state['stage_call_PC_and_iram_call_PC_slot'] == '0x3f7c'
            and memory.decode(addr+20).word == 0xa041, 'power stack switch')
    # A known transition is not a proof of the low-RAM stack bound.
    # Stop before charging either of its two calls to the caller.
    return dict(local=own, calls=[(addr+6, body, own+pc, 'call')],
                stops=[(addr+20, 'switch to IRAM stack', own)],
                transfer=dict(at=hex(addr+20), sp=state['handoff_SP'],
                              return_slot=state['stage_call_PC_and_iram_call_PC_slot'],
                              stage=hex(stage), stage_local=0, iram=hex(low),
                              destination_peak=None))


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


# Four separate ROM arrays. Each known caller has one indexed call site.
# Check the complete installed control flow, masking only relocated direct
# calls after checking each target and reference. In particular, no branch
# can enter the indexed lookup below the guard, and neither CALL.D delay
# slot modifies the target, the comparison or SP.
DICTIONARY_ROM = {
    'ClassifyPath': dict(method='Classify', table=0x22066d8, load=22, reg=10,
        guard=(10, 'jrult', 20), site=34, live=12, external={12:'ClassifyExternalPath'},
        code='f136adf17784c7ef19ebc1ca05f8f1fbbee38bc8be40e8d1d4b4067882343106'),
    'SourceCount': dict(method='Count', table=0x2206700, load=24, reg=11,
        guard=(10, 'jrult', 22), site=36, live=12, external={},
        code='35c5138e5cf57f516148733787330b17ad340b22028689578d5b729c37379cc1'),
    'OpenSource': dict(method='Open', table=0x22066b0, load=10, reg=10,
        guard=(6, 'jrugt', 48), site=28, live=16, external={54:'OpenExternalSource'},
        code='4e950309c2e0c3b40da32c9cd2aeec4cf1909bce6be220c906507183d0eb87e8'),
    'ConfigureSource': dict(method='Configure', table=0x2206688, load=16, reg=11,
        guard=(12, 'jrugt', 58), site=32, live=16,
        external={108:'ActivateBufferedSource',116:'ActivateSource'},
        code='04fc3b06f91df4e345fe25cd2fa5664c91fdebaa036041692aef923431d281ed')
}


def dictionary_code(body, ops, root, node, contract, by_name):
    """Classify, Count and Configure mask to a byte. Open compares all of
    R8 to 9 unsigned. Only 0..9 can reach the four-byte scaled load.
    """
    length = node['size']
    live = contract['live']
    site = root + contract['site']
    require(node['local'] == live-4 and node['stops'] == [(site, 'indirect call', live)],
            'dictionary indirect frame')
    expected = [(root+off, by_name['native_dictionary_'+name], live, 'call')
                for off, name in contract['external'].items()]
    require(node['calls'] == expected, 'dictionary external edges')
    raw = bytearray(body[root-BASE:root-BASE+length])
    image = Image(body, BASE, root, root+length, ops)
    for at, target, _, _ in expected:
        call = image.decode(at)
        # The decoder omits the three non-displacement bits of EXT.H.
        # Retain their reviewed values even when the target is relocated.
        ext_low = 7 if at-root in (108, 116) else 0
        require(call.base == 'call' and call.relative and not call.delayed and
                call.end == at+6 and call.target == target and call.ext[0] & 7 == ext_low,
                'dictionary direct call')
        raw[at-root:at-root+6] = bytes(6)
    require(ros.sha(raw) == contract['code'], 'dictionary dispatch instructions')
    off, kind, target = contract['guard']
    guard = image.decode(root+off)
    require(guard.base == kind and not guard.delayed and guard.target == root+target,
            'dictionary unsigned guard')
    op = image.decode(root+contract['load'])
    require(len(op.ext) == 2 and op.word & 0xfc0f == 0x6c00+contract['reg'] and
            (op.ext[0]<<19 | op.ext[1]<<6 | (op.word>>4 & 63)) == contract['table'],
            'dictionary ROM literal')
    call = image.decode(site)
    require(call.base == 'call' and not call.relative and call.delayed == (live == 16)
            and (not call.delayed or image.decode(call.end).word == 0x6037),
            'dictionary indexed call and delay')


def dictionary_dispatch(elf, body, ops, spec, graph, by_name):
    """Validate the linked arrays, their slot providers and the actual lookup
    before replacing any unresolved edge. Unknown descendants remain blocked.
    """
    prefix = 'native_dictionary_'
    methods = {}
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        symbols = image.get_section_by_name('.symtab')

        def references(section):
            rel = image.get_section_by_name('.rela'+section.name)
            require(rel and image.get_section(rel['sh_info']).name == section.name and
                    image.get_section(rel['sh_link']).name == '.symtab',
                    'dictionary relocation section')
            refs = []
            for item in rel.iter_relocations():
                symbol = symbols.get_symbol(item['r_info_sym'])
                refs.append((item['r_offset']-section['sh_addr'], item['r_info_type'],
                             symbol.name, symbol['st_value'], item['r_addend']))
            return sorted(refs)

        for suffix, c in DICTIONARY_ROM.items():
            name, method = prefix+suffix, c['method'].lower()
            root, table = by_name[name], c['table']
            node = graph[root]
            dictionary_code(body, ops, root, node, c, by_name)
            obj = prefix+method+'_methods'
            section = image.get_section_by_name('.c_'+name)
            require(section and section['sh_addr'] == root and section['sh_flags'] & 7 == 6 and
                    section.data() == body[root-BASE:root-BASE+node['size']], 'dictionary code bytes')
            operands = [(c['load'], 3, obj, table)]
            operands.extend((off, 7, prefix+callee, by_name[prefix+callee])
                            for off,callee in c['external'].items())
            require(references(section) == sorted((off+2*i, kind+i, label, value, 0)
                    for off,kind,label,value in operands for i in range(3)), 'dictionary split relocations')
            array = image.get_section_by_name('.cdata_dictionary_classify_methods'
                    if method == 'classify' else '.'+obj)
            require(array and array['sh_flags'] & 7 == 2 and array['sh_addr'] == table and
                    array.data_size == 40, 'dictionary read-only table')
            data = symbols.get_symbol_by_name(obj)
            require(data and len(data) == 1 and data[0]['st_value'] == table and data[0]['st_size'] == 40
                    and image.get_section(data[0]['st_shndx']).name == array.name, 'dictionary table symbol')
            key = 'ROM_dictionary_'+('' if method == 'open' else method+'_')+'method_slots'
            slots = spec[key]
            require(len(slots) == 10, 'dictionary slot count')
            providers = []
            refs = []
            for index, slot in enumerate(slots):
                label = prefix+c['method']+'Builtin'+str(index)
                address = by_name[label]
                require(slot['index'] == index and int(slot['address'],16) == table+4*index and
                        slot['provider'] == graph[address]['name'] == label, 'dictionary slot provider')
                refs.append((index*4, 2, label, address, 0))
                providers.append(address)
            require(references(array) == refs, 'dictionary slot relocations')
            require(array.data() == body[table-BASE:table-BASE+40] ==
                    b''.join(pc.to_bytes(4, 'little') for pc in providers), 'dictionary ROM table words')
            methods[root] = (root+c['site'], table, c['live'], providers)
    for root, (site, _, live, providers) in methods.items():
        node = graph[root]
        node['stops'].clear()
        node['calls'].extend((site, pc, live, 'ROM dictionary method') for pc in providers)
    return methods


def dictionary_paths(methods, rows, bounds):
    for root, (site, table, live, providers) in methods.items():
        cases = []
        for i, pc in enumerate(providers):
            peak = bounds[pc][0] if pc in bounds else None
            cases.append(dict(index=i, target=hex(pc), name=rows[hex(pc)]['name'],
                              callee_peak=peak, from_entry=None if peak is None else live+peak))
        rows[hex(root)]['rom_dispatch'] = dict(site=hex(site), table=hex(table), live=live,
            cases=cases, scope='One built-in branch per index, excludes the separate external path.')


def cbi_state_writes(body, ops, rows, state, usb):
    """Check reset and handler stores. The dispatch proof permits every byte,
    including intervening writes from outside these paths.
    """
    # Each tuple binds the base load, constant, and byte store. Reviewed
    # instruction spans keep both registers live up to their specific store.
    # The reset CALL within the first span is checked separately below.
    writers = (
        ('native_usb_bus_reset', ((0,30),(36,216)),
         '7870a010d4975064303c34084baeaf84e433f7d977bac883bbbcdb67cddc9cfe',
         ((2,1,202,10,212,2),)),
        ('native_usb_cbi_status_start', ((0,46),(126,152)),
         '305fe143513ebfcb98701759e27209dcdb684e8b22f4c7bc1bb90ffcdbf62a23',
         ((36,12,34,11,42,1), (138,11,136,10,148,3))),
        ('native_usb_cbi_status_wait', ((0,42),(136,212)),
         '6dbc60530902bde82bd1f6c767c230d7febc663836072c05f5d8e27fce7b7d44',
         ((18,11,36,10,38,2), (138,12,136,11,208,0))))
    evidence = []
    for name, spans, digest, stores in writers:
        pc, exact, literal, call = usb.instruction(body, ops, rows, name)
        start = pc - BASE
        require(ros.sha(b''.join(body[start+a:start+b] for a,b in spans)) == digest,
                'CBI writer instructions ' + name)
        if name == 'native_usb_bus_reset':
            call(30, 'native_usb_trace_noop')
            noop = usb.named(rows, 'native_usb_trace_noop') - BASE
            require(body[noop:noop+2] == bytes.fromhex('4006'), 'CBI reset trace must return')
        memory = Image(body, BASE, pc, pc+rows[hex(pc)]['bytes'], ops)
        for load, base, const, reg, off, value in stores:
            literal(load, base, state-0x34)
            exact(const, 0x6c00 + 16*value + reg)
            store = memory.decode(pc+off)
            require(store.ext == (0x34,) and store.word == 0x3400 + 16*base + reg,
                    'CBI state byte destination')
            evidence.append(dict(writer=name, at=hex(pc+off), value=value))
    return evidence


def cbi_paths(elf, body, ops, spec, rows, graph):
    """Solve the guarded CBI edge only. Preserve the ordinary unresolved
    call and the unknown task peak for a still-invalid byte after HALT.
    """
    # usb_endpoint_stack and usb_stack also use linked_stack as their
    # generic scanner. Import their pure guards after module initialization.
    import usb_endpoint_stack as usb
    guard = usb.guard(elf, body, ops, spec, rows)
    state = int(guard['state'],16)
    writes = cbi_state_writes(body, ops, rows, state, usb)
    step = usb.named(rows, usb.usb.STEP)
    poll = usb.named(rows, usb.POLL)
    task = usb.named(rows, usb.usb.TASK)
    halt = usb.named(rows, 'native_usb_halt3')
    site = int(guard['lookup'],16)
    root = graph[step]
    require(root['stops'] == [(site,'indirect call',12)] and
            root['calls'] == [(step+16,halt,12,'call')] and
            rows[hex(step)]['peak'] is None, 'CBI unresolved edge')
    # Distinguish the poller read from both byte loads in cbi_step. The
    # first comparison uses R1 and branches over HALT and the reload.
    mem = Image(body, BASE, step, step+46, ops)
    branch = mem.decode(step+12)
    require(branch.base == 'jrult' and not branch.delayed and branch.target == step+24
            and mem.decode(step+8).word == mem.decode(step+22).word == 0x2401
            and mem.decode(step+10).word == 0x6821 and mem.decode(step+40).word == 0x0600,
            'CBI first-byte guard')
    # A return from this specific HALT sequence retains the state address
    # in R0. It does not guarantee the contents of the reloaded byte.
    require(body[halt-BASE:halt-BASE+8] == bytes.fromhex('8000800080004006')
            and rows[hex(halt)]['bytes'] == 8, 'CBI HALT register preservation')
    parent = [c for c in graph[task]['calls'] if c[1] == poll]
    require(len(parent) == 1 and parent[0][2:] == (96,'call') and
            (int(guard['direct'],16),step,4,'call') in graph[poll]['calls'],
            'CBI task and poll call depths')
    task_live = parent[0][2]
    plans = []
    for value in (0,1):
        case = guard['valid'][value]
        target = int(case['pc'],16)
        require(graph[target]['name'] == case['name'], 'CBI handler owner')
        for reload in (False,True):
            # In this projection the sole indirect branch has an exact
            # target. Do not remove any blockers in the real graph.
            calls = root['calls'][:] if reload else []
            calls.append((site,target,12,'guarded call'))
            subgraph = {step:dict(root, calls=calls, stops=[]),
                        target:graph[target], halt:graph[halt]}
            require(all(c[1] in subgraph for node in subgraph.values() for c in node['calls']),
                    'CBI handler closure')
            bounds = solve(subgraph)
            require(step in bounds and bounds[step][0] == case['from_step']
                    and 4+bounds[step][0] == case['from_poll'], 'CBI path cost')
            plans.append(dict(first=[2,255] if reload else [value,value],
                              reload=value if reload else None, target=case['pc'], name=case['name'],
                              live=12, handler_peak=bounds[target][0], from_step=bounds[step][0],
                              from_poll=case['from_poll'], from_task=task_live+case['from_poll']))
    proof = dict(site=hex(site), table=guard['table'], state=guard['state'], writes=writes,
                 task_call=hex(parent[0][0]), poll_guard=guard['guard'], first_read=hex(step+8),
                 reload=hex(step+22), paths=plans, skipped_poll_byte=guard['skipped'],
                 unresolved=dict(first=[2,255], reload=[2,255], target=None, peak=None),
                 scope='Only this synchronous dispatch segment. Reads may differ. No task or interrupt bound.')
    return hex(step), proof, (usb, usb.usb, usb.fs)


# Mutable SDK objects. These are conditional edges only. Do not delete
# the real indirect calls, even for a path with a known leaf method.
SLIDER_METHODS = (
    'Dispose', 'GetLineSize', 'SetLineSize', 'GetPageSize', 'SetPageSize',
    'GetRangeMax', 'GetRangeMin', 'GetRange', 'SetRangeMin', 'SetRangeMax',
    'SetRange', 'GetSelection', 'SetSelection', 'GetChannelRect', 'GetThumbRect',
    'GetPos', 'SetPos', 'GetNumTics', 'GetTicArray', 'GetTic', 'GetTicPos',
    'SetTic', 'SetTicFreq', 'GetBuddy', 'SetBuddy', 'ClearSelection', 'VerifyPos',
    'ClearTics', 'Enable', 'Disable')
# Each triple gives the method load, the CALL and the byte offset in tagSliderCtrl.
SLIDER_SITES = {
    'native_settings_OptionsProc': (
        (978,982,172), (1008,1012,108), (1110,1114,168), (1718,1722,168),
        (2128,2132,108), (2342,2346,172), (2386,2390,172), (2566,2574,148),
        (2596,2600,172), (2628,2640,148), (2670,2674,172), (2960,2964,148),
        (2974,2978,172), (2988,2992,116)),
    'native_mp3_WindowProc': (
        (712,716,148), (726,738,172), (2108,2114,172), (2172,2176,224),
        (2698,2702,108), (2714,2718,108), (3108,3112,148), (3122,3126,172),
        (3034,3140,220), (3136,3140,224), (3290,3294,172)),
    'native_mp3_ExecuteButton': (
        (1624,1628,108), (1652,1656,108), (2138,2148,148), (2172,2178,172),
        (2202,2206,224), (2288,2292,148), (2302,2314,172)),
    'native_mp3_Command': ((198,212,148), (222,226,172), (236,240,220), (392,396,224), (562,566,220)),
    'refresh_volume': ((28,32,172),),
    'reset_seek': ((22,26,148), (36,40,172), (50,54,224)),
    'player_set_range': ((86,96,148), (120,126,172))
}


def slider_install(elf, body, ops, rows, named):
    """Check the 228-byte allocation and successful return of R0 via R4.
    The only branch over installation is the zero-result path at +268.
    """
    name = 'native_settings_CreateSlider'
    pc = named(name)
    raw = body[pc-BASE:pc-BASE+768]
    require(rows[hex(pc)]['bytes'] == 768 and raw[760:].hex() == '042e0e8043024006',
            'slider return')
    code = Image(body, BASE, pc, pc+768, ops)
    prefix = bytearray(raw[:452])
    expected = []
    for off, target in ((16,'native_runtime_malloc'), (138,'native_gui_CreateWindowEx')):
        op = code.decode(pc+off)
        require(op.relative and op.base == 'call' and not op.delayed and op.target == named(target)
                and op.end == pc+off+6, 'slider creation call')
        prefix[off:off+6] = bytes(6)
        expected.extend((off+2*j,7+j,target,op.target,0) for j in range(3))
    require(ros.sha(prefix) == '7c25dcc42cba0118807479cfab9e5843ee1a62ca672f3e07cb6f8d63d2fc44a5',
            'slider allocation and control flow')
    slots = {}
    for index, method in enumerate(SLIDER_METHODS):
        name = 'native_settings_Slider'+method
        slot = 108+4*index
        off = 452 if not index else 460+10*index
        store = 466+10*index
        load = code.decode(pc+off)
        put = code.decode(pc+store)
        require(load.word & 0xfc0f == 0x6c0a and len(load.ext) == 2 and
                (load.ext[0]<<19 | load.ext[1]<<6 | (load.word>>4 & 63)) == named(name),
                'slider provider address')
        # The first three arithmetic instructions retain R0 and R10.
        if index == 0:
            require(raw[458:466].hex() == 'b522856434c0053c', 'slider setup gap')
        require(put.word == 0x3c0a and put.ext == (slot,) and put.end == pc+store+4,
                'slider slot store')
        expected.extend((off+2*j,3+j,name,named(name),0) for j in range(3))
        slots[slot] = dict(method=method, name=name, target=hex(named(name)), store=hex(pc+store))
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        section = image.get_section_by_name('.c_native_settings_CreateSlider')
        reloc = image.get_section_by_name('.rela.c_native_settings_CreateSlider')
        require(section and section['sh_addr'] == pc and section.data() == raw and reloc and
                image.get_section(reloc['sh_info']).name == section.name, 'slider linked section')
        sym = image.get_section(reloc['sh_link'])
        actual = []
        for r in reloc.iter_relocations():
            dest = sym.get_symbol(r['r_info_sym'])
            actual.append((r['r_offset']-pc,r['r_info_type'],dest.name,dest['st_value'],r['r_addend']))
        require(sorted(actual) == expected, 'slider split references')
    return slots


def slider_edges(body, ops, rows, named, name, slots):
    pc = named(name)
    row = rows[hex(pc)]
    end = pc + row['bytes']
    image = Image(body, BASE, pc, end, ops)
    at, instructions, branches = pc, {}, defaultdict(list)
    while at < end:
        op = image.decode(at)
        instructions[at] = op
        require(op.base != 'jp' or op.relative, 'slider computed jump')
        if op.relative and op.base != 'call':
            branches[op.target].append(at)
        at = op.end
    delay = {op.end for op in instructions.values() if op.delayed}
    sites = SLIDER_SITES[name]
    live = {int(i['at'],16):i['live'] for i in row['blockers'] if i['reason'] == 'indirect call'}
    require(at == end and set(live) == {pc+call for _,call,_ in sites} and
            len(live) == len(row['blockers']), 'slider call coverage')
    paths = []
    for load, call, slot in sites:
        start, site = pc+load, pc+call
        require(start in instructions and site in instructions, 'slider instruction boundary')
        take, use = instructions[start], instructions[site]
        base, reg = (take.word>>4)&15, take.word&15
        require(start not in delay and reg not in (base,6) and take.word & 0xff00 == 0x3000 and take.ext == (slot,) and
                use.word in (0x600+reg,0x700+reg) and not use.ext, 'slider method load and use')
        # One shared CALL selects Enable via JP or Disable via fallthrough.
        shared = name == 'native_mp3_WindowProc' and call == 3140
        require(branches[site] == ([pc+3038] if shared else []), 'slider shared incoming edges')
        pos = take.end
        if shared and slot == 220:
            jump = instructions[pos]
            require(not branches[pos] and jump.base == 'jp' and not jump.delayed and
                    jump.target == site and pos == pc+3038, 'slider enable jump')
            pos = site
        receiver = base
        limit = instructions[use.end].end if use.delayed else use.end
        while pos < limit:
            if pos == site:
                pos = use.end
                continue
            op = instructions[pos]
            # Straight-line argument preparation only. No other control
            # transfer may enter this sequence after the method load.
            require(not branches[pos] and op.base in ('ld.w','ld.ub'), 'slider load path')
            if op.word & 0xfc00 == 0x5c00:
                pass  # outgoing stack word, no register definition
            elif op.word == 0x2e06+16*receiver and not op.ext and pos < site:
                receiver = 6
            else:
                require(op.text.startswith(('ld.w %r','ld.ub %r')) and op.word & 15 not in (reg,receiver),
                        'slider receiver or target clobbered')
            pos = op.end
        require(receiver == 6 and pos == limit, 'slider first argument')
        target = slots[slot]['target']
        peak = rows[target]['peak']
        paths.append(dict(load=hex(start), site=hex(site), slot=slot, target=target,
            live=live[site], callee_peak=peak, from_entry=None if peak is None else live[site]+peak))
    return paths


def slider_paths(elf, body, ops, rows):
    def named(name):
        matches = [int(a,16) for a,r in rows.items() if r['name'] == name]
        require(len(matches) == 1, 'slider symbol '+name)
        return matches[0]
    slots = slider_install(elf, body, ops, rows, named)
    paths = {name:slider_edges(body,ops,rows,named,name,slots) for name in SLIDER_SITES}
    return dict(constructor=hex(named('native_settings_CreateSlider')),
                slots={str(k):v for k,v in slots.items()}, consumers=paths,
                scope='Per call path only. Assumes a live factory-created slider with intact method fields. '
                      'No guarantee for SDK overrides, stale receivers or unresolved callee descendants.')



# The stored methods are tails of TextCharsetOps and prefixes of TextFontOps.
# Addresses in this table are ROM load addresses, not writable runtime objects.
FONT_PROVIDERS = {
    'iso': (0x2252ab4, (
        'native_gui_text_ISOCharLength',
        'native_gui_text_ISOCharOffset',
        'native_gui_text_ISOCharCount',
        'native_gui_font_ISOMatches',
        'native_gui_text_ISOSubstring',
        'native_gui_text_ISONextWord',
        'native_gui_text_ISOPosition',
    )),
    'gb2312': (0x2252ae4, (
        'native_gui_text_GB2312CharLength',
        'native_gui_text_GB2312CharOffset',
        'native_gui_text_DBCSCharCount',
        'native_gui_font_GB2312Matches',
        'native_gui_text_GB2312Substring',
        'native_gui_text_DBCSNextWord',
        'native_gui_text_GB2312Position',
    )),
    'gbk': (0x2252b14, (
        'native_gui_text_GBKCharLength',
        'native_gui_text_GBKCharOffset',
        'native_gui_text_DBCSCharCount',
        'native_gui_font_GBKMatches',
        'native_gui_text_GBKSubstring',
        'native_gui_text_DBCSNextWord',
        'native_gui_text_GBKPosition',
    )),
    'raw': (0x2252b48, (
        'native_gui_text_RawCharWidth',
        'native_gui_text_RawStringWidth',
        'native_gui_text_RawWidth',
        'native_gui_text_RawWidth',
        'native_gui_text_RawHeight',
        'native_gui_text_RawSize',
        'native_gui_text_RawHeight',
        'native_gui_text_RawDescent',
        'native_gui_text_RawBitmapSize',
        'native_gui_text_RawMaxBitmapSize',
        'native_gui_text_RawBitmap',
    )),
    'vbf': (0x2252cb8, (
        'native_gui_vbf_CharWidth',
        'native_gui_vbf_StringWidth',
        'native_gui_vbf_AverageWidth',
        'native_gui_vbf_MaxWidth',
        'native_gui_vbf_Height',
        'native_gui_vbf_Size',
        'native_gui_vbf_Ascent',
        'native_gui_vbf_Descent',
        'native_gui_vbf_BitmapSize',
        'native_gui_vbf_MaxBitmapSize',
        'native_gui_vbf_Bitmap',
    )),
}
FONT_GROUPS = {'registered': ('iso','gbk'), 'charset': ('iso','gb2312','gbk'), 'font': ('raw','vbf')}

# Audited consumer bodies, with direct calls canonicalized by symbol.
# Each tuple describes the method load, CALL, receiver family and SDK byte offset.
# Include the raw constructor to retain evidence for both typed field writes.
FONT_SITE_PROOF = {
    'match_font': (
        'b4637fb2ac023e0f131bfccf282ab0a248fc92b8ed19b6e090ce3d187576b6bd',
        ((334, 344, 'font', 20), (452, 462, 'font', 20))),
    'native_gui_font_Create': (
        '69e775eace8ac03647b951febb6487714bd9b6878e2e1e7041d8cfb15d53630b',
        ((310, 314, 'font', 16), (332, 336, 'font', 16), (358, 362, 'font', 28), (378, 382, 'font', 28))),
    'native_gui_GetMaxFontWidth': (
        '01f68912f76a49ba7ad1f53d944d49ad83c031e72a527fae1f59a5e05f294bfc',
        ((34, 38, 'font', 12), (54, 58, 'font', 12))),
    'native_gui_text_WordWidth': (
        '38341767f91d87da4a37edbbda72e1b67a2a8c1c8073d6880834249dd760f47b',
        ((44, 48, 'charset', 44), (74, 80, 'charset', 36), (106, 112, 'charset', 40), (126, 138, 'font', 4))),
    'native_gui_GetTextMCharInfo': (
        '8f5249b3922446feead90a67c9b706c1de29b1af078b38f9f692a1ce4732f2bf',
        ((38, 42, 'charset', 20), (56, 60, 'charset', 20))),
    'native_gui_GetTextWordInfo': (
        '33cd89fb75972413d382973543044e404abdb9e333c0217551b320b9473d4cbc',
        ((52, 56, 'charset', 44), (90, 94, 'charset', 36), (142, 146, 'charset', 40))),
    'native_gui_GetFirstMCharLen': (
        '493c74c800874a0421f7d198f9c46a4a5199170e8858a5d06f8333c4ddc9bf24',
        ((24, 28, 'charset', 20), (42, 46, 'charset', 20))),
    'native_gui_GetFirstWord': (
        '7e8ce9634828b72237a7b92710a0f8d39d54ec7d6dd2e14d6e771bbadfc61618',
        ((30, 34, 'charset', 44), (62, 66, 'charset', 36), (82, 86, 'charset', 40))),
    'native_gui_font_FindCharset': (
        '3d3e94abdfb83bd69f31ffbc8cf513103021443281cdcb30ba3f8f0d6ea842d6',
        ((26, 30, 'registered', 32),)),
    'native_gui_DoesSupportCharset': (
        '66c6f1498bf87e3aa0f5008b53e4d029a99fa451e6d07218fb4d35435027c251',
        ((38, 44, 'registered', 32),)),
    'native_gui_font_SetDefaultCharset': (
        '5d650a4645fae57e5b7331a98d47690fc4b25df872d5d7134089e3dc31d40c10',
        ((40, 46, 'registered', 32),)),
    'native_gui_text_RawStringWidth': (
        '8bbc9287fb9b77916aaae3ca4ddf58af00c271557be8eed2ba22d9e58c4522ac',
        ((12, 16, 'charset', 28),)),
    'native_gui_font_InitRawFonts': (
        '19b435503915fd58406d8567d2749364dabc36cde34970fd177c0e2a7521ed3a',
        ()),
}

def font_install(elf, body, named):
    """Pair the boot-copy source with the SDK receiver address and ABS32 methods."""
    delta = 0x2380000 - 0x225270c
    registry = 0x2252b30
    expected = {}
    ram = {}
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        rom = image.get_section_by_name('.native_after_runtime')
        rel = image.get_section_by_name('.rela.native_after_runtime')
        require(rom and rom['sh_flags'] == 2 and rel and
                image.get_section(rel['sh_info']).name == rom.name, 'font boot section')
        symbols = image.get_section(rel['sh_link'])
        def storage(name, address, size, section):
            matches = symbols.get_symbol_by_name(name)
            require(matches and len(matches)==1 and matches[0]['st_value']==address and
                    matches[0]['st_size']==size and
                    image.get_section(matches[0]['st_shndx']).name==section, 'font storage '+name)
        def boot(name, address, contents):
            storage('native_boot_'+name, address, len(contents), rom.name)
            offset = address - rom['sh_addr']
            require(rom.data()[offset:offset+len(contents)] == contents ==
                    body[address-BASE:address-BASE+len(contents)], 'font boot words '+name)
        for key,(start,methods) in FONT_PROVIDERS.items():
            charset = key in FONT_GROUPS['charset']
            ram[key] = start + delta - (20 if charset else 0)
            words = bytearray()
            for i,name in enumerate(methods):
                target = named(name)
                expected[start+4*i] = (2,name,target,0)
                words.extend(target.to_bytes(4,'little'))
            boot('calls_'+key, start, words)
        for name,addr,size in (('native_gui_font_charsets', registry+delta, 8),
                               ('native_gui_font_raw_ops', ram['raw'], 68),
                               ('native_gui_vbf_methods', ram['vbf'], 68)):
            storage(name, addr, size, '.bss.'+name)
        registered = b''.join(ram[k].to_bytes(4,'little') for k in FONT_GROUPS['registered'])
        boot('init_charsets', registry, registered+bytes(16))
        actual = {}
        for entry in rel.iter_relocations():
            a = entry['r_offset']
            if registry <= a < registry+24:
                raise ValueError('font registry is fixed-address data')
            if a in expected:
                require(a not in actual, 'duplicate font relocation')
                dest = symbols.get_symbol(entry['r_info_sym'])
                actual[a] = (entry['r_info_type'],dest.name,dest['st_value'],entry['r_addend'])
        require(actual==expected, 'font callback references')
    return dict(registry=hex(registry+delta), registered=list(FONT_GROUPS['registered']),
                tables={key:hex(value) for key,value in ram.items()}, verified_words=len(expected))


def font_consumer(body, ops, graph, pc):
    node = graph[pc]
    digest, sites = FONT_SITE_PROOF[node['name']]
    image = Image(body, BASE, pc, pc+node['size'], ops)
    control = bytearray(body[pc-BASE:pc-BASE+node['size']])
    # No masking of literal data, branch conditions, delay slots, or stores.
    for site, dst, _, kind in sorted(node['calls']):
        op = image.decode(site)
        off = site-pc
        require(kind=='call' and op.relative and op.base=='call' and op.end==site+6 and
                op.target==dst and dst in graph, 'font direct call')
        control[off:off+6] = bytes(6)
        control.extend(('%d/%d/%s\n'%(off,op.delayed,graph[dst]['name'])).encode())
    require(ros.sha(control)==digest, 'font installed receiver flow '+node['name'])
    live = node['local']+4
    require(sorted(node['stops'])==[(pc+call,'indirect call',live) for _,call,_,_ in sites],
            'font indirect coverage')
    for load,call,group,offset in sites:
        take = image.decode(pc+load)
        use = image.decode(pc+call)
        reg = take.word & 15
        require(take.word & 0xff00 == 0x3000 and take.ext == (offset,) and
                use.word in (0x600+reg,0x700+reg) and not use.ext, 'font method reference')
        index = (offset - (0 if group=='font' else 20))//4
        targets = sorted({FONT_PROVIDERS[k][1][index] for k in FONT_GROUPS[group]})
        yield dict(site=hex(pc+call), load=hex(pc+load), group=group, slot=offset,
                   live=live, targets=targets)


def font_paths(elf, body, ops, rows, graph):
    """Keep the open SDK graph unchanged. Narrow only intact built-in receivers."""
    addresses = defaultdict(list)
    for pc,node in graph.items():
        addresses[node['name']].append(pc)
    def named(name):
        require(len(addresses[name])==1, 'font symbol '+name)
        return addresses[name][0]
    installation = font_install(elf, body, named)
    overlay = graph.copy()
    paths = {}
    for name in FONT_SITE_PROOF:
        pc = named(name)
        sites = list(font_consumer(body, ops, graph, pc))
        if not sites:
            continue
        paths[name] = sites
        calls = list(graph[pc]['calls'])
        for site in sites:
            for target in site['targets']:
                calls.append((int(site['site'],16),named(target),site['live'],'font'))
        overlay[pc] = dict(graph[pc], calls=calls, stops=[])
    bounds = solve(overlay)
    additional = {hex(pc):dict(name=graph[pc]['name'], peak=peak,
                                deepest_edge=[hex(i) for i in via] if via else None)
                  for pc,(peak,via) in bounds.items() if rows[hex(pc)]['peak'] is None}
    return dict(installation=installation, consumers=paths, additional_bounds=additional,
                scope='Conditional synchronous paths after the standard boot copy. Requires live '
                      'built-in raw/VBF objects, unchanged registered raw records and intact method '
                      'tables. No SDK replacement, pre-init access, IRQ or whole-task bound.')



# Immutable callback fragments reconstructed in boot_callback_tables.c.
# Key, ROM source, receiver and first byte within its RAM record.
BLIT_TABLES = {
    'framebuffer': (0x225272c, 'driver', 16, (
        'native_gui_fb2_Open',
        'native_gui_fb2_SetPalette',
        'native_gui_fb2_GetPalette',
        'native_gui_fb2_DrawPixel',
        'native_gui_fb2_ReadPixel',
        'native_gui_fb2_DrawHLine',
        'native_gui_fb2_PutHLine',
        'native_gui_fb2_GetHLine',
        'native_gui_fb2_DrawVLine',
        'native_gui_fb2_PutVLine',
        'native_gui_fb2_GetVLine',
        'native_gui_fb2_Blit',
        'native_gui_fb2_PutBox',
        'native_gui_fb2_GetBox',
        'native_gui_fb2_PutBoxMask',
        'native_gui_fb2_CopyBox',
        'native_gui_fb_MapColor',
        'native_gui_fb2_PutImageArea',
    )),
    'gal_properties': (0x22527e8, 'gal', 28, (
        'native_gui_gal_BytesPerPixel',
        'native_gui_gal_BitsPerPixel',
        'native_gui_gal_Width',
        'native_gui_gal_Height',
        'native_gui_gal_Colors',
        'native_gui_gal_AllocateGC',
        'native_gui_gal_FreeGC',
    )),
    'gal_draw': (0x2252808, 'gal', 60, (
        'native_gui_gal_EnableClipping',
        'native_gui_gal_DisableClipping',
        'native_gui_gal_SetClipping',
        'native_gui_gal_GetClipping',
        'native_gui_gal_GetBgColor',
        'native_gui_gal_SetBgColor',
        'native_gui_gal_GetFgColor',
        'native_gui_gal_SetFgColor',
        'native_gui_gal_MapColor',
        'native_gui_gal_UnmapPixel',
        'native_gui_gal_PackColors',
        'native_gui_gal_UnpackPixels',
        'native_gui_gal_GetPalette',
        'native_gui_gal_SetPalette',
        'native_gui_gal_SetColorfulPalette',
        'native_gui_gal_BoxSize',
        'native_gui_gal_FillRect',
        'native_gui_gal_PutBox',
        'native_gui_gal_GetBox',
        'native_gui_gal_PutBoxMask',
        'native_gui_gal_ScaleBox',
        'native_gui_gal_CopyBox',
        'native_gui_gal_CrossBlit',
        'native_gui_gal_DrawHLine',
        'native_gui_gal_PutHLine',
        'native_gui_gal_GetHLine',
        'native_gui_gal_DrawVLine',
        'native_gui_gal_PutVLine',
        'native_gui_gal_GetVLine',
        'native_gui_gal_DrawPixel',
        'native_gui_gal_GetPixel',
        'native_gui_gal_DrawCircle',
        'native_gui_gal_DrawLine',
        'native_gui_gal_DrawRect',
        'native_gui_gal_DrawEllipse',
        'native_gui_gal_DrawEllipseArc',
        'native_gui_gal_FillEllipseArc',
        'native_gui_gal_DrawArc',
        'native_gui_gal_PutImageArea',
        'native_gui_gal_PutSubImageArea',
    )),
    'gc_lifetime': (0x22528f0, 'gc', 72, (
        'native_gui_gc_Open',
        'native_gui_gc_Close',
    )),
    'gc_mem': (0x2252900, 'gc', 88, (
        'native_gui_gc_AllocateMemGC',
        'native_gui_gc_MapMemGC',
        'native_gui_gc_FreeMemGC',
        'native_gui_gc_ClipPoint',
        'native_gui_gc_FillRect',
    )),
}

# Audited instruction bodies are canonicalized only at verified direct CALLs.
# (field selection, CALL, receiver, byte offset). A CALL can have multiple
# incoming arms. GetGDCapability uses three ADDs before the shared LD.W.
BLIT_SITES = {
    'native_gui_gc_Open': (
        'f6651a9771237ba4e328ae65a24613403039e72df22678ce06031f94853f0b7f',
        ((16, 20, 'driver', 16),)),
    'native_gui_gc_AllocateMemGC': (
        '04b3c13d266f6934deaa8c7191adeb2311a154584810dc470af2d506a7d006ce',
        ()),
    'native_gui_gal_InitOutput': (
        '1b422117785f6446bf6729f506eab1d7128b4f2e39cf38bc7196681d3c87790b',
        ((24, 28, 'gc', 72),)),
    'native_gui_gal_AllocateGC': (
        '1e1b475ab4ac2c47ea128d010adcfdd85fb76ffce4e14096bd61db94b1560f70',
        ((12, 16, 'gc', 88), (106, 130, 'gc', 92), (146, 150, 'gc', 96))),
    'native_gui_gal_FreeGC': (
        '534bc577ef29ef4ae2d2000e88ff8da64a62e626f6222f8877ae47cc5bc84376',
        ((26, 30, 'gc', 96),)),
    'native_gui_gal_MapColor': (
        'da05e78107ea6dfceebc388db835ad63febb9282115398721ed0d0daa8900702',
        ((2, 10, 'gc', 160),)),
    'native_gui_gal_GetPalette': (
        'a1a202ca56a14acd3035a655cf431e4937c500d7b6123aaa50a0d3080d981a4f',
        ((2, 6, 'gc', 84),)),
    'native_gui_gal_SetPalette': (
        '6e46a8ee9cf54fd9dd48218e2af3a0872f23df79cd129b66871d44a76b32e4d5',
        ((2, 6, 'gc', 80),)),
    'native_gui_gal_SetColorfulPalette': (
        'fcedc029299e88a3fbb0e5b3ba57894384b642dc52eed3b679d6045351b77842',
        ((240, 246, 'gc', 80),)),
    'native_gui_gal_PutBox': (
        '45b5fe1dfc6a2f537f5b48ef03c8f1a0db844ed075ad3622f15243e9906aa606',
        ((68, 88, 'gc', 144),)),
    'native_gui_gal_GetBox': (
        '481d0af653abdba5d368b23f98059bb97d191be1e4cf47c20d0546c98004f710',
        ((196, 208, 'gc', 148),)),
    'native_gui_gal_PutBoxMask': (
        'ac06aa1c358f2ae72d2d221907ab4b73cadf33e20e988b470c61e94909539110',
        ((68, 92, 'gc', 152),)),
    'native_gui_gal_CopyBox': (
        '1159f26841b39ef940d4c69e0ee57698aba4d935f3c8b98b3e31732993c68faa',
        ((60, 82, 'gc', 156),)),
    'native_gui_gal_CrossBlit': (
        'af78be316196cef4bcd7d12a8fb14d375cb76b3e3bcd2b229e83d92711c8c551',
        ((76, 100, 'gc', 140),)),
    'image_area': (
        '1788bd903019ffe9a4f65c6907edf2bcef9bc9ad675bba8d8c61f42ef9a093c4',
        ((294, 314, 'gc', 164),)),
    'native_gui_PutSavedBoxOnDC': (
        '1946dcab4ee123e50add35772ad01ae481deae85660e0684f1242950dedfb44e',
        ((232, 260, 'gal', 68), (264, 284, 'gal', 128))),
    'native_gui_SaveScreenBox': (
        '6e442cdc0c9e5949de7b30e2a12f4c60e59bdc6f8644f592d691dab22423600e',
        ((22, 32, 'gal', 132),)),
    'native_gui_PutSavedBoxOnScreen': (
        '407f73418c78cc9ace841b5883d62b1613e3b4bc356a727829e353356460a734',
        ((32, 44, 'gal', 68), (52, 66, 'gal', 128))),
    'native_gui_FillBoxWithBitmap': (
        '0a97634a32e5d140c2bd5755494d251bb9f4fd28b07a9fb4d50e573a7e60c82f',
        ((306, 314, 'gal', 28), (342, 368, 'gal', 140), (406, 434, 'gal', 68), (448, 484, 'gal', 136), (464, 484, 'gal', 128))),
    'native_gui_FillBoxWithBitmapPart': (
        '028e83be25044a4904b3c474ee1d67826e15cece29ea6933862c38c60673d589',
        ((54, 62, 'gal', 28), (320, 346, 'gal', 140), (454, 482, 'gal', 68), (496, 534, 'gal', 136), (512, 534, 'gal', 128))),
    'native_gui_BitBlt': (
        'd842b87187137a25bfd573b184f940bc63da16365144fb3a0f6ac247c56d8549',
        ((302, 332, 'gal', 68), (336, 368, 'gal', 148))),
    'native_gui_PutImageArea': (
        '3ae027a6a4d9fc190e599a0886fd056db34e4c42bae872256e1517337872efb2',
        ((276, 304, 'gal', 68), (308, 328, 'gal', 212))),
    'native_gui_PutSubImageArea': (
        '6f46c8157f90febed0ff12bd59517919fdd5de02d5ec9e9f35f6a81238d92dd5',
        ((240, 268, 'gal', 68), (272, 300, 'gal', 216))),
    'native_gui_CreateCompatibleDC': (
        '40c8a4051a09ac5a9e103982e67eb55816a18ecc4c81ca33eaeef9d4f6841480',
        ((44, 52, 'gal', 28), (56, 94, 'gal', 48))),
    'native_gui_internal_CreateCompatibleDCWithBuffer': (
        'd0c347230aabc5c6902dad66ae49673317c0667c604e18653d4425384bd62f8c',
        ((78, 96, 'gal', 48),)),
    'native_gui_DeleteCompatibleDC': (
        '6a1a609e2eb97aa273808a48c0a6a298d2501ba1ba22ace665a12a91a5385906',
        ((26, 34, 'gal', 52),)),
    'native_gui_internal_DeleteCompatibleDCWithBuffer': (
        'fc8e92f600ae9c6bac3e576fc313ecb71a2ff3c8315521ec9ec87849e99314da',
        ((34, 42, 'gal', 52),)),
    'native_gui_GetGDCapability': (
        'f7a9d564c8b738f8326011db92a1a26f58e49117a020da741d46cc185462027f',
        ((48, 82, 'gal', 36), (60, 82, 'gal', 44), (74, 82, 'gal', 40), (104, 118, 'gal', 32), (110, 118, 'gal', 28))),
}

def blit_install(elf, body, named):
    """Check the boot method sources, relocation identities and destination offsets."""
    records = {'driver':('native_gui_fb2_driver',0x2380010,88),
               'gal':('native_gui_output_template',0x23800c0,220),
               'gc':('native_gui_physical_gc_template',0x238019c,168)}
    expected, slots = {}, {}
    with elf.open('rb') as stream:
        image = ELFFile(stream)
        rom = image.get_section_by_name('.native_after_runtime')
        rel = image.get_section_by_name('.rela.native_after_runtime')
        require(rom and rom['sh_flags']==2 and rel and
                image.get_section(rel['sh_info']).name==rom.name, 'display boot section')
        tab = image.get_section(rel['sh_link'])
        def check(name, address, size, section=None):
            matches = tab.get_symbol_by_name(name)
            require(matches and len(matches)==1 and matches[0]['st_value']==address and
                    matches[0]['st_size']==size, 'display object '+name)
            if section:
                require(image.get_section(matches[0]['st_shndx']).name==section, 'display storage '+name)
        for name, address, size in records.values():
            check(name,address,size,'.bss.'+name)
        check('native_gui_gal_output',0x22925bc,4)
        check('native_gui_fb2_driver_pointer',0x2268148,4)
        for key,(start,record,first,methods) in BLIT_TABLES.items():
            _,base,size = records[record]
            count = len(methods)*4
            require(start-0x225270c+0x2380000 == base+first and first+count<=size,
                    'display boot copy '+key)
            check('native_boot_calls_'+key,start,count,rom.name)
            words = bytearray()
            for i,method in enumerate(methods):
                target = named(method)
                expected[start+4*i] = (2,method,target,0)
                slots[record,first+4*i] = method
                words.extend(target.to_bytes(4,'little'))
            offset = start-rom['sh_addr']
            require(rom.data()[offset:offset+count] == words == body[start-BASE:start-BASE+count],
                    'display boot words '+key)
        actual = {}
        for item in rel.iter_relocations():
            a = item['r_offset']
            if a in expected:
                dest = tab.get_symbol(item['r_info_sym'])
                require(a not in actual, 'duplicate display relocation')
                actual[a] = (item['r_info_type'],dest.name,dest['st_value'],item['r_addend'])
        require(actual==expected and len(slots)==72,'display ABS32 references')
    return slots


def blit_copies(body, ops, pc, slots):
    """GC.Open reloads the physical driver after its Open call. Palette and
    drawing slots straddle an intervening range of GC-specific methods."""
    image = Image(body, BASE, pc, pc+320, ops)
    require(image.decode(pc+178).word==0x301a, 'display driver reload')
    installed = {}
    for i in range(17):
        src = 20+4*i
        dst = (80 if i<2 else 100)+4*i
        load = image.decode(pc+180+8*i)
        store = image.decode(pc+184+8*i)
        reg = 11 if i<16 else 10
        require(load.word==0x30a0+reg and load.ext==(src,) and
                store.word==0x3c00+reg and store.ext==(dst,), 'display method copy')
        require(('gc',dst) not in slots, 'display GC lifetime overlap')
        installed['gc',dst] = slots['driver',src]
    return installed


def blit_consumer(body, ops, graph, pc, slots):
    node = graph[pc]
    name = node['name']
    digest, sites = BLIT_SITES[name]
    image = Image(body, BASE, pc, pc+node['size'], ops)
    control = bytearray(body[pc-BASE:pc-BASE+node['size']])
    for site, dst, _, kind in sorted(node['calls']):
        op = image.decode(site)
        off = site-pc
        require(kind=='call' and op.relative and op.base=='call' and op.end==site+6 and
                op.target==dst and dst in graph, 'display direct call')
        control[off:off+6] = bytes(6)
        control.extend(('%d/%d/%s\n'%(off,op.delayed,graph[dst]['name'])).encode())
    # Includes the pointer installations, constructor's full 168-byte copy,
    # all offset selections, shared jumps, delay slots, and argument setup.
    require(ros.sha(control)==digest, 'display installed control '+name)
    live = node['local']+4
    require(sorted(node['stops'])==[(pc+at,'indirect call',live)
                                    for at in sorted({s[1] for s in sites})], 'display indirect coverage')
    for off,at,record,slot in sites:
        select = image.decode(pc+off)
        load = select
        if name=='native_gui_GetGDCapability' and at==82:
            require(select.word==0x6002+(slot<<4) and not select.ext, 'display property selection')
            load = image.decode(pc+76)
            require(load.word==0x3022 and not load.ext, 'display property dereference')
        else:
            require(load.word & 0xff00 == 0x3000 and load.ext==(slot,), 'display method load')
        reg = load.word & 15
        call = image.decode(pc+at)
        require(call.word in (0x600+reg,0x700+reg) and not call.ext, 'display method use')
        yield dict(select=hex(pc+off),load=hex(load.address),site=hex(pc+at),live=live,
                   receiver=record,slot=slot,provider=slots[record,slot])


def blit_paths(elf, body, ops, rows, graph):
    """Apply verified alternatives to a private copy. Keep all open SDK entries."""
    addresses = defaultdict(list)
    for pc,node in graph.items():
        addresses[node['name']].append(pc)
    def named(name):
        require(len(addresses[name])==1, 'display symbol '+name)
        return addresses[name][0]
    slots = blit_install(elf, body, named)
    copied = blit_copies(body, ops, named('native_gui_gc_Open'), slots)
    slots.update(copied)
    overlay = graph.copy()
    consumers = {}
    for name in BLIT_SITES:
        pc = named(name)
        paths = list(blit_consumer(body,ops,graph,pc,slots))
        if not paths:
            continue
        consumers[name] = paths
        calls = list(graph[pc]['calls'])
        for path in paths:
            target = named(path['provider'])
            path['target'] = hex(target)
            calls.append((int(path['site'],16),target,path['live'],'display'))
        overlay[pc] = dict(graph[pc],calls=calls,stops=[])
    bounds = solve(overlay)
    additional = {hex(pc):dict(name=graph[pc]['name'],peak=peak,
                                deepest_edge=[hex(i) for i in via] if via else None)
                  for pc,(peak,via) in bounds.items() if rows[hex(pc)]['peak'] is None}
    for paths in consumers.values():
        for path in paths:
            peak = bounds.get(int(path['target'],16),(None,None))[0]
            path.update(callee_peak=peak,from_entry=None if peak is None else path['live']+peak)
    return dict(boot_words=len(slots)-len(copied), copied={str(k):v for (_,k),v in copied.items()},
                consumers=consumers,additional_bounds=additional,
                scope='Conditional synchronous bounds for intact factory GAL/FB2 receivers. Requires '
                      'the normal boot copy, stock driver and output pointers, valid GC.Open or memory '
                      'clones inheriting those fields and no callback replacement during a call. '
                      'Excludes stale objects, custom drivers, IRQ nesting and whole-task bounds.')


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
        if contract and contract['kind'] == 'launcher_power_handoff':
            row.update(power_prefix(index, body, addr, contract))
            continue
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
    methods = dictionary_dispatch(elf, body, ops, spec, graph, by_name)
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
        if 'transfer' in row:
            rows[hex(addr)]['stack_transfer'] = row['transfer']
    dictionary_paths(methods, rows, bounds)
    step, proof, dependencies = cbi_paths(elf, body, ops, spec, rows, graph)
    rows[step]['guarded_dispatch'] = proof
    entries = [rows[hex(v)] for v in c.values()]
    apps = {q['provider']:rows[hex(c[q['provider']])]['peak'] for q in spec['ROM_builtin_app_slots']}
    summary = dict(registered=len(entries), registered_bounded=sum(v in bounds for v in c.values()),
            all_symbols=len(graph), bounded=len(bounds), call_sites=sum(len({e[0] for e in x['calls']}) for x in graph.values()),
            call_edges=sum(len(x['calls']) for x in graph.values()),
            direct_gaps=dict(Counter(reason for r in graph.values() for _,reason,_ in r['stops'])),
            deepest_registered=sorted(((x['peak'],x['name']) for x in entries if x['peak'] is not None),reverse=True)[:12],
            builtin_apps=apps, **entry_summary(rows, by_name))
    return dict(result='SCOPED_STACK_GRAPH', summary=summary, ELF=ros.digest(elf),
                kernel=ros.digest(kernel), source_profile=ros.digest(profile), instructions=ros.sha(gzip.decompress(opcodes.read_bytes())),
                tools={p.name:ros.digest(p) for p in (Path(__file__),Path(ros.__file__),
                       Path(audit_c_stack.__file__),Path(provider_interface.__file__),
                       Path(iram_idle.__file__), *(Path(m.__file__) for m in dependencies))},
                external=boundary, functions=rows, scope=__doc__,
                installed_blits=blit_paths(elf, body, ops, rows, graph),
                installed_fonts=font_paths(elf, body, ops, rows, graph),
                installed_sliders=slider_paths(elf, body, ops, rows),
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
