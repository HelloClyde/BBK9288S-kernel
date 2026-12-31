# SPDX-License-Identifier: Apache-2.0
"""Browse source modules and find a file by unit, original symbol or ROM address."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from source_tree import FW, SourceTree


def entries(tree, profile):
    origins = {n: tree.origin(n) for n in tree.units}
    for item in profile['functions']:
        name = item['source']
        if name not in tree.units:
            raise ValueError(f"{item['name']}: missing C unit {name}")
        yield item, origins[name]


def lookup(tree, rows, query):
    term = query.strip().casefold().replace('\\', '/')
    if not term:
        raise ValueError('Supply a module, filename, original function or 0x address')
    by_address = term.startswith('0x')
    address = int(term, 16) if by_address else None
    if not by_address:
        for name in sorted(tree.files):
            origin = tree.origin(name)
            if term in origin.casefold():
                yield origin
    for entry, path in rows:
        if by_address:
            match = int(entry['start'], 0) <= address < int(entry['end'], 0)
        else:
            match = term in entry['name'].casefold()
        if match:
            yield f"{path}   {entry['name']}   {entry['start']}..{entry['end']}"


# Tables and startup data do not have ordinary function entries.
# Their basenames come from the validated public build, independent of a
# developer's private resource directory.
TABLE_UNITS = frozenset("""
    abi_checks.c boot_callback_tables.c boot_initial_records.c
    dictionary_classifier_table.c dictionary_configure_table.c
    dictionary_count_table.c dictionary_method_table.c
    fs_physical_geometry.c fs_physical_operations.c iram_initial.c
    native_callbacks.c native_course_registry.c native_registry.c
    native_runtime_table.c prefix_storage.c ros_roots.c
""".split())


def validate(tree, rows, manifest=None):
    for path in tree.files.values():
        if path.parent == tree.root:
            raise ValueError(f'Move the file into a module: {path.name}')
    if manifest is None:
        tree.check_units({row['source'] for row, _ in rows} | TABLE_UNITS)
    else:
        tree.check_units({n+'.c' for n, obj in manifest['objects'].items()
                          if obj['kind'] != 'generated_data' and n != 'native_api_tables'})
    if len({row['name'] for row, _ in rows}) != len(rows):
        raise ValueError('Repeated function name in the source profile')
    # Check quoted, literal local headers, including inactive branches.
    # Audio.h is supplied by the optional SDK in audio contract probes.
    for path in tree.files.values():
        for raw in re.findall(rb'(?m)^\s*#\s*include\s*"([^"]+)"', path.read_bytes()):
            name = raw.decode('utf8')
            if name == 'Audio.h' or name in tree.files:
                continue
            if not any(p in tree.files.values() for p in (path.parent/name, tree.root/name)):
                raise ValueError(f'{path.name}: missing local include {name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--find', metavar='TEXT', help='path fragment, function name or original ROM address')
    mode.add_argument('--check', action='store_true', help='check the public profile and local includes')
    parser.add_argument('--manifest', type=Path, help='also check a private portable.json with --check')
    args = parser.parse_args()
    if args.manifest and not args.check:
        parser.error('--manifest requires --check')
    tree = SourceTree(FW / 'src')
    profile = json.loads((FW / 'profiles/system-c-recovery-9288s.json').read_bytes())
    rows = list(entries(tree, profile))
    if args.find is not None:
        found = list(lookup(tree, rows, args.find))
        for line in found:
            print(line)
        return 0 if found else 1
    if args.check:
        validate(tree, rows)
        if args.manifest:
            manifest = json.loads(args.manifest.read_bytes())
            if 'layout_format' in manifest:
                import layout_source
                layout_source.restore(manifest, profile)
            validate(tree, rows, manifest)
    files = Counter((p.parent.relative_to(tree.root).as_posix(), p.suffix) for p in tree.files.values())
    groups = sorted({m for m, _ in files})
    functions = Counter(Path(p).parent.relative_to('src').as_posix() for _, p in rows)
    if not args.check:
        print(f"{'Module':32}   C    H  Entries")
        for group in groups:
            print(f"{group:32} {files[group, '.c']:3d} {files[group, '.h']:4d} {functions[group]:8d}")
    headers = sum(n for (_, suffix), n in files.items() if suffix == '.h')
    print(f'{len(groups)} directories, {len(tree.units)} C files, {headers} headers, {len(rows)} profile entries')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f'Source index: {error}')
