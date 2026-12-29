"""Validate the clock's non-callable continuation before combining the two extents."""
import hashlib
from pathlib import Path
import struct
import subprocess

ENTRY = "native_ros_sys_clk"
PART = "ros_clock_masked"
BODY = ENTRY + "_body"
TIMER = "native_timer_ClockIRQ_body"


def need(value, message):
    if not value:
        raise ValueError("clock entry: " + message)


def layout(blob):
    need(blob[:6] == b"\x7fELF\x01\x01", "expected ELF32 LE")
    table = struct.unpack_from("<I", blob, 32)[0]
    stride, count, names = struct.unpack_from("<HHH", blob, 46)
    need(stride == 40 and names < count, "section header extent")
    rows = [struct.unpack_from("<10I", blob, table + i * 40) for i in range(count)]

    def string(section, offset):
        p = rows[section][4] + offset
        return blob[p:blob.index(b"\0", p)].decode()

    sections = {}
    for i, row in enumerate(rows):
        key = string(names, row[0])
        if key in (".symtab", ".c_" + ENTRY, ".c_body_" + ENTRY,
                   ".c_body_native_timer_ClockIRQ", ".native_api_ros"):
            need(key not in sections, "duplicate section")
            sections[key] = i
    need({".symtab", ".c_" + ENTRY, ".c_body_" + ENTRY,
          ".c_body_native_timer_ClockIRQ"} <= sections.keys(), "missing section")
    idx = sections[".c_" + ENTRY]
    body = sections[".c_body_" + ENTRY]
    timer = sections[".c_body_native_timer_ClockIRQ"]
    _, typ, flags, start, offset, size, *_ = rows[idx]
    need((typ, flags & 7, size, start % 2) == (1, 6, 30, 0), "bridge extent")
    need(rows[body][3] == start + size and rows[body][5] > 2, "C body placement")
    need(rows[timer][5] == 28, "clock IRQ extent")
    symtab = sections[".symtab"]
    sym = rows[symtab]
    need(sym[1] == 2 and sym[9] == 16, "ELF symbol table")
    view = memoryview(blob)
    symbols = {}
    aliases = set()
    for j, fields in enumerate(struct.iter_unpack("<IIIBBH", view[sym[4]:sym[4]+sym[5]])):
        name, pc, extent, kind, visibility, owner = fields
        if owner == idx and kind & 15 != 3:
            need(kind in (2, 18), "another symbol in the register bridge")
        if kind & 15 != 2:
            continue
        public = string(sym[6], name)
        if owner == idx and public == "REF_" + ENTRY:
            need(not aliases and (pc, extent, kind, visibility) == (start, 0, 18, 0), "non-entry alias")
            aliases.add(j)
            continue
        if public in (ENTRY, PART, BODY, TIMER) or owner == idx:
            need(public not in symbols, "duplicate clock symbol")
            symbols[public] = (j, pc, extent, kind, visibility, owner)
    need(set(symbols) == {ENTRY, PART, BODY, TIMER}, "expected exactly two bridge symbols")
    need(symbols[ENTRY][1:] == (start, 4, 18, 0, idx), "public clock prefix")
    need(symbols[PART][1:] == (start+4, 26, 2, 0, idx), "first PSR push must follow the read")
    need(symbols[BODY][1:] == (start+30, rows[body][5], 18, 0, body), "C clock body")
    need(symbols[TIMER][1:] == (rows[timer][3], 28, 18, 0, timer), "clock IRQ identity")
    calls, incoming = [], []
    for row in rows:
        if row[1] != 4:
            continue
        need(row[6] == symtab and row[9] == 12, "relocation header")
        for at, info, addend in struct.iter_unpack("<IIi", view[row[4]:row[4]+row[5]]):
            ref, kind = info >> 8, info & 255
            need(ref not in aliases and ref != symbols[PART][0], "direct reference to private continuation")
            if row[7] == idx:
                calls.append((at, ref, kind, addend))
            elif ref == symbols[BODY][0]:
                raise ValueError("clock body bypass")
            if ref == symbols[ENTRY][0]:
                incoming.append((row[7], at, kind, addend))
    need(calls == [(start+16+2*i, symbols[BODY][0], 7+i, 0) for i in range(3)], "body CALL")
    expected = [(timer, rows[timer][3]+20+2*i, 7+i, 0) for i in range(3)]
    if ".native_api_ros" in sections:
        expected.append((sections[".native_api_ros"], 0x2000b54, 2, 0))
    need(sorted(incoming) == sorted(expected), "timer and ROS API must use the public prefix")
    return dict(public_entry=hex(start), public_bytes=4, local_continuation=PART,
                local_address=hex(start+4), local_bytes=26, body=BODY, body_address=hex(start+30),
                section_bytes=30, call_address=hex(start+16), code=hashlib.sha256(blob[offset:offset+30]).hexdigest())


def emitted(text):
    groups = {ENTRY: [], PART: []}
    owner = None
    inline = False
    for line in text.splitlines():
        if line.startswith(ENTRY + ":"):
            owner = groups[ENTRY]
        elif line.startswith(PART + ":"):
            owner = groups[PART]
        elif owner is not None:
            if line.strip() == ";APP":
                inline = True
            elif line.strip() == ";NO_APP":
                inline = False
            elif line.lstrip().startswith(".size"):
                need(not inline, "unterminated CPU block")
                owner = None
            else:
                op = " ".join(line.partition(";")[0].split())
                if op and not op.endswith(":"):
                    owner.append((inline, op))
    need(groups[ENTRY] == [(True, "pushn %r5"), (True, "ld.w %r0, %psr")], "clock prefix producer")
    need(groups[PART] == [(False, "pushn %r0"), (False, "ext 255"), (False, "and %r0, %r0"),
                          (False, "ext 1808"), (False, "or %r0, %r0"), (True, "ld.w %psr, %r0"),
                          (False, "call "+BODY), (True, "popn %r0"), (True, "ld.w %psr, %r0"),
                          (True, "popn %r5"), (True, "ret")], "compiler and hardware operations")
    return groups


def producer(source, out, tools):
    dest = Path(out)/"clock-entry.s"
    subprocess.run([tools/"clang.exe", "--target=s1c33-none-elf", "-Oz", "-ffreestanding",
                    "-fno-builtin", "-fno-stack-protector", "-Werror", "-Wno-invalid-source-encoding",
                    "-I", source.parent, "-S", source, "-o", dest], check=True)
    return emitted(dest.read_text())
