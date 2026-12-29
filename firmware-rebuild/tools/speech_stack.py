# SPDX-License-Identifier: Apache-2.0
"""Synchronous stack depth while the speech copy owns its IRAM range.

The power and wake copies use some of the same addresses. A numerically
equal address in another overlay never establishes a valid callee here.
The caller must install the speech copy first. This report does not prove
the lifetime of that copy or bound a concurrent interrupt.
"""
import argparse
import gzip
import json
from pathlib import Path

import iram_speech as speech
import iram_power as power
import iram_wake as wake
import linked_stack as base
from native_flow import Image

require = base.require


def layout():
    regions = {}
    for name, (start, _, size, frame, _, _) in speech.REGIONS.items():
        # Reflection and its private saturating arithmetic helper share
        # one ELF section. Each has its own STT_FUNC and its own frame.
        if start == 0x800:
            require(start + size == 0x928, 'reflection section')
            size = 0x90c-start
            regions[0x90c] = ('speech_overflow', 0x928-0x90c, 0)
        require(start not in regions, 'duplicate speech entry')
        regions[start] = (name, size, frame)
    return regions


def check_copy(body, data):
    offset = speech.LMA - base.BASE
    require(len(data) == speech.END-speech.LMA and body[offset:offset+len(data)] == data,
            'speech load bytes do not match ELF')


def check_edge(owner, target, regions, symbols):
    if target < base.BASE:
        require(target in regions, 'wrong IRAM bank or interior target')
        if owner >= base.BASE:
            require(symbols[owner]['name'].startswith('native_audio_Speech'),
                    'non-speech caller of speech image')
    require(target in symbols, 'unmapped speech destination')


def analyze(elf, kernel, profile, opcodes):
    original = base.analyze(elf, kernel, profile, opcodes)
    body = kernel.read_bytes()[64:]
    data, details = speech.inspect(elf)
    check_copy(body, data)
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    symbols = {int(a,16):r for a,r in original['functions'].items()}
    regions = layout()
    other = set(wake.REGIONS) | {r[0] for r in power.REGIONS}
    require(not any(symbols[a]['name'] in other for a in regions), 'overlay alias')
    graph = {}
    audited = {}
    incoming = 0
    for addr, row in symbols.items():
        if addr in regions:
            name, size, frame = regions[addr]
            require((name, size) == (row['name'], row['bytes']), 'speech ELF symbol')
            end = addr+size
            memory = Image(data, speech.FIRST, addr, end, ops)
            own, edges, stops = base.scan(memory, addr, end, set(), False)
            require(own == frame and not stops, ('speech frame', name, own, frame, stops))
            for site, target, _, _ in edges:
                check_edge(addr, target, regions, symbols)
                if target >= base.BASE:
                    require(site in speech.OUTGOING and
                            symbols[target]['name'] == speech.EXTERNAL[speech.OUTGOING[site]],
                            'unexpected speech helper')
            graph[addr] = dict(local=own, calls=edges, stops=[])
            audited[hex(addr)] = dict(name=name, size=size, frame=own, load=hex(addr+speech.OFFSET),
                                      calls=[[hex(a),hex(b),c,d] for a,b,c,d in edges])
        else:
            edges = [(int(q['at'],16),int(q['target'],16),q['live'],q['kind']) for q in row['calls']]
            for _, target, _, _ in edges:
                if target in regions:
                    check_edge(addr, target, regions, symbols)
                    incoming += 1
            graph[addr] = dict(local=row['own_or_ros'], calls=edges, stops=row['blockers'])
    require(len(audited)==len(regions) and incoming, 'incomplete speech copy')
    bounds = base.solve(graph)
    for addr, row in symbols.items():
        if row['peak'] is not None:
            require(bounds[addr][0]==row['peak'], 'unrelated bound changed')
    added = {}
    for addr, (peak, via) in bounds.items():
        if symbols[addr]['peak'] is None:
            added[hex(addr)] = dict(name=symbols[addr]['name'], peak=peak,
                via=[hex(i) for i in via] if via else None)
    missing = [symbols[a]['name'] for a in regions if a not in bounds]
    return dict(result='SCOPED_SPEECH_STACK', ELF=original['ELF'], kernel=original['kernel'],
        source_profile=original['source_profile'], instructions=original['instructions'],
        tools={**original['tools'], **{p.name:base.ros.digest(p) for p in (
                Path(__file__), Path(speech.__file__),Path(power.__file__),Path(wake.__file__))}},
        overlay=details['sha256'], entries=audited, incoming=incoming,
        edges=sum(len(q['calls']) for q in audited.values()), unresolved=missing,
        additional_bounds=added, scope=__doc__, overlay_lifetime_proven=False,
        whole_system_stack_bound_proven=False, interrupt_nesting_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('elf','kernel','opcodes','out'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.elf, args.kernel,
        Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json', args.opcodes)
    with args.out.open('x',encoding='utf8') as output:
        json.dump(result,output,indent=2,sort_keys=True)
    print(len(result['additional_bounds']), 'additional bounds in speech mode')
