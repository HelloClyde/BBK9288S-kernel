# SPDX-License-Identifier: Apache-2.0
"""Bound synchronous machine stack depth in the restored ROS paths.

The depth is relative to the callee's entry SP. Add four bytes when
budgeting the caller's CALL. Follow direct calls, materialized C prologues
and explicit scheduler tail jumps. Stop at the idle loop, at a restored
task's incoming SP, and at RET/RETI. A separate column accounts for the
single IRQ bank saved by ent_int. No asynchronous or nested interrupt,
arbitrary function pointer, hardware stack region or whole task is covered.
"""

import argparse
import gzip
import hashlib
import io
import json
import re
import struct
from collections import defaultdict
from pathlib import Path

import audit_c_stack as audit
import compiler_integer_exports
from elftools.elf.elffile import ELFFile
from knl_format import validate_knl
from native_flow import Image


def sha(b):
    return hashlib.sha256(b).hexdigest()


def digest(p):
    return sha(p.read_bytes())


def require(v, m):
    if not v:
        raise ValueError(m)


ROS = "native_ros_"
SCHED = ROS + "schedule"
SAVE = SCHED + "_save_context"
SELECT = SCHED + "_select"
IRQ_END = ROS + "irq_finish"
ENT = ROS + "ent_int"
EXIT = (ROS + "ret_int", ROS + "ret_tmr")
HEAD = (
    "system_start",
    "service_reti",
    "service_reti_arg5",
    "queue_psr",
    "cpu_lock",
    "cpu_unlock",
    "schedule_entry",
    "schedule_save",
    "schedule_restore",
    "clock_psr",
    "irq_enter",
    "irq_entry",
    "irq_finish",
)


class Closure:
    def __init__(self, elf, boot, ops, spec):
        e = ELFFile(io.BytesIO(elf.read_bytes()))
        st = e.get_section_by_name(".symtab")
        strings = e.get_section(st["sh_link"]).data()
        # Keep both public spellings for instruction decoding. Only a verified
        # compiler alias can share its provider's graph node and stack frame.
        aliases = compiler_integer_exports.verify(elf, spec)
        self.sy = {}
        self.pc = {}
        self.dupes = set()
        self.names = defaultdict(list)
        for k, a, n, b, c, i in struct.iter_unpack("<IIIBBH", st.data()):
            if not k:
                continue
            nm = strings[k : strings.index(b"\0", k)].decode()
            self.sy[nm] = a
            if nm in aliases:
                continue
            if b & 15 == 2 and n:
                if a in self.pc:
                    self.dupes.add(a)
                self.pc[a] = (nm, n)
                self.names[nm].append(a)
        self.public = [f["name"] for f in spec["functions"] if f["name"].startswith(ROS)]
        self.boundaries = {}
        for f in spec["functions"] + spec["cpu_support"]:
            k = f.get("cpu_boundary", f).get("kind")
            if k in HEAD and f["name"].startswith(ROS):
                self.boundaries[f["name"]] = k
        self.sections = list(
            (section["sh_addr"], section["sh_addr"] + section["sh_size"], section)
            for section in e.iter_sections()
            if section["sh_flags"] & 6 == 6 and section["sh_size"]
        )
        import clock_entry_audit as clock
        self.clock_layout = clock.layout(elf.read_bytes())
        self.path = []
        self.functions = {}
        self.edges = []
        self.raw = boot
        self.ops = ops
        self.symbols = {}
        self.by_name = {k: r[0] for k, r in self.names.items() if len(r) == 1}

    def unit(self, name):
        return self.visit(self.by_name[name])

    def visit(self, addr):
        # Acyclic inter-function calls give a finite bound. Intraprocedural
        # backedges must arrive at the same stack depth and on the same bank.
        require(addr not in self.path, ("recursive edge", addr))
        require(addr in self.pc and addr not in self.dupes, ("nonunique entry", hex(addr)))
        name, n = self.pc[addr]
        if name == self.clock_layout["local_continuation"]:
            raise ValueError("clock continuation cannot be entered separately")
        if name == "native_ros_sys_clk":
            parts = self.clock_layout
            require(addr == int(parts["public_entry"], 16) and n == parts["public_bytes"],
                    "clock prefix extent")
            require(self.pc[addr+n] == (parts["local_continuation"], parts["local_bytes"]),
                    "clock continuation extent")
            # Walk through both symbols on the same bank. No CALL slot is
            # allocated between the PSR snapshot and the C mask prologue.
            n += parts["local_bytes"]
        end = addr + n
        require(name in self.by_name, ("nonunique name", name))
        if name in self.functions:
            return self.functions[name]
        candidates = [t for a, b, t in self.sections if a <= addr and end <= b]
        require(len(candidates) == 1, ("executable section extent", name))
        section = candidates[0]
        off = addr - section["sh_addr"]
        require(
            addr >= 0x2000000
            and section.data()[off : off + n] == self.raw[addr - 0x2000000 : end - 0x2000000],
            ("installed code and ELF differ", name),
        )
        self.path.append(addr)
        kind = self.boundaries.get(name)
        mem = Image(self.raw, 0x2000000, addr, end, self.ops)
        pc = addr
        decoded = {}
        slots = set()
        while pc < end:
            op = mem.decode(pc)
            require(
                op.end <= end and not op.mnemonic.startswith("."),
                ("unknown", name, hex(pc), op.text),
            )
            decoded[pc] = op
            if op.delayed:
                slots.add(op.end)
            pc = op.end
        require(pc == end, ("size", name))
        if kind:
            body = None if name == IRQ_END else end
            frame = audit.cpu_boundary(mem, addr, end, kind, body, self.sy)
        else:
            frame = audit.own_frame(mem, addr, end)
        self.symbols[name] = dict(
            address=hex(addr), size=n, code=sha(self.raw[addr - 0x2000000 : end - 0x2000000])
        )
        if name == "native_ros_sys_clk":
            self.symbols[name]["size"] = self.clock_layout["public_bytes"]
            self.symbols[name]["code"] = sha(self.raw[addr - 0x2000000 : addr - 0x2000000 + 4])
            self.symbols[name]["transfer"] = self.clock_layout
        stack_peak = 0
        limit = 0
        longest = [name]
        seen = {}
        calls = []
        terms = []
        irq_max = 0

        def apply(ins, d):
            if ins.base in ("pushn", "popn"):
                require(not ins.ext, ("pfx push", name))
                d += (1 if ins.base == "pushn" else -1) * 4 * ((ins.word & 15) + 1)
            elif re.match(r"(sub|add) %sp, ", ins.text):
                require(not ins.ext, ("unknown SP magnitude", name))
                d += (1 if ins.base == "sub" else -1) * 4 * (ins.word & 1023)
            elif re.search(r"(?:%sp,|\[%sp\]\+)", ins.text):
                raise ValueError(("unhandled stack write", name, ins.text))
            if "[%sp" in ins.text:
                require(
                    (
                        ins.base == "ld.w"
                        or ins.base in ("ld.uh", "ld.ub", "ld.b", "ld.h")
                        and ", [%sp+" in ins.text
                    )
                    and not ins.ext
                    and "[%sp+" in ins.text,
                    ("unexpected SP access", ins.text),
                )
            if ins.text.startswith("ld.w [%sp+"):
                pos = 4 * ((ins.word >> 4) & 63)
                require(
                    not ins.ext and pos + 4 <= d, ("stack store above frame", name, ins.text, d)
                )
            return d

        # Depth is measured downward from this function's entry. An IRQ exit
        # releases the incoming CALL word before it calls policy. The separate
        # IRQ bank is allowed only at the two exact, machine-verified stack swaps.
        pending = [(addr, 0, "entry")]
        while pending:
            pc, d, bank = pending.pop()
            off = pc - addr
            if pc in seen:
                require(
                    seen[pc] == (d, bank), ("inconsistent joins", name, off, seen[pc], d, bank)
                )
                continue
            require(
                pc in decoded and pc not in slots,
                ("target not a normal opcode boundary", name, off),
            )
            seen[pc] = d, bank
            ins = decoded[pc]
            follow = ins.end
            require(
                ins.mnemonic
                in {
                    "ld.w",
                    "ld.h",
                    "ld.b",
                    "ld.ub",
                    "ld.uh",
                    "add",
                    "sub",
                    "cmp",
                    "mlt.w",
                    "or",
                    "and",
                    "not",
                    "sll",
                    "sra",
                    "pushn",
                    "popn",
                    "ret",
                    "ret.d",
                    "reti",
                    "call",
                    "jreq",
                    "jrne",
                    "jp",
                    "jp.d",
                    "jrgt",
                    "jrlt",
                    "jrle",
                    "jrge",
                    "jrult",
                    "jrugt",
                    "jrule",
                    "jruge",
                },
                ("unsupported opcode", name, off, ins.text),
            )
            if ins.text.startswith("ld.w %sp, "):
                if name == SELECT:
                    require(
                        off in (30, 40) and d == 0 and bank == "entry" and ins.word == 0xA081,
                        "selector stack",
                    )
                    terms.append(["selected task SP", off, d])
                    continue
                if name == ENT:
                    if off == 12 and d == 8 and bank == "entry":
                        bank = "irq"
                        d = 0
                    elif off == 110 and d == 68 and bank == "irq":
                        bank = "entry"
                        d = 8
                    else:
                        raise ValueError(("entry stack", off, d))
                elif name == IRQ_END:
                    if off == 18 and d == 4 and bank == "entry":
                        bank = "irq"
                        d = 68
                    elif off == 36 and d == 8 and bank == "irq":
                        bank = "entry"
                        d = 4
                    else:
                        raise ValueError(("exit stack", off, d))
                else:
                    raise ValueError(("stack switch", name, off))
            else:
                d = apply(ins, d)
            if ins.delayed:
                require(follow in decoded, ("missing delay slot", name))
                slot = decoded[follow]
                require(
                    not slot.relative
                    and slot.base
                    in (
                        "ld.w",
                        "ld.b",
                        "ld.ub",
                        "ld.uh",
                        "ld.h",
                        "cmp",
                        "pushn",
                        "popn",
                        "add",
                        "sub",
                        "and",
                        "or",
                        "not",
                        "sll",
                        "sra",
                        "mlt.w",
                    )
                    and not slot.delayed,
                    ("delay flow", name, off),
                )
                after = apply(slot, d)
                follow = slot.end
                require(after == d or ins.base != "call", ("delayed SP change", name))
                if bank == "entry":
                    stack_peak = max(stack_peak, d)
                else:
                    irq_max = max(irq_max, d)
                d = after
            require(d >= (-4 if name in EXIT else 0), ("underflow", name, d))
            if bank == "entry":
                stack_peak = max(stack_peak, d)
                if d > limit:
                    limit = d
                    longest = [name]
            else:
                irq_max = max(irq_max, d)
            if ins.base in ("ret", "reti", "rets"):
                require(bank == "entry" and ins.base != "rets", ("exit bank", name))
                expected = (
                    {82: 8, 108: 0}[off] if name == IRQ_END else 4 if ins.base == "reti" else 0
                )
                require(d == expected, ("exit depth", name, off, d, expected))
                terms.append([ins.base, off, d])
                continue
            if ins.base in ("call", "jp"):
                require(ins.relative, ("dynamic transfer", name, off))
            if ins.relative:
                if ins.base == "call" or not addr <= ins.target < end:
                    call = ins.base == "call"
                    child = self.visit(ins.target)
                    if not call:
                        require(
                            ins.base == "jp"
                            and (name, child["name"], d)
                            in (
                                (SCHED, SAVE, 24),
                                (SAVE, SELECT, 0),
                                (IRQ_END, SAVE, 72),
                                (IRQ_END, SELECT, 0),
                                (EXIT[0], IRQ_END, -4),
                                (EXIT[1], IRQ_END, -4),
                            ),
                            ("tail", name, off, d),
                        )
                    elif child["name"] in (ENT, *EXIT, SAVE, SELECT, IRQ_END) and not (
                        name == ROS + "sys_sta" and child["name"] == SELECT
                    ):
                        raise ValueError(("nonordinary CALL", name, off))
                    # CALL keeps a return address alive in the parent's stack.
                    # Neither of the dispatch tail jumps allocates a return slot.
                    total = d + 4 * int(call) + child["peak"]
                    edge = dict(
                        name=child["name"], at=off, kind=ins.base, live=d, bank=bank, total=total
                    )
                    calls.append(edge)
                    self.edges.append((name, child["name"]))
                    if bank == "entry":
                        if total > limit:
                            limit = total
                            longest = [name] + child["longest"]
                    else:
                        irq_max = max(irq_max, total)
                    if not call:
                        terms.append(["tail", off, d])
                        continue
                else:
                    if ins.target == pc and name == SELECT:
                        require(off == 14 and d == 0, "idle loop")
                        terms.append(["idle", off, d])
                        continue
                    pending.append((ins.target, d, bank))
                    if ins.base == "jp":
                        continue
            pending.append((follow, d, bank))
        require(terms, ("no exit", name))
        # Compare the separately implemented own-frame audit. Its value for
        # ent_int is the 68 saved IRQ bytes, while the caller sees 8 bytes.
        require(
            stack_peak == frame["machine_own_frame_max_bytes"]
            or name == ENT
            and stack_peak == 8
            and frame["machine_own_frame_max_bytes"] == 68,
            ("own", name, stack_peak, frame["machine_own_frame_max_bytes"]),
        )
        require(irq_max == {ENT: 72, IRQ_END: 68}.get(name, 0), ("bank", name, irq_max))
        self.path.pop()
        result = dict(
            name=name,
            kind=kind or "C",
            own=stack_peak,
            peak=limit,
            longest=longest,
            bank=irq_max,
            calls=sorted(calls, key=lambda c: c["at"]),
            terminals=sorted(terms),
        )
        self.functions[name] = result
        return result

    def all(self):
        for k in self.public:
            self.unit(k)
        self.unit(IRQ_END)
        return self.functions


def analyze(elf, kernel, profile, opcodes):
    raw = kernel.read_bytes()
    validate_knl(raw)
    op = json.loads(gzip.decompress(opcodes.read_bytes()))["entries"]
    v = Closure(elf, raw[64:], op, json.loads(profile.read_bytes()))
    services = sorted(n for n, k in v.boundaries.items() if k.startswith("service_reti"))
    for name in services:
        v.unit(name)
    summary = dict(
        service_entries=len(services),
        service_reachable_functions=len(v.functions),
        service_call_sites=len(v.edges),
    )
    rows = v.all()
    require(
        len(services) == 43 and len(v.public) == 81,
        "expected all 43 services and 81 ROS API roots",
    )
    require(len(set(v.public)) == len(v.public), "duplicate ROS root")
    require(len(rows) == 142 and len(v.edges) == 165, "review changed ROS closure or CALL edges")
    require(
        set(rows)
        == set(v.public)
        | {IRQ_END}
        | {
            n
            for n in rows
            if n.endswith("_body") or n in ("release_pool", "wait_for_pool", "capacity")
        },
        "unexpected helper reached",
    )
    worst = max(rows[n]["peak"] for n in services)
    peak = max(rows[n]["peak"] for n in v.public)
    require((worst, peak) == (72, 76), "review changed ROS maximum depth")
    require(rows[ENT]["bank"] == 72 and rows[ENT]["own"] == 8, "IRQ entry frame change")
    require(rows[IRQ_END]["bank"] == 68 and rows[IRQ_END]["peak"] == 76, "IRQ exit frame change")
    require(
        {n for n in services if rows[n]["peak"] == 72} == {ROS + "tget_blk", ROS + "tget_blf"},
        "review changed deepest services",
    )
    require(
        {n for n in v.public if rows[n]["peak"] == 76} == {ROS + "ipget_blk", ROS + "ipget_blf"},
        "review changed conservative wrapper bound",
    )
    summary.update(
        api_roots=len(v.public),
        functions=len(rows),
        call_and_tail_sites=len(v.edges),
        additional_to_entry_SP_service=worst,
        additional_to_entry_SP_any_public=peak,
        separate_IRQ_stack_single_entry=rows[ENT]["bank"],
        task_stack_scratch_on_ent_int=rows[ENT]["own"],
        caller_CALL_word_excluded=4,
        whole_system_stack_bound_proven=False,
        interrupt_nesting_proven=False,
    )
    return dict(
        result="PASS",
        driver=digest(Path(__file__)),
        elf=digest(elf),
        kernel=digest(kernel),
        instructions=digest(opcodes),
        source_profile=digest(profile),
        own_stack_checker=digest(Path(audit.__file__)),
        summary=summary,
        scope=__doc__,
        qualification=(
            "Call sites are evaluated without value-range pruning. The two ipget polling "
            "wrappers pass timeout zero, so the 76-byte bound includes an unreachable "
            "wait path. The service bound does include real waits. A switch to another "
            "saved SP ends the active stack budget. IRQ bank consumption describes one "
            "frame only and must not be added as live bytes below the task SP."
        ),
        services=services,
        symbols=v.symbols,
        functions=rows,
    )


def main():
    root = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--layout", choices=["system-linked", "system-moved"], default="system-linked")
    p.add_argument("--elf", type=Path)
    p.add_argument("--kernel", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    directory = root / "build" / args.layout
    if bool(args.elf) != bool(args.kernel):
        p.error("supply both --kernel and --elf")
    result = analyze(
        args.elf or directory / "system-C.elf",
        args.kernel or directory / "kernel-system-C.bin",
        root / "profiles/system-c-recovery-9288s.json",
        directory / "native/opcode-map.json.gz",
    )
    target = args.out or directory / "ROS-stack-bounds.json"
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
