# SPDX-License-Identifier: Apache-2.0
"""Check the installed ROS registration table and all 40 linked references.

The same RAM bank is shared by several slots. A correct value alone cannot
distinguish them. Check each consumer's exact symbolic relocation triple,
the complete C33 address load and the matching pointer or halfword read.
Relative sites track link placement, but any code generation change within
a reviewed sequence requires renewed validation. This is a static check.
"""

import argparse, gzip, hashlib, io, json, struct
from pathlib import Path
from collections import Counter
from elftools.elf.elffile import ELFFile
from native_flow import Image
from fs_stack import immediate
import ros_roots

# Service suffix, function-relative offset, slot name, address register,
# result register and intervening instruction bytes (little endian).
SITES = (
    ("sys_clk_body", 12, "tick_step", 11, 14, "ca2cd430"),
    ("set_flg_body", 28, "flag_set", 10, 10, ""),
    ("clr_flg_body", 22, "flag_clear", 11, 11, "046ca6aa"),
    ("twai_flg_body", 74, "flag_wait", 10, 10, ""),
    ("ref_flg_body", 26, "flag_reference", 10, 10, "4c2e"),
    ("snd_msg_body", 36, "mail_send", 11, 1, "a6aa"),
    ("trcv_msg_body", 68, "mail_receive", 10, 10, ""),
    ("ref_mbx_body", 26, "mail_reference", 10, 10, "4c2e"),
    ("vcre_mpl", 34, "create_mpl", 10, 10, "568c046c"),
    ("vcre_mpf", 48, "create_mpf", 10, 10, "568c046c"),
    ("tget_blk_body", 76, "get_mpl", 11, 3, "578c"),
    ("tget_blf_body", 82, "get_mpf", 10, 2, "578c"),
    ("rel_blk_body", 20, "release_mpl", 10, 10, "568c08c0086c"),
    ("rel_blf_body", 20, "release_mpf", 10, 10, "568c10c0086c"),
    ("ref_mpl_body", 12, "ref_mpl", 10, 10, "578c"),
    ("ref_mpf_body", 16, "ref_mpf", 10, 1, "578c"),
    ("vcre_mbf", 46, "create_mbf", 11, 11, "046c7822a6aa"),
    ("tsnd_mbf_body", 80, "send_mbf", 12, 6, "b6aa"),
    ("trcv_mbf_body", 78, "receive_mbf", 11, 11, "a8aa"),
    ("ref_mbf_body", 20, "query_mbf", 10, 10, ""),
    ("ref_sem_body", 26, "semaphore_reference", 10, 10, "4c2e"),
    ("sig_sem_body", 26, "semaphore_signal", 10, 10, ""),
    ("twai_sem_body", 66, "semaphore_wait", 11, 6, "a6aa"),
    ("chg_pri_body", 30, "priority", 10, 10, ""),
    ("rel_wai_body", 18, "release_wait", 11, 1, "a6aa"),
    ("task_query_body", 22, "query_task", 10, 10, ""),
    ("sus_tsk_body", 18, "suspend", 10, 10, ""),
    ("rsm_tsk_body", 18, "resume", 10, 10, ""),
    ("vcre_tsk", 36, "create_task", 11, 11, "046ca6aa"),
    ("sta_tsk_body", 18, "start_task", 11, 7, "a6aa"),
    ("ter_tsk_body", 18, "terminate_task", 11, 1, "a6aa"),
    ("def_cyc_body", 36, "define_cyclic", 11, 6, "016ca6aa"),
    ("def_cyc_body", 80, "define_cyclic", 11, 1, "a6aa"),
    ("act_cyc_body", 24, "activate_cyclic", 11, 1, "ffdfc46ca6aa"),
    ("def_alm_body", 40, "define_alarm", 11, 2, "a6aa"),
    ("def_alm_body", 148, "define_alarm", 11, 6, "026ca6aa"),
    ("ref_cyc_body", 20, "query_cyclic", 10, 10, ""),
    ("ref_alm_body", 20, "query_alarm", 10, 10, ""),
    ("wup_tsk_body", 18, "wakeup", 11, 1, "a6aa"),
    ("can_wup_body", 22, "cancel_wakeup", 10, 10, ""),
)


def need(ok, detail):
    if not ok:
        raise ValueError("ROS read: " + detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def root(name):
    return "native_ros_" + name + ("" if name == "tick_step" else "_root")


def check_read(label, code, perms, operations, pc, symbol, loaded, reg, result, between, refs):
    need(perms & 7 == 6, label + " executable section")
    need(refs == [(pc + i * 2, 3 + i, symbol, 0) for i in range(3)], label + " relocation")
    end = pc + len(code)
    mem = Image(code, pc, pc, end, operations)
    at = mem.decode(pc)
    need(
        at.end == pc + 6 and at.base == "ld.w" and at.word & 15 == reg and immediate(at) == loaded,
        label + " address",
    )
    need(code[6:-2] == between, label + " interleaving")
    fetch = mem.decode(end - 2)
    kind = "ld.uh" if symbol == "native_ros_tick_step" else "ld.w"
    encoding = (0x2C00 if kind == "ld.uh" else 0x3000) | (reg << 4) | result
    need(
        not fetch.ext and fetch.end == end and fetch.base == kind and fetch.word == encoding,
        label + " dereference",
    )
    return kind


def verify(elf, opcodes, kernel=None):
    table, record = ros_roots.inspect(elf)
    image = ELFFile(io.BytesIO(elf))
    table_symbols = image.get_section_by_name(".symtab")
    need(table_symbols is not None, "missing symbols")
    strings = image.get_section(table_symbols["sh_link"]).data()
    names = {}
    refs = {}
    for i, (k, v, z, t, h, index) in enumerate(struct.iter_unpack("<IIIBBH", table_symbols.data())):
        if t not in (17, 18):
            continue
        name = strings[k : strings.index(b"\0", k)].decode()
        if name in ros_roots.ROOTS:
            need(v == ros_roots.ROOTS[name] and t == 17, "slot " + name)
            refs[i] = name
        if name.startswith("native_ros_") and t == 18:
            need(name not in names, "duplicate " + name)
            names[name] = (v, z, index)
    need(len(refs) == 38 and set(refs.values()) == set(ros_roots.ROOTS), "slot inventory")
    operands = {}
    used = Counter()
    for section in image.iter_sections():
        if section["sh_type"] != "SHT_RELA":
            continue
        need(
            image.get_section(section["sh_link"]).name == ".symtab" and section["sh_entsize"] == 12,
            "RELA table",
        )
        for pc, info, delta in struct.iter_unpack("<IIi", section.data()):
            if info >> 8 not in refs:
                continue
            key = (section["sh_info"], pc)
            need(key not in operands, "repeated operand")
            operands[key] = (pc, info & 255, refs[info >> 8], delta)
    need(len(operands) == 120, "operand count")
    body = None
    if kernel is not None:
        from knl_format import validate_knl

        validate_knl(kernel)
        body = kernel[64:]
        need(body[ros_roots.BASE - 0x2000000 : ros_roots.END - 0x2000000] == table, "kernel table")
    rows = []
    for short, offset, key, reg, result, pad in SITES:
        label = "native_ros_" + short
        symbol = root(key)
        need(label in names, "missing " + label)
        start, size, idx = names[label]
        site = start + offset
        sect = image.get_section(idx)
        lo = site - sect["sh_addr"]
        gap = bytes.fromhex(pad)
        length = 8 + len(gap)
        need(
            0 <= lo and lo + length <= sect.data_size and 0 <= offset and offset + length <= size,
            label + " range",
        )
        code = sect.data()[lo : lo + length]
        if body is not None:
            need(
                0 <= site - 0x2000000
                and site + length - 0x2000000 <= len(body)
                and body[site - 0x2000000 : site + length - 0x2000000] == code,
                "kernel bytes " + label,
            )
        edges = [operands.pop((idx, site + 2 * i), None) for i in range(3)]
        kind = check_read(
            label,
            code,
            sect["sh_flags"],
            opcodes,
            site,
            symbol,
            ros_roots.ROOTS[symbol],
            reg,
            result,
            gap,
            edges,
        )
        used[symbol] += 1
        rows.append(
            dict(
                service=label,
                address=hex(site),
                slot=symbol,
                slot_address=hex(ros_roots.ROOTS[symbol]),
                instruction=kind,
                read=hex(site + length - 2),
                code_sha256=sha(code),
            )
        )
    need(not operands and len(rows) == 40, "unexpected references")
    need(
        used
        == {
            n: 2 if n in (root("define_alarm"), root("define_cyclic")) else 1 for n in ros_roots.ROOTS
        },
        "per-slot counts",
    )
    return dict(
        result="PASS",
        source=sha(Path(__file__).read_bytes()),
        registry_tool=sha(Path(ros_roots.__file__).read_bytes()),
        elf=sha(elf),
        kernel=sha(kernel) if kernel is not None else None,
        table=record["sha256"],
        slots=len(used),
        sites=len(rows),
        relocations=3 * len(rows),
        reads=rows,
        hardware=False,
        scope=__doc__,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", type=Path, required=True)
    parser.add_argument("--opcodes", type=Path, required=True)
    parser.add_argument("--kernel", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    data = gzip.decompress(options.opcodes.read_bytes())
    report = verify(
        options.elf.read_bytes(),
        json.loads(data)["entries"],
        options.kernel.read_bytes() if options.kernel else None,
    )
    report["opcodes"] = sha(data)
    with options.out.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    print(report["result"], report["slots"], report["sites"], report["relocations"])
