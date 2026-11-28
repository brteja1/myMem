#!/usr/bin/env python3
"""Install or remove a self-contained skill without editing host config or KB data."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def install(destination, update=False):
    target = Path(destination).expanduser().resolve() / 'mymem'
    if target.exists() and not update:
        raise ValueError('Destination exists; choose a fresh destination: ' + str(target))
    if target.exists() and not (target / 'runtime/mykb/store.py').is_file():
        raise ValueError('Refusing to update an unrecognized skill installation: ' + str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / 'skills/mymem', target, dirs_exist_ok=update)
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


def uninstall(destination, archive=None):
    # Resolve the parent, not the child: a symlink named mymem must be refused.
    target = Path(destination).expanduser().resolve() / 'mymem'
    if target.is_symlink():
        raise ValueError('Refusing to uninstall a symbolic link: ' + str(target))
    if not target.exists():
        if archive is not None:
            raise ValueError('No skill installed at ' + str(target) + '; use scripts/kb export to back up your KB')
        return target
    if not ((target / 'SKILL.md').is_file() and
            (target / 'runtime/mykb/store.py').is_file()):
        raise ValueError('Refusing to uninstall an unrecognized skill installation: ' + str(target))
    if archive is not None:
        path = Path(archive).expanduser().absolute()
        if path.resolve().is_relative_to(target):
            raise ValueError('Choose an export archive outside the skill installation')
        subprocess.run([sys.executable, str(ROOT / 'scripts/kb'), 'export', str(path)], check=True)
    shutil.rmtree(target)
    return target


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination', required=True, help='Agent skills directory; no host configuration is changed')
    action = p.add_mutually_exclusive_group()
    action.add_argument('--update', action='store_true', help='Refresh an existing skill runtime, preserving its ONTFS source')
    action.add_argument('--uninstall', action='store_true', help='Remove only a recognized mymem installation; absent is a no-op')
    p.add_argument('--export', metavar='ARCHIVE.zip', help='Export the configured KB before uninstalling')
    a = p.parse_args()
    if a.export is not None and not a.uninstall:
        p.error('--export requires --uninstall')
    try:
        if a.uninstall:
            print(json.dumps({'uninstalled': str(uninstall(a.destination, a.export))}))
        else:
            print(json.dumps({'installed': str(install(a.destination, a.update))}))
    except subprocess.CalledProcessError:
        p.exit(2, 'KB export failed; the skill was not removed.\n')
    except (OSError, ValueError) as e: p.exit(2, str(e) + '\n')
