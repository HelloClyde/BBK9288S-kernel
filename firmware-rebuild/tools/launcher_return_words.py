# SPDX-License-Identifier: Apache-2.0
"""Check C33 return words in Tools launch traces from a separate instrumented run.

This reads trace data only. No file name in the trace is opened. The trace is
bound to a KNL and, for a rebuilt image, its ELF. At each sampled SP the
return-PC offsets come from the callers' frames and not a scan for addresses.
The checks apply to the two successful launch paths in LAUNCHER-TRACE.md.
"""
import argparse
import gzip
import json
from pathlib import Path

from audit_c_stack import own_frame
from fixed_c_data_symbols import ELF32
from knl_format import validate_knl
import launcher_app_stack
from launcher_app_stack import (
    BASE, HOME, LOOP, QUEUE, CHOOSE, CREATE, GET, DISPATCH, SEND, CLEANUP,
    TIME, FILES, TIME_PROC, FILES_PROC, TIME_KEY, VISIBILITY, TOOLS,
    analyze_data, digest, require,
)
from native_flow import Image

POST = 'native_gui_PostMessage'
ACTIVATE = 0x7f6
FIRST_MESSAGE = 0x61
# Factory call offsets in the 9288S profile, including delayed calls.
# Asterisk indicates an indirect call through a validated register.
FACTORY = {
    QUEUE: {CHOOSE: 0x8e, POST: 0xaa},
    LOOP: {GET: 0x50, DISPATCH: 0x42},
    DISPATCH: {'*': 0x2a},
    SEND: {'*': 0x18},
    HOME: {'*': 0x848, VISIBILITY: 0x896},
    TIME: {CREATE: 0x7e, GET: 0xa6, DISPATCH: 0x9a, CLEANUP: 0xb2},
    FILES: {CREATE: 0x36, GET: 0x58, DISPATCH: 0x50, CLEANUP: 0x64},
    TIME_PROC: {TIME_KEY: 0x29e},
    CREATE: {SEND: 0x182},
}


def original(raw, opcodes):
    profile = Path(launcher_app_stack.__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    spec = json.loads(profile.read_bytes())
    require(digest(raw) == spec['source_sha256'], 'unexpected factory KNL')
    symbols = {row['name']: int(row['start'], 16) for row in spec['functions']}
    ends = {row['name']: int(row['end'], 16) for row in spec['functions']}
    code = raw[64:]
    image = Image(code, BASE, BASE, BASE + len(code),
                  json.loads(gzip.decompress(opcodes))['entries'])
    sites, frames = {}, {}
    for parent, children in FACTORY.items():
        audit = own_frame(image, symbols[parent], ends[parent])
        require(audit['balanced_exit_paths'] > 0, 'factory frame ' + parent)
        frames[parent] = audit['machine_own_frame_max_bytes']
        for child, offset in children.items():
            site = image.decode(symbols[parent]+offset)
            require(site.base == 'call', 'expected factory call')
            if child == '*':
                require(not site.relative, 'expected indirect call')
            else:
                require(site.relative and site.target == symbols[child], 'factory target ' + child)
            resume = image.decode(site.end).end if site.delayed else site.end
            sites[parent, child] = (site.address, resume)
    return symbols, frames, sites


def rebuilt(raw, opcodes, binary):
    report = analyze_data(binary, raw, opcodes)
    symbols = {s['name']: s['value'] for s in ELF32(binary).symbols if s['shndx'] and s['bind']}
    frames = {k: row['machine_own_frame_max_bytes'] for k, row in report['frames'].items()}
    sites = {}
    for row in report['calls']:
        child = '*' if isinstance(row['target'], list) else row['target']
        key = row['caller'], child
        require(key not in sites, 'ambiguous call')
        sites[key] = int(row['site'], 16), int(row['return_pc'], 16)
    return symbols, frames, sites


def sp(stop):
    return int(stop['sp'], 16)


def name(stop):
    return 'native_' + stop['symbol']


def check_session(part, app, home, factory, symbols, frames, sites):
    index, _, callback = TOOLS[app]
    begin, select, post = part[:3]
    require([name(row) for row in part[:3]] == [QUEUE, CHOOSE, POST], 'selection order')
    require(begin['args'][::2] == [index, 0] and select['args'][:2] == [0x90000 | index, 0],
            'wrong Tools entry')
    require(post['args'][:2] == [home, ACTIVATE], 'wrong posted message')
    require(sp(select) == sp(post) == sp(begin) - frames[QUEUE] - 4, 'enqueue frame')
    # The message queue may first deliver other messages. The probe steps
    # past the current breakpoint before rearming it for another message.
    incoming = []
    cursor = 3
    while cursor < len(part) and name(part[cursor]) == HOME:
        event = part[cursor]
        require(event['args'][0] == home, 'wrong recipient')
        incoming.append(event['args'][1])
        cursor += 1
        if incoming[-1] == ACTIVATE:
            break
        require(cursor < len(part) and name(part[cursor]) == 'native_home_after_push'
                and sp(part[cursor]) == sp(event) - 16, 'breakpoint step')
        cursor += 1
    require(incoming and incoming[-1] == ACTIVATE and event['args'] == post['args'],
            'activation payload')
    expected = (['native_app_call', app, CREATE, callback, GET]
                + ([TIME_KEY] if app == TIME else [])
                + [CLEANUP, 'native_app_resume', VISIBILITY, GET])
    require([name(item) for item in part[cursor:]] == expected, 'application stop order')
    call, entry, create, first, get = part[cursor:cursor+5]
    cleanup, resume, show, back = part[-4:]
    require(sp(call) == sp(resume) == sp(entry)+4 == sp(event)-frames[HOME], 'application SP')
    require(sp(back) == sp(event)+frames[DISPATCH]+4, 'desktop SP')
    require(entry['args'][0] == home == int(call['owner'], 16), 'application owner')
    require(int(call['target'], 16) == symbols[app], 'application target register')
    require(int(create['procedure'], 16) == symbols[callback], 'creation callback')
    window = first['args'][0]
    require(window and window != home and first['args'][1] == FIRST_MESSAGE, 'first message')
    require(get['args'][1] == (window if app == TIME else 0) and cleanup['args'][0] == window,
            'window recipient or cleanup')
    require(show['args'][:2] == [1, 1] and back['args'][1] == home, 'restore owner')
    require(sp(get) == sp(cleanup) and sp(show) == sp(entry), 'restored SP')

    chains = []

    def walk(stop, parents, offset=0, current=None):
        target = current or name(stop)
        words = []
        for caller in parents:
            key = caller, target
            if key not in sites:
                require(caller in (HOME, DISPATCH, SEND), 'missing direct call')
                key = caller, '*'
            pc, ret = sites[key]
            expected_pc = hex(ret)
            require(stop['code_words'].get(str(offset)) == expected_pc,
                    f'return PC {caller} to {target} at SP+{offset}')
            if offset == 0:
                require(stop['first'] == expected_pc, 'top return PC')
            words.append(dict(caller=caller, site=hex(pc), callee=target,
                              sp_offset=offset, return_pc=expected_pc))
            offset += frames[caller]+4
            target = caller
        if parents[-1] == LOOP:
            require(sp(back)+frames[LOOP]+4 == sp(stop)+offset, 'desktop chain extent')
        chains.append(dict(stop=name(stop), sp=stop['sp'], words=words))

    # Work from the innermost return address outwards. The startup record
    # was enqueued during a previous callback. Those frames did not survive.
    dispatch = [DISPATCH, LOOP]
    desktop = [HOME] + dispatch
    body = [app] + desktop
    queue = body if factory or app == TIME else ['message_loop'] + body
    walk(select, [QUEUE])
    walk(post, [QUEUE])
    walk(event, dispatch)
    walk(call, dispatch, frames[HOME], HOME)
    walk(entry, desktop)
    walk(create, body)
    walk(first, [SEND, CREATE]+body)
    walk(get, queue)
    if app == TIME:
        key = part[cursor+5]
        require(key['args'][:2] == [window, 1], 'ESC handler')
        walk(key, [TIME_PROC, DISPATCH]+queue)
    walk(cleanup, queue)
    walk(resume, dispatch, frames[HOME], HOME)
    walk(show, desktop)
    walk(back, [LOOP])
    return dict(posted=post['args'], received=incoming, site=call['pc'], entry=entry['pc'],
                resume=resume['pc'], before=call['sp'], after=resume['sp'],
                callback=create['procedure'], window=window, chains=chains,
                checked_return_words=sum(len(chain['words']) for chain in chains))


def check_events(events, factory, symbols, frames, sites):
    addresses = dict(symbols)
    addresses['native_app_call'], addresses['native_app_resume'] = sites[HOME, '*']
    addresses['native_home_after_push'] = symbols[HOME]+2
    stops = [e for e in events if e['stage'] == 'breakpoint' and e['symbol']]
    require(stops and name(stops[0]) == 'native_launcher_select_category', 'missing Tools selection')
    for row in stops:
        require(row['reason'].startswith('T05') and int(row['pc'], 16) == addresses[name(row)],
                'incorrect breakpoint')
        require((sp(row) & 3) == 0 and len(row['args']) == 4, 'invalid frame or arguments')
    home = stops[0]['args'][0]
    require(home and stops[0]['args'][1:3] == [9, 0], 'Tools category')
    indices = [n for n, row in enumerate(stops) if name(row) == QUEUE]
    require(len(indices) == 2 and indices[0] == 1, 'launch count')
    indices.append(len(stops))
    return {app: check_session(stops[indices[i]:indices[i+1]], app, home, factory,
                               symbols, frames, sites) for i, app in enumerate((TIME, FILES))}


def analyze(kernel, opcodes, trace, elf=None):
    raw = Path(kernel).read_bytes()
    validate_knl(raw)
    mapping = Path(opcodes).read_bytes()
    data = Path(trace).read_bytes()
    log = json.loads(data)
    factory = elf is None
    require(log['image'] == digest(raw), 'trace kernel mismatch')
    if factory:
        require(log['role'] == 'factory' and log['elf'] is None, 'expected factory trace')
        info = original(raw, mapping)
    else:
        binary = Path(elf).read_bytes()
        require(log['role'] != 'factory' and log['elf'] == digest(binary), 'trace ELF mismatch')
        info = rebuilt(raw, mapping, binary)
    sessions = check_events(log['events'], factory, *info)
    return dict(result='OBSERVED_TOOLS_RETURN_WORDS', ELF=log['elf'], kernel=digest(raw),
                trace=digest(data), instructions=digest(mapping), sessions=sessions,
                return_words=sum(x['checked_return_words'] for x in sessions.values()),
                script=digest(Path(__file__).read_bytes()), whole_task_bound_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--elf', type=Path)
    mode.add_argument('--factory', action='store_true')
    for option in ('kernel', 'opcodes', 'trace', 'out'):
        parser.add_argument('--'+option, type=Path, required=True)
    args = parser.parse_args()
    report = analyze(args.kernel, args.opcodes, args.trace, args.elf)
    with args.out.open('x', encoding='utf8') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
    print(report['result'], report['return_words'])

