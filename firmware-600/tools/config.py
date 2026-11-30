"""Portable private build inputs. CLI arguments override these defaults."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path(os.environ.get('BBK9288S_SOURCE',ROOT/'.deps/inputs/9288s-kernel.bin'))
DONOR=Path(os.environ.get('BBK600_SOURCE',ROOT/'.deps/inputs/600-kernel.bin'))
TOOLCHAIN=Path(os.environ.get('BBK9288S_TOOLCHAIN',ROOT/'.deps/toolchain'))/'bin'
QEMU=Path(os.environ.get('BBK9288S_QEMU',ROOT/'.deps/qemu/qemu-system-s1c33.exe'))
NAND=Path(os.environ.get('BBK9288S_NAND',ROOT/'inputs/nand-user.raw'))
