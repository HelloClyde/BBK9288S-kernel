import hashlib
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import patch_firmware as fw
import config


class PatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = (config.SOURCE).read_bytes()
        cls.patched, cls.manifest = fw.patch(cls.original)

    def test_both_stock_checksums(self):
        fw.validate_knl(self.original)
        donor = config.DONOR
        if not donor.is_file():
            self.skipTest('local reference 600 kernel unavailable')
        fw.validate_knl(donor.read_bytes())

    def test_native_image_size_and_unrelated_bytes_unchanged(self):
        allowed = set(range(24, 32))
        for change in self.manifest['changes']:
            off = change['file_offset']
            allowed.update(range(off, off + len(bytes.fromhex(change['after']))))
        self.assertEqual(len(self.original), len(self.patched))
        differences = {i for i, (a, b) in enumerate(zip(self.original, self.patched)) if a != b}
        self.assertTrue(differences)
        self.assertTrue(differences <= allowed)
        fw.validate_knl(self.patched)

    def test_all_three_callers_and_exported_api(self):
        for va in fw.CALLS:
            off = va - fw.BASE + fw.HEADER
            w0, w1, w2 = struct.unpack_from('<3H', self.patched, off)
            disp = (((w0 & 0x1FFF) >> 3) << 22) | ((w1 & 0x1FFF) << 9) | ((w2 & 255) << 1)
            if disp & 0x80000000:
                disp -= 1 << 32
            self.assertEqual(va + 4 + disp, fw.SET)
        self.assertEqual(struct.unpack_from('<I', self.patched, fw.TABLE_SLOT-fw.BASE+64)[0], fw.SET)

    def test_corrupt_or_other_firmware_rejected(self):
        corrupt = bytearray(self.original)
        corrupt[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'checksum'):
            fw.patch(corrupt)
        struct.pack_into('<Q', corrupt, 24, fw.checksum(corrupt[64:]))
        with self.assertRaisesRegex(ValueError, 'unsupported source'):
            fw.patch(corrupt)
        with self.assertRaisesRegex(ValueError, 'unsupported source'):
            fw.patch(self.patched)

    def test_reproducible(self):
        again, manifest = fw.patch(self.original)
        self.assertEqual(again, self.patched)
        self.assertEqual(manifest, self.manifest)
        self.assertEqual(hashlib.sha256(again).hexdigest(), manifest['output_sha256'])


if __name__ == '__main__':
    unittest.main()
