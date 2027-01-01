# SPDX-License-Identifier: Apache-2.0
"""Post-build checks for the R8 emulator images. Run after build-recovery.py."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from elftools.elf.elffile import ELFFile

FW = Path(__file__).resolve().parents[1]
BUILD = FW / "build"
RECEIPT = json.loads((FW.parent / "docs/recovery-r8.json").read_bytes())
ROM = 0x2000000
CLOCK = 0x2099080
LAYOUTS = ("system-linked", "system-moved")


def load_body(elf, size):
    # The public linker places IRAM loads in holes of a larger ROM segment.
    # Reconstruct by allocated section, including every IRAM load address.
    loads = [s for s in elf.iter_segments() if s["p_type"] == "PT_LOAD" and s["p_filesz"]]
    body = bytearray(size)
    occupied = bytearray(size)
    for sec in elf.iter_sections():
        n, vma = sec["sh_size"], sec["sh_addr"]
        if not n or not sec["sh_flags"] & 2 or sec["sh_type"] == "SHT_NOBITS":
            continue
        segments = [s for s in loads
                    if 0 <= vma - s["p_vaddr"] <= s["p_filesz"] - n
                    and sec["sh_offset"] - s["p_offset"] == vma - s["p_vaddr"]]
        if len(segments) != 1:
            raise ValueError(f"Ambiguous load address for {sec.name}")
        seg = segments[0]
        off = seg["p_paddr"] + vma - seg["p_vaddr"] - ROM
        if off < 0 or off + n > size or any(occupied[off:off + n]):
            raise ValueError(f"Invalid or overlapping load for {sec.name}")
        body[off:off + n] = sec.data()
        occupied[off:off + n] = b"\x01" * n
    return body


class PublicR8(unittest.TestCase):
    def test_fixed_input(self):
        lock = json.loads((FW.parent / "dependencies.lock.json").read_bytes())
        self.assertEqual(RECEIPT["source_sha256"], lock["original_kernel"]["sha256"])
        self.assertEqual(set(RECEIPT["layouts"]), set(LAYOUTS))

    @unittest.skipUnless((BUILD / "guest-reduced").is_dir(), "run build-recovery.py first")
    def test_images(self):
        for name in LAYOUTS:
            slot = RECEIPT["layouts"][name]
            ref = BUILD / name
            reduced = BUILD / "guest-reduced" / name
            pairs = [(ref / "kernel-system-C.bin", ref / "system-C.elf", "reference_sha256"),
                     (reduced / "guest-only.knl", reduced / "new.elf", "reduced_sha256")]
            for image, linked, field in pairs:
                with self.subTest(layout=name, image=image.name), linked.open("rb") as stream:
                    elf = ELFFile(stream)
                    raw = image.read_bytes()
                    self.assertEqual(len(raw), slot["bytes"])
                    self.assertEqual(sha256(raw).hexdigest(), slot[field])
                    section = elf.get_section_by_name(".old_map_color")
                    self.assertIsNotNone(section)
                    self.assertEqual(section["sh_addr"], CLOCK)
                    self.assertEqual(section["sh_size"], 128)
                    self.assertEqual(section["sh_flags"] & 7, 2)  # allocated, read-only, no execute
                    self.assertEqual(sha256(section.data()).hexdigest(), RECEIPT["clock_data_sha256"])
                    body = raw[64:]
                    self.assertEqual(section.data(), body[CLOCK - ROM:CLOCK - ROM + 128])
                    if load_body(elf, len(body)) != body:
                        self.fail(f"ELF sections do not reproduce {image.name}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
