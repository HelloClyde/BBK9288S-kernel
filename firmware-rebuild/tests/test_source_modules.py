# SPDX-License-Identifier: Apache-2.0
"""Directory and ABI-name contracts. Uses only synthetic source files."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import legacy_sources
import modules
from source_tree import SourceTree


class SourceModules(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='module layout ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.put('drivers/display/lcd.c', '#include "screen.h"\n')
        self.put('gui/screen.h', '#define WIDTH 160\n')
        self.manifest = {'objects': {
            'lcd': {'kind': 'project_c'},
            'native_api_tables': {'kind': 'generated_c'},
            'other_data': {'kind': 'generated_data'},
        }}
        self.function = dict(name='lcd_open', source='lcd.c', start='0x100', end='0x110')

    def put(self, name, content=''):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(content, encoding='utf8')
        return path

    def test_ownership_and_cross_module_headers(self):
        tree = SourceTree(self.root)
        self.assertEqual(tree.origin('lcd.c'), 'src/drivers/display/lcd.c')
        self.assertIn(str(self.root / 'gui'), tree.includes)
        modules.validate(tree, [(self.function, tree.origin('lcd.c'))], self.manifest)

    def test_move_keeps_identity_but_updates_origin(self):
        old = self.root / 'drivers/display/lcd.c'
        old.rename(self.root / 'gui/lcd.c')
        tree = SourceTree(self.root)
        tree.check_units({'lcd.c'})
        self.assertEqual(tree.origin('lcd.c'), 'src/gui/lcd.c')

    def test_case_collisions_rejected_on_any_host(self):
        for name in ('lcd.c', 'LCD.c', 'SCREEN.h'):
            with self.subTest(name=name):
                extra = self.put('another/' + name)
                with self.assertRaisesRegex(ValueError, 'Duplicate source name'):
                    SourceTree(self.root)
                extra.unlink()

    def test_only_bare_names_may_resolve(self):
        tree = SourceTree(self.root)
        for key in ('other.c', '../lcd.c', 'gui/screen.h', str(self.root / 'gui/screen.h')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                tree.file(key)

    def test_unknown_and_missing_units_reported_together(self):
        with self.assertRaisesRegex(ValueError, 'unlinked: lcd.c, missing: absent.c'):
            SourceTree(self.root).check_units({'absent.c'})

    def test_flat_file_rejected_by_module_check(self):
        self.put('stray.h')
        with self.assertRaisesRegex(ValueError, 'Move the file'):
            modules.validate(SourceTree(self.root), [], self.manifest)

    def test_missing_header_rejected(self):
        self.put('drivers/display/lcd.c', '#include "lost.h"\n')
        with self.assertRaisesRegex(ValueError, 'lost.h'):
            modules.validate(SourceTree(self.root), [], self.manifest)

    def test_overlay_uses_real_files_and_cleans_up(self):
        tree = SourceTree(self.root)
        with tree.header_search() as args:
            file = Path(args[1])
            data = json.loads(file.read_bytes())
            header, = data['roots'][0]['contents']
            self.assertEqual(header['name'], 'screen.h')
            self.assertEqual(Path(header['external-contents']), tree.file('screen.h'))
        self.assertFalse(file.exists())

    def test_legacy_view_is_isolated(self):
        view = legacy_sources.flat_sources(self.root)
        self.addCleanup(legacy_sources.clear_snapshots)
        self.assertEqual(view, legacy_sources.flat_sources(self.root))
        self.assertEqual({p.name for p in view.iterdir()}, {'lcd.c', 'screen.h'})
        (view/'screen.h').write_bytes(b'changed')
        self.assertIn(b'WIDTH', (self.root/'gui/screen.h').read_bytes())

    def test_address_is_half_open_and_symbols_are_searchable(self):
        tree = SourceTree(self.root)
        rows = list(modules.entries(tree, {'functions': [self.function]}))
        for term in ('LCD_OPEN', '0x100', '0x10f'):
            result, = modules.lookup(tree, rows, term)
            self.assertIn('src/drivers/display/lcd.c', result)
        self.assertFalse(list(modules.lookup(tree, rows, '0x110')))
        self.assertEqual(list(modules.lookup(tree, rows, 'SCREEN.H')), ['src/gui/screen.h'])

    def test_missing_profile_unit(self):
        tree = SourceTree(self.root)
        with self.assertRaisesRegex(ValueError, 'missing C unit'):
            list(modules.entries(tree, {'functions': [dict(self.function, source='gone.c')]}))


if __name__ == '__main__':
    unittest.main()
