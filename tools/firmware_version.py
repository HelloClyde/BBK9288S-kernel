"""One version source for the firmware, release folder and GitHub assets."""
import argparse
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SEMVER = re.compile(
    r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
    r'(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?'
    r'(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?')


def resolve_version(root=ROOT, environ=None):
    env = os.environ if environ is None else environ
    ref = env.get('GITHUB_REF', '')
    if ref.startswith('refs/tags/'):
        tag, source = ref[len('refs/tags/'):], 'github-tag'
    elif env.get('GITHUB_REF_TYPE') == 'tag':
        tag, source = env.get('GITHUB_REF_NAME', ''), 'github-tag'
    else:
        tag, source = 'v' + (Path(root) / 'VERSION').read_text(encoding='utf-8').strip(), 'VERSION'
    match = SEMVER.fullmatch(tag[1:]) if tag.startswith('v') else None
    if not match or len(tag) > 63:
        raise ValueError('Firmware tag must be v<SemVer>, at most 63 ASCII characters')
    prerelease = match.group(4)
    if prerelease and any(p.isdigit() and len(p) > 1 and p[0] == '0' for p in prerelease.split('.')):
        raise ValueError('Numeric prerelease identifiers cannot have leading zeroes')
    return {'version': tag[1:], 'tag': tag, 'source': source}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', action='store_true')
    parser.add_argument('--dist-dir', action='store_true')
    args = parser.parse_args()
    info = resolve_version()
    print('dist/' + info['tag'] if args.dist_dir else info['tag'] if args.tag else info['version'])
