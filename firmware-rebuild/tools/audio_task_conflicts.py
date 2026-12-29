# SPDX-License-Identifier: Apache-2.0
"""Test known physical overlaps around the audio worker.

This read-only audit does not allocate RAM or set a stack capacity.
Use the playback assumptions in audio_task_window and the valid CBI and
NAND assumptions in usb_stack. A single IRQ may interrupt either task.
The ROS interrupt bank is separate. There is no inference about DMA, SDK
reconfiguration, calculated addresses, concurrent clients, arbitrary
recording, nested interrupts or ownership of unassigned memory.
"""
import argparse
import gzip
import io
import json
import struct
from hashlib import sha256
from pathlib import Path

from elftools.elf.elffile import ELFFile

import audio_task_window as window
import usb_stack
from audio_task_window import fetch, image_bytes, require, FRAME, IDLE, TOP

if not __debug__:
    raise RuntimeError("assertions required")

GUI = 0x2280280
USB = 0x2292280
LOW = 0x2268280
DATA_INIT = "native_runtime_initialize_data"
ROS_INIT = "native_ros_sys_ini"
# Each range is half-open. The two console objects border the region.
RAM = {
    "native_runtime_console_state": (LOW - 4, 4),
    "native_console_cursor": (USB, 4),
    "native_ros_init_records40": (0x2319fd0, 8 * 40),
    "native_ros_init_pool_a": (0x231a110, 8 * 32),
    "native_ros_init_pool_b": (0x231a210, 8 * 32),
    "native_ros_first_task": (0x231a310, 8 * 72),
}
# Normal task creation comes from prepare_system_tasks. The same ROS
# providers are exported through the SDK and may be called independently.
EXPORTS = {
    window.CREATE: 0x2000b3c,
    "native_ros_vcre_mbf": 0x2000b40,
    "native_ros_vcre_mpl": 0x2000b44,
    "native_ros_vcre_mpf": 0x2000b48,
    ROS_INIT: 0x2000b5c,
    window.HEAP: 0x200022c,
}
GUARDS = {
    DATA_INIT: "1ff121c51c534c163fa476499a9dce6d672d6a5d4e60cc7fdd190f68b82a1ed7",
    ROS_INIT: "df773d18e1ea1291e8ce3f5959e77fd7c9d874fd69708a614d66a14e093c4520",
}


def disjoint(first, last, floor=LOW, top=USB):
    return 0 <= first < last <= 2**32 and (last <= floor or first >= top)


def owner_ranges(elf, sy, spec):
    records = spec["fixed_RAM_objects"]
    for key, record in records.items():
        start, length = int(record["address"], 0), record["bytes"]
        require(disjoint(start, start + length), "RAM conflict " + key)
    for name, (address, length) in RAM.items():
        rec = records[name]
        sec, start, count = fetch(elf, sy, name)
        require((start, count) == (address, length) == (int(rec["address"], 0), rec["bytes"])
                and sec["sh_type"] == "SHT_NOBITS" and sec["sh_flags"] & 3 == 3, name)
    for sec in elf.iter_sections():
        if sec["sh_flags"] & 2 and sec["sh_size"]:
            require(disjoint(sec["sh_addr"], sec["sh_addr"] + sec["sh_size"]),
                    "allocated section " + sec.name)
    for sym in sy.iter_symbols():
        start = sym["st_value"]
        require(disjoint(start, start + max(1, sym["st_size"])), "symbol " + sym.name)
    regions = [s for s in elf.iter_segments() if s["p_type"] == "PT_LOAD" and s["p_memsz"]
               and not disjoint(s["p_vaddr"], s["p_vaddr"] + s["p_memsz"])]
    require(len(regions) == 1, "RAM segment count")
    region = regions[0]
    require(region["p_filesz"] == 0 and region["p_flags"] == 6 and
            region["p_vaddr"] == region["p_paddr"] <= LOW and
            region["p_vaddr"] + region["p_memsz"] >= USB, "RAM segment coverage")
    return dict(start=hex(LOW), end=hex(USB), static_owners_checked=len(records),
                left="native_runtime_console_state", right="native_console_cursor",
                overlapping_objects=0, file_bytes=0,
                segment=[hex(region["p_vaddr"]), hex(region["p_vaddr"] + region["p_memsz"])])


def read_symbol(elf, sy, body, name):
    sec, base, size = fetch(elf, sy, name)
    pos = base - sec["sh_addr"]
    data = image_bytes(body, base, base + size)
    require(sec["sh_type"] == "SHT_PROGBITS" and len(data) == size and pos >= 0 and
            data == sec.data()[pos:pos + size], "linked bytes " + name)
    return sec, base, data


def initialization(elf, sy, body, ops, boot):
    checked = {}
    for name, expected in GUARDS.items():
        sec, base, data = read_symbol(elf, sy, body, name)
        require(sec["sh_flags"] & 6 == 6 and sha256(data).hexdigest() == expected,
                "startup instructions " + name)
        checked[name] = expected
        code = window.Image(body, window.audio.stack.BASE, base, base + len(data), ops)
        if name == DATA_INIT:
            # LD.W source and destination. CMP / JRUGT exits on the first
            # destination beyond the last byte. Both word pointers increment.
            start, dest, last = [window.fs.immediate(code.decode(base + n)) for n in (0, 6, 12)]
            require((start, dest, last) == (0x225270c, 0x2380000, 0x2395977)
                    and (last + 1 - dest) % 4 == 0 and start + last + 1 - dest == 0x2268084
                    and disjoint(start, start + last + 1 - dest) and disjoint(dest, last + 1),
                    "reset copy aliases RAM")
        else:
            # The pinned body clears the begin/end and pool frontier
            # words. Check the actual LD.W base and loop limit in each
            # of the three loops against the ELF objects, including stride.
            for offset, name, stride in (
                (246, "native_ros_init_records40", 40),
                (314, "native_ros_init_pool_a", 32),
                (368, "native_ros_init_pool_b", 32),
            ):
                reg = code.decode(base + offset)
                cmp = code.decode(base + offset + 6)
                step = code.decode(base + offset + (14 if stride == 40 else 16))
                addr, count = RAM[name]
                require(reg.base == "ld.w" and window.fs.immediate(reg) == addr and
                        cmp.base == "cmp" and window.fs.immediate(cmp) == count and
                        step.base == "add" and window.fs.immediate(step) == stride,
                        "bank initialization " + name)
    begin, end = map(lambda x: int(x, 0), boot["initial_heap"])
    require(disjoint(begin, end) and (begin, end) == (0x2400000, 0x2700000),
            "initial heap")
    return dict(guards=checked, copy_source=[hex(start), hex(start + last + 1 - dest)],
                copy_destination=[hex(dest), hex(last + 1)], initial_heap=[hex(begin), hex(end)],
                reset_empty_ranges=dict(message_buffers=8, variable_pools=8, fixed_pools=8))


def references(elf, sy, body, ops, boot):
    # Check complete relocation units including addends. Look up by
    # resolved target, so a second name for a provider cannot hide a use.
    defs = {fetch(elf, sy, n)[1]: n for n in (*EXPORTS, DATA_INIT)}
    require(len(defs) == len(EXPORTS) + 1, "provider collisions")
    expected = {
        window.CREATE: [int(x["site"], 0) for x in boot["tasks"].values()],
        ROS_INIT: [fetch(elf, sy, window.SETUP)[1] + 16],
        DATA_INIT: [fetch(elf, sy, "native_system_ResetEntry_body")[1] + 24],
        window.HEAP: [fetch(elf, sy, window.INIT)[1] + 0x66],
    }
    targets = {}
    for addr, name in defs.items():
        for site in expected.get(name, ()):
            targets[site] = (7, addr)
            inst = window.Image(body, window.audio.stack.BASE, site, site + 6, ops).decode(site)
            window.typed_timer_vectors.call(inst, addr)
            targets[site + 2], targets[site + 4] = (8, addr), (9, addr)
        if name in EXPORTS:
            site = EXPORTS[name]
            targets[site] = (2, addr)
            require(image_bytes(body, site, site + 4) == struct.pack("<I", addr), "SDK " + name)
    actual = {}
    table = sy.data()
    count = 0
    for sec in elf.iter_sections():
        require(sec["sh_type"] != "SHT_REL", "unexpected REL")
        if sec["sh_type"] != "SHT_RELA":
            continue
        owner = elf.get_section(sec["sh_info"])
        if not owner["sh_flags"] & 2:
            continue
        require(sec["sh_entsize"] == 12 and elf.get_section(sec["sh_link"]).name == ".symtab",
                "relocation table")
        for site, info, add in struct.iter_unpack("<IIi", sec.data()):
            addr = (struct.unpack_from("<I", table, (info >> 8) * 16 + 4)[0] + add) & 0xffffffff
            require(not LOW <= addr < USB, "resolved address in task region")
            if addr in defs:
                kind = info & 255
                length = 4 if kind == 2 else 2
                pos = site - owner["sh_addr"]
                require(site not in actual and pos >= 0 and pos + length <= owner["sh_size"] and
                        owner.data()[pos:pos + length] == image_bytes(body, site, site + length),
                        "conflicting relocation " + hex(site))
                actual[site] = (kind, addr)
            count += 1
    require(actual == targets, "new or missing setup or allocator reference")
    return dict(relocation_count=count, direct_call_sites={n: list(map(hex, sorted(expected.get(n, ()))))
                for n in defs.values()}, sdk_slots={n: hex(site) for n, site in EXPORTS.items()},
                indirect_reconfiguration_excluded=True)


def immediate_sites(elf, sy):
    # Review two-EXT LD.W and R15-address forms. This only catches
    # literal forms and cannot rule out multi-instruction calculations.
    base = fetch(elf, sy, window.SETUP)[1]
    expected = {base + sp: top for _, _, _, top, _, sp, _ in window.TASKS if top < USB}
    if elf.get_section_by_name(".recovered_0061") is not None:
        expected.update({0x20085b4: GUI, 0x20085ca: TOP, 0x20085e0: IDLE})
    seen = {}
    for sec in elf.iter_sections():
        if sec["sh_flags"] & 6 != 6 or sec["sh_type"] != "SHT_PROGBITS":
            continue
        data = sec.data()
        start = sec["sh_addr"]
        for pos in range(start % 2, len(data) - 5, 2):
            a, b, insn = struct.unpack_from("<HHH", data, pos)
            if a & 0xe000 != 0xc000 or b & 0xe000 != 0xc000:
                continue
            value = (a & 8191) << 13 | (b & 8191)
            if insn & 0xfc00 == 0x6c00:
                value = (value << 6) | ((insn >> 4) & 63)
            elif not (insn & 0xf0 == 0xf0 and
                      (0x2000 <= insn < 0x4000 or 0xa800 <= insn < 0xb800)):
                continue
            if LOW <= value < USB:
                site = start + pos
                require(insn in (0x22f9, 0x6c09) and site not in seen and
                        expected.get(site) == value, "unexpected literal at " + hex(site))
                seen[site] = value
    require(seen == expected, "task top literal inventory")
    return {hex(site): hex(x) for site, x in seen.items()}


def pixel_words(elf, sy, body):
    # Two little-endian halfword-aligned matches in the idle-to-worker
    # comparison interval. Establish their actual fields, not their use
    # as pointers. No data is executed or followed.
    results = []
    for symbol, section_name, address, length, site, word, guard in (
        ("native_gui_rom_gbk_font", ".gui_rom_gbk_font", 0x20d40d0, 126*190*32,
         0x214b22c, 0x2285224, "f6dc9086e22981d230e67ada07350f2b5c98f2c6adf77c0ede8102231ad50619"),
        ("native_app_rom_power_images", ".app_rom_power_images", 0x21e5b10, 13*528,
         0x21e67f2, 0x2285586, "3973f0c7571650ce2358d3a3ab60ee6f76e65223bd7afe433ac0443845175a49"),
    ):
        section, origin, data = read_symbol(elf, sy, body, symbol)
        offset = site - origin
        require(section.name == section_name and section["sh_flags"] & 7 == 2 and
                origin == address and len(data) == length and sha256(data).hexdigest() == guard and
                struct.unpack_from("<I", data, offset)[0] == word and IDLE <= word < TOP, symbol)
        if section_name == ".gui_rom_gbk_font":
            index, within = divmod(offset, 32)
            require((index, within) == (15242, 28) and within + 4 <= 32, "glyph bytes")
            field = "glyph[15242][28:32]"
        else:
            index, within = divmod(offset, 528)
            row, col = divmod(within - 16, 8)
            require((index, row, col) == (6, 14, 2) and col + 4 <= 8 and
                    struct.unpack_from("<HHBBBBHHI", data, index*528) ==
                    (16, 16, 0, 2, 0, 0, 32, 64, 512), "icon bytes")
            field = "idioms.rows[14][2:6]"
        results.append(dict(symbol=symbol, field=field, at=hex(site), value=hex(word), sha256=guard))
    return results


def intervals(worker, usb):
    require(worker["result"] == "CONDITIONAL_PLAYBACK_REQUIREMENTS" and
            usb["result"] == "SCOPED_USB_STACK", "report kind")
    for key in ("ELF", "kernel", "instructions", "source_profile"):
        require(worker[key] == usb[key], "report mismatch " + key)
    region = worker["region"]
    require(worker["stack_capacity_proven"] is False and region["available_bytes"] is None and
            region["exclusive_ownership_proven"] is False and worker["interrupt_nesting_proven"] is False
            and worker["whole_system_stack_bound_proven"] is usb["whole_system_stack_bound_proven"] is False,
            "unsupported claim")
    requirements = worker["requirements"]
    extra = requirements["single_irq"]["task_extra"]
    bank = requirements["separate_ros_bank"]
    require(extra == 1172 and bank == 72 and worker["boot"]["initial_SP_delta"] == FRAME,
            "review updated IRQ or frame")
    tasks = {int(n): v for n, v in worker["boot"]["tasks"].items()}
    tops = {1: GUI, 6: IDLE, 5: TOP, 3: USB}
    require(set(tasks) == set(tops), "boot task set")
    for n, top in tops.items():
        require(int(tasks[n]["top"], 0) == top and int(tasks[n]["initial_frame"], 0) == top - FRAME,
                "task initial frame")
    plans = {}
    for family in ("family0", "family1", "either"):
        other = usb["plans"][family]
        require(other["deepest"][0]["name"] == usb_stack.TASK and
                other["deepest"][0]["peak"] == other["peak"] > 0, "USB peak")
        # Initial frames are gone when these tasks run. Compare two
        # conservative windows, even if the single IRQ can affect only one.
        low_usb = USB - max(FRAME, other["peak"] + extra)
        require(low_usb >= TOP, "USB stack reaches worker")
        routes = {}
        for mode in ("ordinary", "built_in_MIX"):
            r = requirements["plans"][family][mode]
            sync = r["synchronous"]["synchronous"]
            require(sync > 0 and r["synchronous"] == window.compare(sync, 0) and
                    r["single_irq"] == window.compare(sync, extra), "worker arithmetic")
            low_audio = TOP - max(FRAME, sync + extra)
            require(low_audio >= IDLE and low_audio >= GUI, "worker reaches lower initial frame")
            routes[mode] = dict(required=TOP - low_audio, interval=[hex(low_audio), hex(TOP)],
                                to_idle_top=low_audio - IDLE)
        plans[family] = dict(audio=routes, usb_sync=other["peak"], usb_required=USB - low_usb,
                             usb_interval=[hex(low_usb), hex(USB)], usb_to_audio_top=low_usb - TOP)
    return dict(per_family=plans, single_irq_extra=extra, separate_ros_bank=bank,
                initial_frame=FRAME, frame_added_to_playback=False)


def summarize(elf, kernel, profile, opcodes, worker, usb):
    result = intervals(worker, usb)
    raw, rom = elf.read_bytes(), kernel.read_bytes()
    table = gzip.decompress(opcodes.read_bytes())
    source = profile.read_bytes()
    digests = {}
    for key, content in (("ELF", raw), ("kernel", rom), ("instructions", table),
                         ("source_profile", source)):
        digests[key] = sha256(content).hexdigest()
        require(digests[key] == worker[key], "stale " + key)
    tools = {}
    for record, expected in ((worker, window), (usb, usb_stack)):
        require(Path(expected.__file__).name in record["tools"], "tool inventory")
        for name, digest in record["tools"].items():
            require(Path(name).name == name and name.endswith(".py") and
                    sha256(Path(window.__file__).with_name(name).read_bytes()).hexdigest() == digest,
                    "stale tool " + name)
            tools[name] = digest
    tools[Path(__file__).name] = sha256(Path(__file__).read_bytes()).hexdigest()
    image = ELFFile(io.BytesIO(raw))
    sy = image.get_section_by_name(".symtab")
    body, ops = rom[64:], json.loads(table)["entries"]
    boot = window.startup(image, body, ops)
    require(json.loads(json.dumps(boot)) == json.loads(json.dumps(worker["boot"])), "boot details")
    owners = owner_ranges(image, sy, json.loads(source))
    initial = initialization(image, sy, body, ops, boot)
    calls = references(image, sy, body, ops, boot)
    calls["reviewed_literals"] = immediate_sites(image, sy)
    require(calls["relocation_count"] == worker["region"]["relocations_checked"], "relocation count")
    pixels = pixel_words(image, sy, body)
    return dict(result="CHECKED_SCOPED_AUDIO_CONFLICTS", **digests, tools=tools,
                boot=boot, intervals=result, owners=owners, initialization=initial, calls=calls,
                resource_matches=pixels, exclusive_ownership_proven=False, available_bytes=None,
                stack_capacity_proven=False, interrupt_nesting_proven=False, hardware=False,
                whole_system_stack_bound_proven=False, scope=__doc__)


def analyze(elf, kernel, profile, opcodes):
    args = elf, kernel, profile, opcodes
    return summarize(*args, window.analyze(*args), usb_stack.analyze(*args))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("elf", "kernel", "opcodes", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    profile = Path(__file__).resolve().parents[1] / "profiles/system-c-recovery-9288s.json"
    report = analyze(args.elf, args.kernel, profile, args.opcodes)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2, sort_keys=True)
    print(json.dumps(report["intervals"]["per_family"]["either"]))
