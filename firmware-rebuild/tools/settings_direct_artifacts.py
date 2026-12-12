"""Compact deterministic evidence names; case ordinal maps to progress.json."""
from pathlib import Path
import gzip
def write_comparison(out,ordinal,payload):
    if not isinstance(ordinal,int)or not 1<=ordinal<=9999:raise ValueError('comparison ordinal outside four-digit evidence range')
    folder=Path(out)/'comparison-values';folder.mkdir(parents=True,exist_ok=True)
    path=folder/(f'{ordinal:04d}.json.gz')
    with path.open('wb')as raw:
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0)as stream:stream.write(payload)
    return path
