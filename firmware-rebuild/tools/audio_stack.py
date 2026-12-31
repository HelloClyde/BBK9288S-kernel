# SPDX-License-Identifier: Apache-2.0
"""Synchronous C33 audio-worker stack analysis under explicit conditions.

Use the installed vectors, ABI-preserving calls, valid active record/codec,
uncorrupted RAM, and the indicated NAND family (copy-back valid when used).
Playback bounds exclude MIX and require lyric and completion callback calls
not taken. Recording also needs a valid [0,7] selector at entry SP minus
32 on the no-callback close path. Neither that input nor a client's stack
depth is known. Callback frontiers are incoming SP offsets, never bounds on
client bodies. No claim about IRQ nesting, overlay code, available stack
space, real-time behaviour or the unconditional worker is made.
"""

import argparse, gzip, hashlib, io, json, re, struct
from pathlib import Path
from collections import Counter
from elftools.elf.elffile import ELFFile
import fs_stack as fs
from fs_stack import Image, require, stack

CODECS = ("MP3", "ASF", "WAV", "MID", "PCM", "ADP", "BLM", "MIX")
METHODS = ("Open", "Close", "Seek", "Read", "Block", "Operation5", "Write", "Status")
ARRAYS = ("factories", "closers", "seekers", "readers", "blocks", "operation5", "writers", "statuses")


def provider(kind, codec):
    return ("native_codec_" if kind in ("Close", "Status") else "native_audio_codec_") + kind + codec


ROOT = "native_audio_Worker"
PLAY = "native_audio_RunPlayback"
TICK = "native_audio_PlaybackTick"
REC = "native_audio_RunRecording"
KEY = "native_settings_SetKeyTone"
MIX = provider("Read", "MIX")
DIRECT = (ROOT, PLAY, TICK, REC, KEY, "persist", MIX)
PINS = {
    "native_audio_Worker": "f0fa028c1230b7feeebfb7c92a0a0394d1b259a30a9fc30f2a9a1899d6d87cbe",
    "native_audio_RunPlayback": "28d4013ef0689e3b23edec50b161680f2a5f6218763602769028d1ddcb0cc4b8",
    "native_audio_PlaybackTick": "f46d0bf171b70b92c1d5536de767fe6d64c151b07407a591735a8ea191e9e89f",
    "native_audio_RunRecording": "e4e76c5b648dfe2852835508fe4c174612ff5d31e541e53e8d7b700bf5d2a54c",
    "native_settings_SetKeyTone": "0d8d3dba900f87fdccab76c79a0ccdf05591c264159ceec57a939eb926dc7d77",
    "persist": "110381fee1fd0287a0bf04eb7928da9ed5c023cab1fa7bfcbc0df7af63b859c0",
    "native_audio_codec_ReadMIX": "aa6822ba30f16f803ec686fdb00644b6a7ceb081c250c06949163b93a6057f90",
}


def image_bytes(body, start, end):
    return body[start - stack.BASE : end - stack.BASE]


def fetch(elf, symbols, n):
    hits = symbols.get_symbol_by_name(n)
    require(hits and len(hits) == 1 and hits[0]["st_size"] > 0, "missing C symbol " + n)
    s = hits[0]
    return elf.get_section(s["st_shndx"]), s["st_value"], s["st_size"]


def signatures(elf, body, ops):
    symbols = elf.get_section_by_name(".symtab")
    # For each RELA triple verify the decoded value and destination symbol.
    # Normalize the address operand only. Keep its register or branch form,
    # delay slot, surrounding instruction bytes, symbolic target and addend.
    guards = {}
    addresses = {}
    sites = {}
    pool = elf.get_section(symbols["sh_link"]).data()
    sub = {
        a: pool[k : pool.index(bytes([0]), k)].decode()
        for k, a, z, i, j, u in struct.iter_unpack("<IIIBBH", symbols.data())
        if z > 0
    }
    indexed = {}
    for n in DIRECT:
        section, start, size = fetch(elf, symbols, n)
        addresses[n] = start
        end = start + size
        require(section["sh_flags"] & 6 == 6, "non-executable audio entry")
        mem = Image(body, stack.BASE, start, end, ops)
        raw = bytearray(image_bytes(body, start, end))
        pos = start - section["sh_addr"]
        require(raw == section.data()[pos : pos + size], "ELF and KNL mismatch " + n)
        if section.name not in indexed:
            rela = elf.get_section_by_name(".rela" + section.name)
            require(
                rela and elf.get_section(rela["sh_info"]).name == section.name, "audio RELA section"
            )
            indexed[section.name] = [x for x in rela.iter_relocations()]
        records = [x for x in indexed[section.name] if start <= x["r_offset"] < end]
        ids = []
        require(len(records) % 3 == 0, "incomplete C33 relocation")
        for j in range(0, len(records), 3):
            r = records[j]
            pc = r["r_offset"]
            off = pc - start
            idx = r["r_info_sym"]
            k = r["r_info_type"]
            add = r["r_addend"]
            require(
                k in (3, 7)
                and all(
                    (v["r_offset"], v["r_info_type"], v["r_info_sym"], v["r_addend"])
                    == (pc + i * 2, k + i, idx, add)
                    for i, v in enumerate(records[j : j + 3])
                ),
                "relocation shape",
            )
            s = symbols.get_symbol(idx)
            dest = s["st_value"] + add
            op = mem.decode(pc)
            require(op.end == pc + 6, "relocation extent")
            if k == 3:
                require(op.base == "ld.w" and fs.immediate(op) == dest, "load target")
            else:
                require(op.base in ("jp", "call") and op.target == dest, "branch target")
            label = s.name
            if not label:
                require(dest in sub, "section-relative target")
                label = sub[dest]
                add = 0
            ids.append([off, k, label, add])
            if n == ROOT and k == 3:
                sites[pc] = label
            raw[off : off + 6] = bytes(
                [
                    k,
                    (op.word & 15) if k == 3 else 0,
                    1 if op.base == "call" else 0,
                    1 if op.base == "jp" else 0,
                    (op.word >> 8) & (0xFC if k == 3 else 0xFF),
                    0,
                ]
            )
        guards[n] = hashlib.sha256(raw + json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
    return guards, addresses, sites


def slots(elf, body, ops, addresses, sites):
    t = elf.get_section_by_name(".symtab")
    for name, where, extent in (("streams", 0x231962C, 640), ("task_state", 0x23198AC, 60)):
        sec, base, count = fetch(elf, t, "native_audio_ram_" + name)
        require(base == where and count == extent and sec["sh_type"] == "SHT_NOBITS", "task RAM object")
    expected = {}
    for j, kind in enumerate(METHODS):
        sec, base, count = fetch(elf, t, "native_audio_ram_" + ARRAYS[j])
        require(
            base == 0x23198E8 + j * 32 and count == 32 and sec["sh_type"] == "SHT_NOBITS",
            "codec RAM slot",
        )
        for i, codec in enumerate(CODECS):
            n = provider(kind, codec)
            _, target, _ = fetch(elf, t, n)
            expected[base + 4 * i] = (n, target)
    pc = addresses[ROOT]
    mem = Image(body, stack.BASE, pc, pc + 938, ops)
    require(
        fs.immediate(mem.decode(pc + 4)) == 0x23198AC
        and mem.decode(pc + 4).text.startswith("ld.w %r3,"),
        "task pointer",
    )
    require(mem.decode(pc + 16).target == fetch(elf, t, "native_audio_InitDriver")[1], "initializer")
    # All 64 providers must precede service of any stream.
    # InitDriver returns through the C ABI. R3 must be preserved.
    regs = {3: (None, 0x23198AC)}
    actual = {}
    a = pc + 22
    while a < pc + 0x2AC:
        op = mem.decode(a)
        a = op.end
        if re.match(r"ld\.w %r\d+, 0x", op.text):
            regs[op.word & 15] = (sites.get(op.address), fs.immediate(op))
        elif op.text == "or %r10, %r3":
            require(len(op.ext) == 1, "RAM address calculation")
            regs[10] = (None, regs[3][1] | op.ext[0])
        else:
            require(
                re.fullmatch(r"ld\.w \[%r(?:3|10)\], %r(?:10|11)", op.text) and len(op.ext) <= 1,
                "unexpected initializer operation",
            )
            dst = regs[(op.word >> 4) & 15][1] + (op.ext[0] if op.ext else 0)
            require(dst not in actual, "duplicate store")
            actual[dst] = regs[op.word & 15]
    require(
        a == pc + 0x2AC and actual == expected and len(sites) == len(actual) == 64, "installed vectors"
    )
    return {v[0]: dict(slot=hex(k), target=hex(v[1])) for k, v in actual.items()}


SETUP = "prepare_system_tasks"
# Owner -> (local stack depth, [(machine offset, table or open boundary)]).
DISPATCH = {
    PLAY: (
        2236,
        [
            (0x5E, "Seek"),
            (0x8C, "Status"),
            (0x106, "lyric"),
            (0x168, "ASF"),
            (0x2F4, "Read"),
            (0x5A2, "finished"),
            (0x5C6, "Close"),
        ],
    ),
    TICK: (20, [(0x1D2, "lyric")]),
    REC: (328, [(0x2D4, "finished"), (0x314, "inherited")]),
    MIX: (20, [(0x98, "data_request")]),
}


def startup(elf, body, ops, worker):
    """Prove the initial SP passed to ROS. The idle top is not a stack floor."""
    table = elf.get_section_by_name(".symtab")

    def address(n):
        return fetch(elf, table, n)[1]

    sec, begin, size = fetch(elf, table, SETUP)
    off = begin - sec["sh_addr"]
    require(
        image_bytes(body, begin, begin + size) == sec.data()[off : off + size], "bootstrap ELF mismatch"
    )
    mem = Image(body, stack.BASE, begin, begin + fetch(elf, table, SETUP)[2], ops)

    def op(i):
        return mem.decode(begin + i)

    def literal(i, reg):
        ins = op(i)
        require(ins.end == begin + i + 6 and ins.word & 0xFC0F == 0x6C00 + reg, "boot literal")
        return fs.immediate(ins)

    create = address("native_ros_vcre_tsk")
    require(
        image_bytes(body, begin + 0x30, begin + 0x32).hex() == "526c"
        and image_bytes(body, begin + 0x3E, begin + 0x42).hex() == "262e282e"
        and literal(0x32, 7) == worker
        and literal(0x38, 9) == 0x2286280
        and op(0x42).base == "call"
        and op(0x42).target == create,
        "audio bootstrap",
    )
    require(
        literal(0x48, 7) == address("native_system_IdleTask")
        and literal(0x50, 9) == 0x2283280
        and op(0x58).base == "call"
        and op(0x58).target == create,
        "idle bootstrap",
    )
    return dict(
        task=5,
        priority=5,
        worker=hex(worker),
        call=hex(begin + 0x42),
        configured_sp="0x2286280",
        adjacent_idle_sp="0x2283280",
        distance_only=0x3000,
        usable_bytes=None,
    )


def recording_window(body, ops, start, size):
    """Derive the selector offset under the signed-off direct code and call contracts.

    The stream encoder takes 256 sample bytes and the ROS flag read writes
    one word. This checks their windows, not the behaviour of foreign callees.
    A location proof gives no guarantee about the inherited selector value.
    """
    end = start + size
    decoder = Image(body, stack.BASE, start, end, ops)
    pc = start
    code = {}
    while pc < end:
        decoded = decoder.decode(pc)
        require(pc < decoded.end <= end, "record instruction boundary")
        code[pc - start] = decoded
        pc = decoded.end
    require(code[0].text == "pushn %r3" and code[size - 4].text == "popn %r3",
            "record saved registers")
    require(code[2].text.startswith("sub %sp, ") and code[size - 6].text.startswith("add %sp, ")
            and code[size - 2].text == "ret", "record stack prologue")
    allocated = (code[2].word & 1023) * 4
    frame = 4 * (1 + (code[0].word & 15)) + allocated
    require(frame == 328 and not code[2].ext and not code[size - 6].ext
            and allocated == 4 * (code[size - 6].word & 1023), "record stack adjustment")
    bases = [off for off, x in code.items() if x.text.endswith(", %sp")]
    require(bases == [0x168, 0x1AE, 0x1BA, 0x2FE], "record address materialization")
    require([code[i].text for i in bases] == ["ld.w %r10, %sp", "ld.w %r10, %sp",
            "ld.w %r7, %sp", "ld.w %r10, %sp"], "record pointer registers")
    spills = [x for x in code.values() if x.text.startswith("ld.w [%sp+")]
    require(spills and all(not x.ext for x in spills), "record spill width")
    spill_end = max(4 * (1 + ((x.word >> 4) & 63)) for x in spills) - frame
    require(all(code[i].text.startswith("add %r10, 0x") for i in (0x16C, 0x1B0, 0x302))
            and code[0x1BE].text.startswith("add %r7, 0x"), "record buffer address")
    offsets = {fs.immediate(code[i]) for i in (0x16C, 0x1B0, 0x1BE, 0x302)}
    require(offsets == {32}, "record shared frame offset")
    samples = offsets.pop() - frame
    require(code[0x19E].text == "ld.w %r0, 0x0" and not code[0x19E].ext
            and code[0x1A0].text.startswith("cmp %r0, ") and code[0x1B4].text == "ld.h [%r10], %r4"
            and code[0x1B8].text == "add %r0, 0x2" and not code[0x1B8].ext, "sample stride")
    amount = fs.immediate(code[0x1A0])
    require(amount == 256 and code[0x1C0].text.startswith("ld.w %r8, ")
            and amount == fs.immediate(code[0x1C0]), "record sample block")
    require(code[0x16E].text == code[0x304].text == "add %r10, %r10"
            and code[0x308].text == "ld.w %r10, [%r10]" and not code[0x308].ext, "record selector load")
    events = samples + fs.prefix(code[0x16E])
    selector = samples + fs.prefix(code[0x304])
    require(spill_end <= samples and samples + amount == events and events + 4 <= selector
            and selector + 4 <= allocated - frame and selector == -32, "record stack window overlap")
    return dict(frame_bytes=frame, spill_end=spill_end, sample_start=samples, sample_bytes=amount,
                events_word=events, entry_sp_offset=selector, read=hex(start + 0x308),
                required_interval=[0, 7], value_proven=False)


def check_sites(body, ops, addresses, rows):
    """The reviewed instruction signatures also cover all incoming branches."""

    def raw(owner, off, size):
        start = addresses[owner] + off
        return image_bytes(body, start, start + size).hex()

    def op(owner, off):
        a = addresses[owner]
        return Image(body, stack.BASE, a, a + rows[hex(a)]["bytes"], ops).decode(a + off)

    for owner, (depth, events) in DISPATCH.items():
        row = rows[hex(addresses[owner])]
        expected = [
            dict(at=hex(addresses[owner] + off), reason="indirect call", live=depth + 4)
            for off, role in events
        ]
        require(row["own_or_ros"] == depth and row["blockers"] == expected, "audio issue set " + owner)
        require(all(op(owner, off).base == "call" for off, _ in events), "indirect CALL opcode")
    # Playback saves codec*4 at SP+16; stores the reader pointer at SP+4.
    require(
        fs.immediate(op(PLAY, 4)) == 0x23198AC
        and raw(PLAY, 0x34, 4) == "04c0bd30"
        and raw(PLAY, 0x52, 4) == "2a8c4a5c"
        and raw(PLAY, 0x7C, 2) == "4a50"
        and raw(PLAY, 0x1C0, 2) == "4a50"
        and raw(PLAY, 0x1C8, 2) == "1a5c"
        and raw(PLAY, 0x2EA, 2) == "1a50"
        and raw(PLAY, 0x5BC, 2) == "4a50",
        "saved codec",
    )
    require(fs.prefix(op(PLAY, 0x1E)) == 0x231962C, "record array base")
    for off, j in ((0x56, 2), (0x80, 7), (0x1C2, 3), (0x5BE, 1)):
        ins = op(PLAY, off)
        require(
            ins.word == 0x22AA
            and len(ins.ext) == 2
            and (ins.ext[0] << 13 | ins.ext[1]) == 0x23198E8 + j * 32,
            "indexed audio table",
        )
    require(
        raw(PLAY, 0x15C, 4) == "1c681e1a"
        and raw(PLAY, 0x162, 4) == "20c12030"
        and 0x23198AC + op(PLAY, 0x162).ext[0] == 0x23198E8 + 7 * 32 + 4,
        "ASF status",
    )
    # 328 bytes in the frame, SP+0x20+0x108 selects caller SP minus 32.
    require(
        fs.immediate(op(REC, 0x1A)) == 0x23198AC
        and raw(REC, 0x2FE, 20) == "1aa42b2e0a6208c1aa22aa302a8cab225cc0b030"
        and 0x23198AC + op(REC, 0x30E).ext[0] == 0x23198E8 + 32,
        "inherited close index",
    )
    for owner, offset, field in [
        (PLAY, 0xF8, 52),
        (PLAY, 0x58E, 48),
        (TICK, 0x1C4, 52),
        (REC, 0x2C0, 48),
        (MIX, 0x94, 116),
    ]:
        require(op(owner, offset).ext == (field,), "callback offset " + owner)
    # Only these two recording callsites force save=0. Do not specialize any
    # other callers of SetKeyTone or persist.
    require(
        raw(REC, 0x10, 4) == "066c672e"
        and raw(REC, 0x33C, 4) == "166c076c"
        and all(op(REC, i).target == addresses[KEY] for i in (0x14, 0x340))
        and raw(KEY, 8, 2) == "762e"
        and op(KEY, 10).target == addresses["persist"]
        and raw("persist", 0, 4) == "06680818"
        and op("persist", 2).target == addresses["persist"] + 18
        and raw("persist", 18, 4) == "4007146c",
        "save=0 bypass",
    )
    require(
        all(
            rows[hex(addresses[k])]["own_or_ros"] == 0 and not rows[hex(addresses[k])]["blockers"]
            for k in (KEY, "persist")
        ),
        "key tone local depth",
    )


def physical_sites(elf, body, ops, spec, rows):
    _, entries = fs.table(elf, body, spec, rows)
    expected = {
        "native_fs_ReadPhysicalSector": 2,
        "native_fs_WritePhysicalRange": 47,
        "native_fs_FindFreePhysicalBlock": 2,
        "native_fs_MarkRejectedPhysicalBlock": 1,
    }
    counts = Counter()
    sites = {}
    for addr, row in rows.items():
        n = row["name"]
        if n not in expected:
            continue
        calls = {int(b["at"], 16) for b in row["blockers"]}
        a = int(addr, 16)
        end = a + row["bytes"]
        found = fs.recover(Image(body, stack.BASE, a, end, ops), a, end, entries, calls)
        require(
            all(b["reason"] == "indirect call" for b in row["blockers"])
            and calls == set(found)
            and None not in found.values()
            and not calls & sites.keys(),
            "unverified physical calls",
        )
        sites.update({k: entries[v] for k, v in found.items()})
        counts[n] += len(found)
    require(counts == expected, "NAND call sites")
    return sites


def base_graph(rows, physical, families):
    graph = {}
    for addr, row in rows.items():
        edges = [(int(c["at"], 16), int(c["target"], 16), c["live"], c["kind"]) for c in row["calls"]]
        stops = []
        for b in row["blockers"]:
            pc = int(b["at"], 16)
            if pc in physical:
                edges.extend((pc, physical[pc]["providers"][i], b["live"], "NAND") for i in families)
            else:
                stops.append(b)
        graph[int(addr, 16)] = dict(local=row["own_or_ros"], calls=edges, stops=stops)
    return graph


def profile_graph(graph, addresses, vectors, *, play=True, record=True, include_mix=False):
    """Restrict a copy at the exact sites checked in check_sites().

    A callback-only terminal is not a callee. Report incoming live bytes in
    frontiers separately from any scoped synchronous bound.
    """
    g = graph.copy()
    root = addresses[ROOT]
    allowed = {addresses[n] for n, on in ((PLAY, play), (REC, record)) if on}
    task = g[root]
    require(
        [
            (pc - root, v, depth)
            for pc, v, depth, k in task["calls"]
            if v in (addresses[REC], addresses[PLAY])
        ]
        == [(0x38C, addresses[REC], 32), (0x394, addresses[PLAY], 32)],
        "task routes",
    )
    g[root] = dict(
        task,
        calls=[c for c in task["calls"] if c[1] not in {addresses[REC], addresses[PLAY]} - allowed],
    )
    # Separate context nodes: the global key tone and persist remain open.
    g[-1] = dict(local=0, calls=[(addresses[KEY] + 10, -2, 4, "save=0")], stops=[])
    g[-2] = dict(local=0, calls=[], stops=[])
    frontiers = {}
    columns = CODECS if include_mix else CODECS[:-1]
    for n, (depth, events) in DISPATCH.items():
        addr = addresses[n]
        calls = g[addr]["calls"][:]
        if n == REC:
            selected = {(pc - addr, depth) for pc, v, depth, k in calls if v == addresses[KEY]}
            require(selected == {(0x14, 332), (0x340, 332)}, "record key tone edges")
            calls = [(pc, -1 if v == addresses[KEY] else v, d, k) for pc, v, d, k in calls]
        for off, role in events:
            site = addr + off
            if role in ("lyric", "finished", "data_request"):
                frontiers.setdefault(addr, []).append((site, role, depth + 4))
                continue
            if role == "ASF":
                targets = [provider("Status", "ASF")]
            elif role == "inherited":
                targets = [provider("Close", c) for c in CODECS]
            else:
                require(role in ("Seek", "Status", "Read", "Close"), "unclassified role")
                targets = [provider(role, c) for c in columns]
            calls.extend((site, int(vectors[t]["target"], 16), depth + 4, role) for t in targets)
        g[addr] = dict(local=depth, calls=calls, stops=[])
    return g, frontiers


def outcome(rows, graph, addresses, vectors, **profile):
    root = addresses[ROOT]
    g, ends = profile_graph(graph, addresses, vectors, **profile)
    bounds = stack.solve(g)
    require(root in bounds, "audio stack not closed under selected preconditions")

    def label(a):
        return {-1: KEY + "(save=0)", -2: "persist(0)"}[a] if a < 0 else rows[hex(a)]["name"]

    # At each callback site take the maximum live depth over the entire
    # acyclic caller graph, including the four-byte CALL return address.
    incoming = {root: 0}
    pending = [root]
    while pending:
        a = pending.pop()
        for pc, child, live, kind in g[a]["calls"]:
            d = incoming[a] + live
            if d > incoming.get(child, -1):
                incoming[child] = d
                pending.append(child)
    frontier = [
        dict(owner=label(a), site=hex(site), role=kind, incoming=incoming[a] + live)
        for a in ends
        if a in incoming
        for site, kind, live in ends[a]
    ]
    chain = []
    a = root
    while True:
        peak, via = bounds[a]
        chain.append(
            dict(
                name=label(a),
                at=hex(a) if a >= 0 else None,
                peak=peak,
                site=hex(via[0]) if via else None,
            )
        )
        if not via:
            break
        a = via[1]
    return dict(
        peak=bounds[root][0],
        deepest=chain,
        callback_sites=frontier,
        known_nodes=len(incoming),
        selected=profile,
    )


def plans(rows, physical, addresses, vectors):
    results = {}
    for n, families in [("family0", [0]), ("family1", [1]), ("either", [0, 1])]:
        graph = base_graph(rows, physical, families)
        base = stack.solve(graph)
        require(
            all(addresses[k] not in base for k in (ROOT, PLAY, REC, TICK, MIX, KEY, "persist")),
            "unexpectedly closed path",
        )
        depths = {name: base.get(int(info["target"], 16), [None])[0] for name, info in vectors.items()}
        require([k for k, v in depths.items() if v is None] == [MIX], "codec closure")
        playback = outcome(rows, graph, addresses, vectors, record=False)
        recording = outcome(rows, graph, addresses, vectors, play=False)
        combined = outcome(rows, graph, addresses, vectors)
        with_open = outcome(rows, graph, addresses, vectors, include_mix=True)
        require(combined["peak"] == max(playback["peak"], recording["peak"]), "route maximum")
        # Preserve callback terms symbolically. A zero-cost SDK callback is
        # never assumed, even when the fixed prefix is smaller than the peak.
        fixed = with_open.pop("peak")
        require(len(with_open["callback_sites"]) == 5, "missing client call")
        with_open.update(fixed_component=fixed, peak=None, callback_depths_known=False)
        results[n] = dict(
            standalone_vector_peaks=depths,
            playback_non_MIX_without_callbacks=playback,
            recording_valid_selector_without_callbacks=recording,
            combined_scoped=combined,
            arbitrary_callbacks=with_open,
        )
    return results


def analyze(elf, kernel, profile, opcodes):
    data = stack.analyze(elf, kernel, profile, opcodes)
    rows = data["functions"]
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))["entries"]
    spec = json.loads(profile.read_bytes())
    image = ELFFile(io.BytesIO(elf.read_bytes()))
    guards, addresses, sites = signatures(image, body, ops)
    require(guards == PINS, "unreviewed audio code")
    require(
        all(rows[hex(a)]["name"] == name for name, a in addresses.items()), "audio address mismatch"
    )
    init = startup(image, body, ops, addresses[ROOT])
    check_sites(body, ops, addresses, rows)
    vectors = slots(image, body, ops, addresses, sites)
    for n, v in vectors.items():
        require(rows[v["target"]]["name"] == n, "mismatched dispatch target")
    physical = physical_sites(elf, body, ops, spec, rows)
    report = plans(rows, physical, addresses, vectors)
    # Keep the work required before a client hook separate from that hook's
    # own stack cost. The free space below the initial SP is not established.
    return dict(
        result="SCOPED_AUDIO_STACK",
        kernel=data["kernel"],
        ELF=data["ELF"],
        source_profile=data["source_profile"],
        instructions=data["instructions"],
        tools={
            **data["tools"],
            **{
                p.name: stack.ros.digest(p)
                for p in (Path(__file__), Path(fs.__file__), Path(fs.typed_fs_physical.__file__))
            },
        },
        startup=init,
        vectors=vectors,
        guards=guards,
        calls={
            n: [dict(site=hex(addresses[n] + off), role=role, live=d + 4) for off, role in calls]
            for n, (d, calls) in DISPATCH.items()
        },
        save_zero_context=dict(
            callers=[hex(addresses[REC] + i) for i in (0x14, 0x340)],
            key=hex(addresses[KEY]),
            persist=hex(addresses["persist"]),
        ),
        close_selector=recording_window(body, ops, addresses[REC], rows[hex(addresses[REC])]["bytes"]),
        physical={hex(k): v["field"] for k, v in sorted(physical.items())},
        plans=report,
        scope=__doc__,
        hardware=False,
        stack_capacity_proven=False,
        recording_inherited_selector_proven=False,
        unconditional_task_bound_proven=False,
        whole_system_stack_bound_proven=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("elf", "kernel", "opcodes", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    profile = Path(__file__).resolve().parents[1] / "profiles/system-c-recovery-9288s.json"
    report = analyze(args.elf, args.kernel, profile, args.opcodes)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2, sort_keys=True)
    print({n: v["combined_scoped"]["peak"] for n, v in report["plans"].items()})
