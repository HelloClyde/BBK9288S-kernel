"""Download and verify the pinned Windows toolchain and private resource pack.

The archives are attached to the build-dependencies release referenced by
dependencies.lock.json. Pass --from-dir to use already downloaded archives.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_asset(path, info):
    expected_bytes = info.get('bytes')
    if expected_bytes is not None and path.stat().st_size != expected_bytes:
        raise ValueError(f'wrong size for {path.name}: {path.stat().st_size} != {expected_bytes}')
    actual = digest(path)
    if actual != info['sha256']:
        raise ValueError(f'wrong SHA-256 for {path.name}: {actual}')


def extract_zip(archive, destination):
    destination = destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            target = (destination / member.filename).resolve()
            if not target.is_relative_to(destination):
                raise ValueError(f'unsafe archive path: {member.filename}')
        bundle.extractall(destination)


def fetch(asset_name, info, release, repository, directory, from_dir):
    if from_dir is not None:
        source = (from_dir / asset_name).resolve()
        if not source.is_file():
            raise FileNotFoundError(source)
    else:
        subprocess.run(
            ['gh', 'release', 'download', release, '--repo', repository,
             '--pattern', asset_name, '--dir', str(directory)],
            check=True,
        )
        source = directory / asset_name
    if not source.is_file():
        raise FileNotFoundError(source)
    verify_asset(source, info)
    return source


def verify_resources(manifest_path, expected_manifest):
    if digest(manifest_path) != expected_manifest:
        raise ValueError('private resource manifest does not match dependencies.lock.json')
    document = json.loads(manifest_path.read_bytes())
    folder = manifest_path.parent
    for name, expected in document['files'].items():
        path = (folder / name).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise ValueError(f'missing or unsafe resource: {name}')
        if digest(path) != expected:
            raise ValueError(f'changed resource: {name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-dir', type=Path, help='directory containing the pinned archives')
    args = parser.parse_args()

    lock = json.loads((ROOT / 'dependencies.lock.json').read_bytes())
    assets = lock['build_assets']
    release = assets['release']
    repository = urlparse(lock['repository']).path.strip('/')

    toolchain = ROOT / 'vendor' / 'toolchain'
    marker = toolchain / '.archive-sha256'
    toolchain_ok = marker.is_file() and marker.read_text(encoding='ascii').strip() == assets['toolchain']['sha256']

    resources = ROOT / 'resources'
    manifest = resources / 'portable.json'
    resources_ok = manifest.is_file() and digest(manifest) == lock['resources']
    if resources_ok:
        verify_resources(manifest, lock['resources'])

    if toolchain_ok:
        print('Toolchain already present:', assets['toolchain']['sha256'], flush=True)
    if resources_ok:
        print('Resources already present:', lock['resources'], flush=True)
    if toolchain_ok and resources_ok:
        return

    with tempfile.TemporaryDirectory(prefix='bbk9288s-build-assets-') as temp:
        temp = Path(temp)
        if not toolchain_ok:
            archive = fetch(assets['toolchain']['asset'], assets['toolchain'], release,
                            repository, temp, args.from_dir)
            if toolchain.exists():
                shutil.rmtree(toolchain)
            toolchain.mkdir(parents=True)
            extract_zip(archive, toolchain)
            marker.write_text(assets['toolchain']['sha256'], encoding='ascii', newline='')
            print('Toolchain verified:', assets['toolchain']['sha256'], flush=True)
        if not resources_ok:
            archive = fetch(assets['resources']['asset'], assets['resources'], release,
                            repository, temp, args.from_dir)
            if resources.exists():
                shutil.rmtree(resources)
            resources.mkdir()
            extract_zip(archive, resources)
            verify_resources(manifest, lock['resources'])
            print('Resources verified:', lock['resources'], flush=True)


if __name__ == '__main__':
    main()
