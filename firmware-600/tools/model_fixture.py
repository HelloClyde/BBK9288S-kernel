"""Load captured loader bytes into an isolated QEMU test; not a board emulator."""
import json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def signature():return json.loads((ROOT/'research/TSW600_LOADER_SIGNATURE.json').read_text())
def inject_loader(remote):
    spec=signature()
    remote.write(0x2600000,struct.pack('<64I',*(int(v,16)for v in spec['vector_words'])))
    for window in spec['code_windows']:
        remote.write(int(window['address'],16),bytes.fromhex(window['bytes']))
