#!/usr/bin/env python3
"""Register and initialize pinned ONTFS after parent Git metadata is writable."""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True).strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check', action='store_true', help='Read-only verification of gitlink and checkout')
    a = p.parse_args()
    lock = json.loads((ROOT / 'dependency-lock.json').read_text())['ONTFS']
    revision, path = lock['revision'], lock['path']
    try:
        git('rev-parse', '--show-toplevel')
        if not a.check:
            # A supplied tracked source snapshot must be moved aside manually;
            # never delete a potentially modified dependency tree.
            dep = ROOT / path
            if dep.exists() and any(dep.iterdir()) and not (dep / '.git').exists():
                raise ValueError('ONTFS source snapshot present. Move deps/ONTFS to a backup outside the checkout, then rerun.')
            entry = git('ls-files', '--stage', '--', path)
            if not entry:
                git('submodule', 'add', lock['url'], path)
            git('submodule', 'update', '--init', '--', path)
            git('-C', path, 'fetch', 'origin', revision)
            git('-C', path, 'checkout', '--detach', revision)
            git('add', '.gitmodules', path)
        entry = git('ls-files', '--stage', '--', path)
        actual = git('-C', path, 'rev-parse', 'HEAD')
        if not entry.startswith('160000 ' + revision + ' ') or actual != revision:
            raise ValueError('Missing or mismatched ONTFS parent gitlink / checkout')
        print('ONTFS submodule verified at ' + revision)
    except (subprocess.CalledProcessError, ValueError) as e:
        p.exit(2, 'Submodule setup incomplete: ' + str(e) + '\n')


if __name__ == '__main__': main()
