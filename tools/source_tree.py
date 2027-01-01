# SPDX-License-Identifier: Apache-2.0
"""Resolve the firmware's stable unit names to their actual module paths.

Profiles, linker scripts and ABI checks use basenames, independent of source
layout. Files in src are the authoritative inputs. Never pick the first of
two files with the same name, even if the host filesystem is case sensitive.
"""
from contextlib import contextmanager
from functools import lru_cache
import json
from pathlib import Path
import os
import stat
from tempfile import TemporaryDirectory

FW = Path(__file__).resolve().parents[1]
SRC = FW / 'src'


class SourceTree:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise NotADirectoryError(self.root)
        self.files = {}
        seen = {}
        header_dirs = set()

        def on_error(error):
            raise error

        for folder, dirs, files in os.walk(self.root, onerror=on_error):
            folder = Path(folder)
            for name in sorted(dirs + files):
                path = folder / name
                if path.is_symlink() or getattr(path.lstat(), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                    raise ValueError(f'Unexpected link in source tree: {path}')
            for name in sorted(files):
                path = folder / name
                if path.suffix.lower() not in ('.c', '.h', '.inc'):
                    continue
                if path.suffix != path.suffix.lower() or not path.is_file():
                    raise ValueError(f'Expected a regular .c, .h or .inc file: {path}')
                key = name.casefold()
                if key in seen:
                    raise ValueError(f'Duplicate source name: {seen[key]} and {path}')
                seen[key] = path
                self.files[name] = path
                if path.suffix != '.c':
                    header_dirs.add(folder)

        self.units = {n for n in self.files if n.endswith('.c')}
        # Keep the root available for qualified #includes. Existing unqualified
        # includes are unambiguous, including on Windows, by construction.
        self.include_dirs = (self.root, *sorted(header_dirs - {self.root}))
        self.includes = tuple(item for d in self.include_dirs for item in ('-I', str(d)))

    @contextmanager
    def header_search(self):
        """Let Clang resolve existing #includes without probing every module.

        The overlay stores paths only. Diagnostics and dependencies still
        refer to the physical headers, and no generated file enters src.
        """
        headers = [
            {'type': 'file', 'name': name, 'external-contents': path.as_posix()}
            for name, path in sorted(self.files.items()) if path.suffix != '.c'
        ]
        overlay = {'version': 0, 'roots': [
            {'type': 'directory', 'name': self.root.as_posix(), 'contents': headers}
        ]}
        with TemporaryDirectory(prefix='bbk9288s-headers-') as folder:
            config = Path(folder) / 'includes.json'
            config.write_text(json.dumps(overlay, ensure_ascii=False), encoding='utf8')
            yield ('-ivfsoverlay', str(config), '-I', str(self.root))

    def file(self, name):
        """Only accept the bare identifier stored in the original C profile."""
        if name not in self.files:
            raise ValueError(f'Unknown source name in {self.root}: {name}')
        path = self.files[name]
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f'Unexpected source path: {path}')
        return path

    def origin(self, name):
        return 'src/' + self.file(name).relative_to(self.root).as_posix()

    def check_units(self, expected):
        expected = set(expected)
        if self.units != expected:
            raise ValueError('Development sources differ, unlinked: ' +
                             ', '.join(sorted(self.units - expected)) + ', missing: ' +
                             ', '.join(sorted(expected - self.units)))


@lru_cache(maxsize=4)
def sources(root=SRC):
    """One immutable directory inventory per command. Contents are never cached."""
    return SourceTree(root)
