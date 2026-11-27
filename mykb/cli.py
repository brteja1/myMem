"""Portable JSON CLI shared by agent adapters."""
import argparse
import json
import os
import sys
from pathlib import Path
from .store import Store
from ontfs.storage import atomic_write


def parser():
    p = argparse.ArgumentParser(description='myMem: portable ONTFS-backed agent memory')
    p.add_argument('--kb', help='Override the configured KB directory')
    p.add_argument('--config', default=os.environ.get('MYKB_CONFIG', str(Path.home() / '.config/mykb/config.json')))
    sub = p.add_subparsers(dest='command', required=True)
    s = sub.add_parser('init'); s.add_argument('path')
    s = sub.add_parser('capture'); s.add_argument('--title', required=True); s.add_argument('--source', required=True)
    s.add_argument('--file', help='UTF-8 file; otherwise read stdin'); s.add_argument('--type', default='note'); s.add_argument('--locator', default='')
    s = sub.add_parser('recall'); s.add_argument('query', nargs='?', default=''); s.add_argument('--type', default='')
    s.add_argument('--relation', default=''); s.add_argument('--limit', type=int, default=20)
    s = sub.add_parser('show'); s.add_argument('id')
    s = sub.add_parser('vocabulary'); s.add_argument('kind', choices=['type', 'relation'])
    s = sub.add_parser('propose-vocabulary'); s.add_argument('kind', choices=['type', 'relation']); s.add_argument('name')
    s.add_argument('--description', required=True); s.add_argument('--parent', default=''); s.add_argument('--node', default='')
    s = sub.add_parser('propose-link'); s.add_argument('subject'); s.add_argument('relation'); s.add_argument('target'); s.add_argument('--reason', required=True)
    s = sub.add_parser('proposals'); s.add_argument('--status', default='pending', choices=['pending', 'accepted', 'rejected', ''])
    s = sub.add_parser('decide'); s.add_argument('id'); s.add_argument('decision', choices=['accept', 'reject']); s.add_argument('--reviewer', required=True)
    s = sub.add_parser('export', help='Export complete KB to a ZIP archive'); s.add_argument('archive')
    s = sub.add_parser('import', help='Preview archive and semantic duplicates; apply only after review')
    s.add_argument('archive'); s.add_argument('--apply', action='store_true'); s.add_argument('--review', help='Approved semantic review JSON file')
    sub.add_parser('migrate', help='Upgrade legacy namespaces and RDF bodies to the current schema')
    s = sub.add_parser('serve'); s.add_argument('--port', type=int, default=8765)
    return p


def main(argv=None):
    p = parser(); a = p.parse_args(argv)
    try:
        if a.command == 'init':
            store = Store.initialize(a.path)
            config = Path(a.config).expanduser()
            config.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(config, json.dumps({'schemaVersion': 1, 'kb': str(store.path)}) + '\n')
            result = {'kb': str(store.path), 'config': str(config)}
        else:
            path = a.kb
            if not path:
                config = Path(a.config).expanduser()
                if not config.is_file():
                    raise ValueError('First run: ask the user for a KB location, then run scripts/kb init PATH')
                path = json.loads(config.read_text())['kb']
            if a.command == 'import':
                from .archive import import_archive
                review = json.loads(Path(a.review).read_text(encoding='utf-8')) if a.review else None
                result = import_archive(path, a.archive, a.apply, review)
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 0
            store = Store(path, allow_legacy=a.command == 'migrate')
            if a.command == 'capture':
                content = Path(a.file).read_text(encoding='utf-8') if a.file else sys.stdin.read()
                result = store.capture(a.title, content, a.source, a.type, a.locator)
            elif a.command == 'recall': result = store.search(a.query, a.type, a.relation, a.limit)
            elif a.command == 'show': result = store.get(a.id)
            elif a.command == 'vocabulary': result = store.vocabulary(a.kind)
            elif a.command == 'propose-vocabulary': result = {'id': store.propose_vocab(a.kind, a.name, a.description, a.parent, a.node)}
            elif a.command == 'propose-link': result = {'id': store.propose_link(a.subject, a.relation, a.target, a.reason)}
            elif a.command == 'proposals': result = store.proposals(a.status)
            elif a.command == 'decide': result = store.decide(a.id, a.decision == 'accept', a.reviewer)
            elif a.command == 'export':
                from .archive import export_archive
                result = export_archive(store, a.archive)
            elif a.command == 'migrate': result = store.migrate()
            elif a.command == 'serve':
                from .server import serve
                serve(path, a.port)
                return 0
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as error:
        print(json.dumps({'error': str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
