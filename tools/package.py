"""Package the verified kernel images and build record for a GitHub release."""
import argparse
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', type=Path, default=Path('build'))
    parser.add_argument('--out', type=Path, default=Path('dist'))
    parser.add_argument('--tag', required=True, help='release tag used in the archive name')
    args = parser.parse_args()

    build = args.build_dir if args.build_dir.is_absolute() else ROOT / args.build_dir
    out = args.out if args.out.is_absolute() else ROOT / args.out
    if out.exists():
        parser.error(f'Choose a fresh output directory: {out}')

    proof = json.loads((build / 'BUILD-RESULT.json').read_bytes())
    if proof.get('result') != 'PASS' or proof.get('compiled_C') != 608 or proof.get('external_bytes') != 0:
        raise ValueError('Build result is not the verified standalone kernel build')

    images = proof['images']
    if set(images) != {'system-linked', 'system-moved'}:
        raise ValueError('Unexpected firmware layout inventory')
    for layout, row in images.items():
        image = build / row['file']
        if not image.is_file() or image.stat().st_size != row['bytes'] or digest(image) != row['sha256']:
            raise ValueError(f'Built image does not match BUILD-RESULT.json: {layout}')

    out.mkdir(parents=True)
    primary = out / 'kernel.bin'
    shutil.copyfile(build / images['system-linked']['file'], primary)
    shutil.copyfile(build / images['system-moved']['file'], out / 'kernel-system-moved.bin')
    shutil.copyfile(build / 'BUILD-RESULT.json', out / 'BUILD-RESULT.json')

    checksummed = ('kernel.bin', 'kernel-system-moved.bin', 'BUILD-RESULT.json')
    sums = ''.join(f'{digest(out / name)}  {name}\n' for name in checksummed)
    (out / 'SHA256SUMS.txt').write_text(sums, encoding='ascii', newline='\n')

    safe_tag = re.sub(r'[^A-Za-z0-9._-]+', '-', args.tag).strip('-') or 'build'
    archive = out / f'BBK9288S-kernel-{safe_tag}.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name in (*checksummed, 'SHA256SUMS.txt'):
            bundle.write(out / name, arcname=name)
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() is not None:
            raise ValueError('Release archive failed its integrity check')

    print('Primary kernel:', digest(primary), primary.stat().st_size, 'bytes')
    print('Relocated kernel:', digest(out / 'kernel-system-moved.bin'),
          (out / 'kernel-system-moved.bin').stat().st_size, 'bytes')
    for path in sorted(out.iterdir()):
        print(path.name, digest(path))


if __name__ == '__main__':
    main()
