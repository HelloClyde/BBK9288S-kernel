# SPDX-License-Identifier: Apache-2.0
"""Conditional synchronous stack bound for the firmware's built-in MOpen route.

Assume exclusively playback for stream type 7, a successful untampered MOpen
and valid live handle, stream and decoder records. Require the installed
codec vectors, no client replacement of MixerData or MixerFinished, and no
lyric callbacks. Use a valid NAND family and copy-back configuration.
Completion and data request are charged as real calls. The opening task,
arbitrary clients, IRQ nesting, available stack capacity, overlay execution,
real hardware and asynchronous state changes remain outside this bound.
"""

import argparse, gzip, hashlib, io, json, struct
from pathlib import Path
from elftools.elf.elffile import ELFFile
import audio_stack as a
from audio_stack import Image, fetch, fs, image_bytes, require, stack

if not __debug__:
    raise RuntimeError("Mixer graph requires enabled assertions")
MIX_PINS = {
    "native_audio_MOpen": "b2bd737ee6c89ba6cf975938bd46213c4d477a38e4bb4c436e1417e7b465b92a",
    "native_audio_MixerData": "bdd54616ea93514b9e43ffbb548633ac16ac80d15b9ce2c43519196f074f8dad",
    "native_audio_MixerFinished": "6ed29a94d156294be70b8d8b58e11f633f8811fb0846aba073a44e773f743710",
    "native_audio_MClose": "cf780e40f2ad34f6de8bce0557642aad0cdb7547341e287a66af8af49dd2355e",
    "native_audio_Close": "67fd3d1ceb87d1d1afb86025eebfff6bb874efade805239e278e51ccdb78979e",
    "native_audio_Open": "f9e974f4c96ec7dd62bcf9d4e9caf545e89a86ffa43f3442cba3b04eab63785c",
    "native_audio_codec_OpenMIX": "87427e19b782b917d13cd2c9342cbff5689a4d1e002b7a4bc2e0f5a716295240",
}


# Use the same relocation normalization as audio_stack, restricted to seven
# additional producers. Keep the original audio_stack and its proof unchanged.
def mixer_signatures(elf, body, ops):
    symbols = elf.get_section_by_name(".symtab")
    # For each RELA triple verify the decoded value and destination symbol.
    # Normalize the address operand only. Keep its register or branch form,
    # delay slot, surrounding instruction bytes, symbolic target and addend.
    guards = {}
    addresses = {}
    pool = elf.get_section(symbols["sh_link"]).data()
    sub = {
        a: pool[k : pool.index(bytes([0]), k)].decode()
        for k, a, z, i, j, u in struct.iter_unpack("<IIIBBH", symbols.data())
        if z > 0
    }
    indexed = {}
    for n in MIX_PINS:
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
        if n == "native_audio_codec_OpenMIX":
            # This slot address was a literal in the earlier C source. The
            # C array now produces one more ABS relocation triple. Check
            # its symbol, offset and final machine operand as well as the
            # normalized signature, which by itself omits the resolved value.
            require([item for item in ids if item[1] == 3] ==
                    [[46, 3, "native_audio_ram_mix_contexts", 0],
                     [120, 3, "mix_wave_header44", 0]],
                    "OpenMIX context array reference")
            slot = mem.decode(start + 46)
            require(slot.base == "ld.w" and (slot.word & 15) == 0
                    and fs.immediate(slot) == 0x2319C1C, "OpenMIX slot operand")
        guards[n] = hashlib.sha256(raw + json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
    return guards, addresses


REQ = "native_audio_MixerData"
FIN = "native_audio_MixerFinished"
CLOSE = "native_audio_Close"
MCLOSE = "native_audio_MClose"


def analyze(elf, kernel, profile, opcodes):
    digest = stack.ros.digest
    require(
        digest(Path(a.__file__)) == "e842c3a637131a951c04f2f26bf40ec663accf0558ad074bae38c44cfbae59a9",
        "audio stack graph changed",
    )
    data = a.stack.analyze(elf, kernel, profile, opcodes)
    rows = data["functions"]
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))["entries"]
    image = ELFFile(io.BytesIO(elf.read_bytes()))
    guards, addresses, sites = a.signatures(image, body, ops)
    assert guards == a.PINS
    a.check_sites(body, ops, addresses, rows)
    vectors = a.slots(image, body, ops, addresses, sites)
    physical = a.physical_sites(elf, body, ops, json.loads(profile.read_bytes()), rows)
    assert len(vectors) == 64 and len(physical) == 52
    gx, entries = mixer_signatures(image, body, ops)
    require(gx == MIX_PINS, "unreviewed mixer signatures")
    startup = a.startup(image, body, ops, addresses[a.ROOT])
    for n, expected, extent in (("mix_contexts", 0x2319C1C, 40), ("mixer", 0x2319C44, 12)):
        sec, pc, z = a.fetch(image, image.get_section_by_name(".symtab"), "native_audio_ram_" + n)
        require(sec["sh_type"] == "SHT_NOBITS" and (pc, z) == (expected, extent), "mixer callback RAM")
    for n, v in vectors.items():
        require(rows[v["target"]]["name"] == n, "mixer vector provider " + n)

    addresses.update(entries)
    for n, t in entries.items():
        assert rows[hex(t)]["name"] == n

    def region(n, k, s):
        x = addresses[n] + k
        return a.image_bytes(body, x, x + s).hex()

    def op(n, k):
        st = addresses[n]
        return a.Image(body, a.stack.BASE, st, st + rows[hex(st)]["bytes"], ops).decode(st + k)

    # Prove MOpen's three callback fields from the installed provider references.
    assert (
        a.fs.immediate(op("native_audio_MOpen", 0x2E)) == entries[FIN]
        and a.fs.immediate(op("native_audio_MOpen", 0x38)) == entries[REQ]
    )
    assert (
        region("native_audio_MOpen", 0x34, 4) == "505c4a5c"
        and region("native_audio_MOpen", 0x3E, 2) == "6a5c"
    )
    assert op("native_audio_MOpen", 0x44).target == entries["native_audio_Open"]
    assert op("native_audio_Open", 0xFA).target == entries["native_audio_codec_OpenMIX"]
    assert region("native_audio_codec_OpenMIX", 0x90, 8) == "18c0cb3074c0ab3c"
    assert region("native_audio_Open", 0x190, 16) == "14c03b3034c00b3c10c03b3030c00b3c"
    assert op(FIN, 0).target == entries[MCLOSE] and op(MCLOSE, 0x14).target == entries[CLOSE]
    close_row = rows[hex(entries[CLOSE])]
    assert close_row["own_or_ros"] == 540 and close_row["blockers"] == [
        dict(at=hex(entries[CLOSE] + off), reason="indirect call", live=544) for off in (0x70, 0xCC)
    ]
    for o, k, reg in ((0x64, 6, 10), (0xC2, 1, 1)):
        ins = op(CLOSE, o)
        assert ins.base == "add" and (ins.ext[0] << 13 | ins.ext[1]) == 0x23198E8 + k * 32
        assert ins.word & 15 == 10 and (ins.word >> 4) & 15 == reg
    assert region(CLOSE, 0x60, 4) == "1a2e2a8c" and region(CLOSE, 0x6A, 8) == "aa30363017500a07"
    assert region(CLOSE, 0xBC, 2) == "218c" and region(CLOSE, 0xC8, 6) == "a03036300006"

    def measure(families):
        initial = a.base_graph(rows, physical, families)
        base = a.stack.solve(initial)
        assert entries[FIN] not in base and entries[CLOSE] not in base and addresses[a.MIX] not in base
        assert base[entries[REQ]][0] == 40
        g, ends = a.profile_graph(initial, addresses, vectors, include_mix=True, record=False)
        # Keep ordinary direct calls even when their branch conditions are false for MIX.
        for n in (a.PLAY, a.MIX):
            addr = addresses[n]
            task = g[addr]
            calls = list(task["calls"])
            for site, role, depth in ends[addr]:
                if role == "lyric":
                    continue
                target = entries[{"finished": FIN, "data_request": REQ}[role]]
                calls.append((site, target, depth, role))
            g[addr] = dict(task, calls=calls)
        addr = entries[CLOSE]
        task = g[addr]
        calls = list(task["calls"])
        for off, method in ((0x70, "Write"), (0xCC, "Close")):
            key = a.provider(method, "MIX")
            target = int(vectors[key]["target"], 16)
            assert rows[hex(target)]["name"] == key
            calls.append((addr + off, target, 544, method))
        g[addr] = dict(task, calls=calls, stops=[])
        # First keep every codec target as a conservative over-approximation.
        bounds = a.stack.solve(g)
        assert addresses[a.ROOT] in bounds
        general = bounds[addresses[a.ROOT]][0]
        addr = addresses[a.PLAY]
        task = g[addr]
        calls = [
            (p, t, d, k)
            for p, t, d, k in task["calls"]
            if k not in ("Seek", "Read", "Status", "Close")
            or t == int(vectors[a.provider(k, "MIX")]["target"], 16)
        ]
        require(len(task["calls"]) - len(calls) == 28, "four selector groups of eight")
        g[addr] = dict(task, calls=calls)
        bounds = a.stack.solve(g)

        def chain(root):
            current = addresses[root]
            path = []
            while True:
                peak, step = bounds[current]
                path.append(
                    dict(
                        name=rows[hex(current)]["name"],
                        pc=hex(current),
                        peak=peak,
                        at=hex(step[0]) if step else None,
                        live=peak - bounds[step[1]][0] if step else None,
                    )
                )
                if not step:
                    break
                current = step[1]
            return path

        roots = (a.ROOT, a.PLAY, a.MIX, REQ, FIN, MCLOSE, CLOSE)
        chains = {n: chain(n) for n in roots}
        peaks = {n: p[0]["peak"] for n, p in chains.items()}
        require(
            peaks
            == {a.ROOT: 2932, a.PLAY: 2900, a.MIX: 64, REQ: 40, FIN: 660, MCLOSE: 656, CLOSE: 648},
            "re-audit mixer frames",
        )
        require(
            [d["name"] for d in chains[a.ROOT]][:5] == [a.ROOT, a.PLAY, FIN, MCLOSE, CLOSE],
            "completion depth chain",
        )
        # Negative cases must reopen the graph if any real callback endpoint is unclassified.
        tests = []
        for n, role in (
            (a.MIX, "data_request"),
            (a.PLAY, "finished"),
            (CLOSE, "Close"),
            (CLOSE, "Write"),
        ):
            addr = addresses[n]
            bad = g.copy()
            assert any(k == role for p, t, d, k in g[addr]["calls"])
            bad[addr] = dict(g[addr], stops=[{"missing": role}])
            assert addresses[a.ROOT] not in a.stack.solve(bad)
            tests.append([n, role])
        return dict(peaks=peaks, conservative_all_codec_peak=general, paths=chains, blocked=tests)

    results = {k: measure(v) for k, v in [("family0", [0]), ("family1", [1]), ("either", [0, 1])]}
    return dict(
        result="SCOPED_BUILTIN_MIXER",
        ELF=data["ELF"],
        kernel=data["kernel"],
        source_profile=data["source_profile"],
        instructions=data["instructions"],
        tools={
            **data["tools"],
            **{
                p.name: digest(p)
                for p in (
                    Path(__file__),
                    Path(a.__file__),
                    Path(fs.__file__),
                    Path(fs.typed_fs_physical.__file__),
                )
            },
        },
        startup=startup,
        guards=gx,
        entries={n: hex(pc) for n, pc in entries.items()},
        vectors=len(vectors),
        physical=len(physical),
        plans=results,
        scope=__doc__,
        hardware=False,
        stack_capacity_proven=False,
        arbitrary_client_bound_proven=False,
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
    with args.out.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, sort_keys=True)
    print({name: plan["peaks"][a.ROOT] for name, plan in report["plans"].items()})
