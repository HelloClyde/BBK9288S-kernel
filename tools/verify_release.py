"""Verify release or downloaded artifact file hashes."""
import argparse,hashlib,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('directory',type=Path,nargs='?',default=Path('dist'));a=p.parse_args()
lines=(a.directory/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
assert lines,'empty checksum list'
for line in lines:
    digest,name=line.split('  ',1)
    assert re.fullmatch('[0-9a-f]{64}',digest)
    path=(a.directory/name).resolve()
    assert path.is_relative_to(a.directory.resolve())
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,name
    print('VERIFIED',name,digest)
