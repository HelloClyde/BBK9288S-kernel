"""Download and SHA-256 verify the same repository's private build dependencies."""
import argparse, hashlib, json, subprocess, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--from-dir',type=Path);a=p.parse_args()
    lock=json.loads((ROOT/'dependencies.lock.json').read_text())
    with tempfile.TemporaryDirectory(prefix='bbk9288s-deps-') as temp:
        for folder,info in lock['assets'].items():
            dest=ROOT/'.deps'/folder; marker=dest/'.archive-sha256'
            if marker.is_file() and marker.read_text()==info['sha256']:continue
            src=(a.from_dir or Path(temp))/info['asset']
            if not a.from_dir:
                subprocess.run(['gh','release','download',lock['release'],'--repo',lock['repository'],'--pattern',info['asset'],'--dir',temp],check=True)
            assert hashlib.sha256(src.read_bytes()).hexdigest()==info['sha256'],src
            dest.mkdir(parents=True,exist_ok=True)
            with zipfile.ZipFile(src) as z:
                for member in z.infolist():
                    resolved=(dest/member.filename).resolve()
                    if not resolved.is_relative_to(dest.resolve()):raise ValueError('unsafe archive path')
                z.extractall(dest)
            marker.write_text(info['sha256'])
            print('VERIFIED',folder,info['sha256'])
if __name__=='__main__':main()
