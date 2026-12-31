# SPDX-License-Identifier: Apache-2.0
"""Private input view for old factory comparison tools.

Some legacy checks require a single parent for all headers and translation
units. Give them a process-local snapshot without relaxing their ABI checks
or putting copies in src. The normal developer build never calls this code.
"""
import atexit
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock

from source_tree import SRC, SourceTree

_lock = RLock()
_snapshots = {}


@atexit.register
def clear_snapshots():
    with _lock:
        while _snapshots:
            _, owner = _snapshots.popitem()
            if owner is not None:
                owner.cleanup()


def flat_sources(root=SRC):
    """Materialize once per root and process, including parallel probes."""
    root = Path(root).resolve(strict=True)
    with _lock:
        if root not in _snapshots:
            tree = SourceTree(root)
            owner = None
            if any(p.parent != root for p in tree.files.values()):
                owner = TemporaryDirectory(prefix='bbk9288s-legacy-')
                try:
                    for name, path in tree.files.items():
                        (Path(owner.name) / name).write_bytes(path.read_bytes())
                except BaseException:
                    owner.cleanup()
                    raise
            _snapshots[root] = owner
        owner = _snapshots[root]
        return root if owner is None else Path(owner.name)
