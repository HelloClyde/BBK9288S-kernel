# SPDX-License-Identifier: Apache-2.0
"""Check the C33 compare-flag regression in the two reduced R8 images."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import unittest

from elftools.elf.elffile import ELFFile

FW = Path(__file__).resolve().parents[1]
BUILD = FW / "build"
MAP_SHA = "3913787a7a535d07c2d37cc6aa5b5ee553c695f4d5fd6871240e943d9592b7f1"
ELIGIBLE = re.compile(
    r"^native_(gui|dictionary|audio|launcher|resource|fs|time|mp3|settings|usb|input|ime|pen|heap|ros|lcd|"
    r"power|soft|runtime|rtc|filedlg|codec|diagnostic|timer|format|system|uart|download|alarm|fault|status|"
    r"longman|options|start|backlight|console|new|modern|idiom|phrase|classical|search|boot|home)(_|$)")
SKIP = re.compile("password|login|auth|recover|blm|container|cipher|crypto|encrypt|decrypt", re.I)
PRESERVE = {"ext", "ld.b", "ld.h", "ld.w", "ld.ub", "ld.uh", "push", "pop", "pushn", "popn", "nop"}


def eligible(name):
    return ELIGIBLE.match(name) and not SKIP.search(name)


def selected(elf, files):
    owner = ""
    for sym in elf.get_section_by_name(".symtab").iter_symbols():
        kind = sym["st_info"]["type"]
        if kind == "STT_FILE":
            owner = sym.name
        if kind != "STT_FUNC" or not isinstance(sym["st_shndx"], int):
            continue
        addr, n = sym["st_value"], sym["st_size"]
        if addr < 0x2000000 or not n or n % 2:
            continue
        if sym["st_info"]["bind"] == "STB_LOCAL" and owner in files:
            name = owner + "::" + sym.name
            if not SKIP.search(name):
                yield "local", name, addr, n
        elif (sym["st_info"]["bind"] == "STB_GLOBAL"
              and sym["st_other"]["visibility"] == "STV_DEFAULT" and eligible(sym.name)):
            yield "global", sym.name, addr, n


def review(ops):
    # Straight-line guard for the pinned backend. A frame ADD between CMP and
    # JR changes the condition flags. This does not analyze all control flow.
    last, total, bad = None, 0, []
    for i, op in enumerate(ops):
        if op.startswith("jr"):
            total += 1
            if last != "cmp":
                bad.append(i * 2)
        if op not in PRESERVE:
            last = op
    return total, bad


class R8Branches(unittest.TestCase):
    def test_compare_survives_loads(self):
        self.assertEqual(review(["cmp", "ext", "ld.w", "jrne"]), (1, []))

    def test_intervening_stack_add_is_detected(self):
        self.assertEqual(review(["cmp", "add", "ld.w", "jrne"]), (1, [6]))

    @unittest.skipUnless((BUILD / "guest-reduced").is_dir(), "run build-recovery.py first")
    def test_layouts(self):
        raw = gzip.decompress((BUILD / "baseline/opcode-map.json.gz").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(), MAP_SHA)
        doc = json.loads(raw)
        self.assertTrue(doc["summary"]["all_65536_encodings_byte_exact"])
        self.assertEqual(len(doc["entries"]), 65536)
        self.assertTrue(all(row["word"] == i for i, row in enumerate(doc["entries"])))
        op = [row["disassembly"].split()[0] for row in doc["entries"]]
        spec = json.loads((FW / "profiles/system-c-recovery-9288s.json").read_bytes())
        files = {row["source"] for row in spec["functions"] if eligible(row["name"])}
        for layout in ("system-linked", "system-moved"):
            folder = BUILD / "guest-reduced" / layout
            body = (folder / "guest-only.knl").read_bytes()[64:]
            counts = Counter()
            with self.subTest(layout=layout), (folder / "new.elf").open("rb") as stream:
                for kind, name, addr, n in selected(ELFFile(stream), files):
                    start = addr - 0x2000000
                    segment = body[start:start + n]
                    self.assertEqual(len(segment), n, name)
                    total, bad = review(op[word] for word, in struct.iter_unpack("<H", segment))
                    self.assertFalse(bad, f"{name} branch offsets {bad}")
                    counts[kind] += 1
                    counts["branches"] += total
                self.assertEqual(dict(counts), {"global": 2615, "local": 475, "branches": 15906})


if __name__ == "__main__":
    unittest.main(verbosity=2)
