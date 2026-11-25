#!/usr/bin/env python3
"""Build a self-contained Agent Skills installation without editing host config."""
import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def install(destination, update=False):
    target = Path(destination).expanduser().resolve() / 'research-kb'
    if target.exists() and not update:
        raise ValueError('Destination exists; choose a fresh destination: ' + str(target))
    if target.exists() and not (target / 'runtime/mykb/store.py').is_file():
        raise ValueError('Refusing to update an unrecognized skill installation: ' + str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / 'skills/research-kb', target, dirs_exist_ok=update)
    runtime = target / 'runtime'
    runtime.mkdir(exist_ok=update)
    for name in ('mykb', 'web', 'scripts'):
        shutil.copytree(ROOT / name, runtime / name, dirs_exist_ok=update, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    # Only ONTFS runtime and license are needed; never copy a nested Git database.
    dep = runtime / 'deps/ONTFS'
    dep.mkdir(parents=True, exist_ok=update)
    if not update or not (dep / 'ontfs').exists():
        shutil.copytree(ROOT / 'deps/ONTFS/ontfs', dep / 'ontfs', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ('LICENSE', 'pyproject.toml'):
        if (ROOT / 'deps/ONTFS' / name).exists(): shutil.copy2(ROOT / 'deps/ONTFS' / name, dep / name)
    for name in ('requirements.txt', 'dependency-lock.json'):
        shutil.copy2(ROOT / name, runtime / name)
    return target


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination', required=True, help='Agent skills directory; no host configuration is changed')
    p.add_argument('--update', action='store_true', help='Refresh an existing skill runtime, preserving its ONTFS source')
    a = p.parse_args()
    try: print(json.dumps({'installed': str(install(a.destination, a.update))}))
    except (OSError, ValueError) as e: p.exit(2, str(e) + '\n')
