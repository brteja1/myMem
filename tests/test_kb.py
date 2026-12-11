"""Behavioral checks mapped to R1-R10 and retrieved catalog operations.

RDFGraph insert/contains: durable capture and proposal/edge separation.
RankedRetrieval rank/top-k: independently specified score, ties and prefix.
These are finite tests, not proof of retrieval quality or RDF entailment.
"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from mykb.cli import main
from mykb.server import make_server, handler_for
from mykb.store import Store, KB, term
from rdflib import Literal, URIRef
from rdflib.namespace import RDF

ROOT = Path(__file__).resolve().parents[1]


class KBTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'knowledge'
        self.s = Store.initialize(self.path)

    def capture(self, title='Atomic graph', body='Graph persistence is atomic.', kind='concept'):
        return self.s.capture(title, body, 'session:test', kind, 'selected excerpt')

    def test_persistence_provenance_and_unrelated_triples(self):
        """R2/R6/R10; RDFGraph-insert/contains with exact literal preservation."""
        triple = (URIRef('urn:other:s'), URIRef('urn:other:p'), Literal('keep me'))
        with self.s.db.transaction():
            self.s.g.add(triple); self.s.db.is_dirty = True
        text = 'Evidence α\n<script>alert(1)</script>\nQuotes: "yes"'
        n = self.capture(body=text)['node']
        reopened = Store(self.path)
        self.assertEqual(reopened.get(n['id'])['content'], text)
        self.assertEqual(n['checksum'], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(n['source'], 'session:test')
        self.assertEqual(n['locator'], 'selected excerpt')
        self.assertIn('+00:00', n['created'])
        self.assertIn(triple, reopened.g)
        Store.initialize(self.path)
        self.assertEqual(Store(self.path).get(n['id']), n)

    def test_every_capture_suggestions_and_separate_assertions(self):
        """R5; RDFGraph-contains: pending reification does not assert an edge."""
        first = self.capture()
        self.assertEqual(first['proposals'], [])
        second = self.capture(title='Atomic operations')
        self.assertTrue(second['candidates'])
        self.assertEqual(self.s.edges(), [])
        p = self.s.proposals()[0]
        self.assertIn('Shared tokens:', p['reason'])
        self.s.decide(p['id'], True, 'test user')
        self.assertEqual(self.s.edges(), [{'source': second['node']['id'], 'relation': 'related-to', 'target': first['node']['id']}])
        with self.assertRaises(ValueError): self.s.decide(p['id'], True, 'test user')
        self.assertEqual(self.s.proposals('accepted')[0]['reviewer'], 'test user')
        unmatched = self.capture('Zebra', 'Savannah wildlife')
        self.assertEqual(unmatched['candidates'], [])
        self.assertIn('No lexical overlap', unmatched['message'])

    def test_markdown_is_authoritative_for_recall_and_export(self):
        """R2/R3/R6/R7: exact body lives only in Markdown; readers use that file."""
        text = '# Evidence α\r\n\r\n<script>inert</script>\n'
        node = self.capture(body=text)['node']
        file = self.path / node['content_file']
        self.assertEqual(file.read_bytes(), text.encode('utf-8'))
        self.assertEqual(list(self.s.g.triples((None, KB.content, None))), [])
        self.assertNotIn('inert', (self.path / '.ontfs.ttl').read_text())
        file.write_text('# Revised\nUniqueMarkdownTerm', encoding='utf-8')
        reopened = Store(self.path)
        self.assertEqual(reopened.search('UniqueMarkdownTerm')[0]['id'], node['id'])
        self.assertIn('UniqueMarkdownTerm', reopened.export()['nodes'][0]['content'])
        file.unlink()
        with self.assertRaises(FileNotFoundError): reopened.get(node['id'])

    def test_legacy_migration_preserves_identity_links_and_history(self):
        """R2/R5/R6: migration preserves metadata/edges/review, removes RDF bodies."""
        a = self.capture()['node']
        b = self.capture('Other graph')['node']
        proposal = self.s.propose_link(a['id'], 'supports', b['id'], 'Evidence')
        self.s.decide(proposal, True, 'test user')
        with self.s.db.transaction():
            for node in (a, b):
                uri = URIRef(node['id'])
                self.s.g.remove((uri, KB.contentFile, None))
                self.s.g.add((uri, KB.content, Literal(node['content'])))
                (self.path / node['content_file']).unlink()
            self.s.g.set((KB.schema, KB.version, Literal('1')))
            self.s.db.is_dirty = True
        before_edges, before_history = self.s.edges(), self.s.proposals('')
        with self.assertRaisesRegex(ValueError, 'migrate'): self.capture()
        legacy = Store(self.path)
        conflicting = self.path / a['content_file']
        conflicting.write_text('User file must survive', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'overwrite'): legacy.migrate()
        self.assertEqual(conflicting.read_text(), 'User file must survive')
        self.assertEqual(Store(self.path).get(a['id'])['content'], a['content'])
        conflicting.unlink()
        with patch('mykb.store.atomic_write', side_effect=OSError('write failed')):
            with self.assertRaises(OSError): legacy.migrate()
        self.assertEqual(Store(self.path).get(a['id'])['content'], a['content'])
        legacy = Store(self.path)
        self.assertEqual(legacy.migrate()['migrated'], 2)
        reopened = Store(self.path)
        self.assertEqual(reopened.get(a['id']), a)
        self.assertEqual(reopened.edges(), before_edges)
        self.assertEqual(reopened.proposals(''), before_history)
        self.assertEqual(list(reopened.g.triples((None, KB.content, None))), [])
        self.assertEqual(reopened.migrate()['migrated'], 0)

    def test_namespace_upgrade_preserves_content_edges_and_review(self):
        """R2/R5/R6/R8: explicit schema-3 upgrade rewrites terms and endpoints only."""
        from mykb.store import LEGACY_KB
        a = self.capture(body='Literal urn:research-kb: text must survive.')['node']
        b = self.capture('Second capture')['node']
        accepted = self.s.propose_link(a['id'], 'supports', b['id'], 'Evidence')
        self.s.decide(accepted, True, 'test user')
        self.s.propose_vocab('type', 'experiment', 'An experiment', '', a['id'])
        before = {n['id']: n for n in self.s.search('')}
        history = self.s.proposals('')
        edges = self.s.edges()
        unrelated = (URIRef('urn:external:s'), URIRef('urn:external:p'), Literal('urn:research-kb:untouched'))
        def old(t):
            if isinstance(t, URIRef) and str(t).startswith(str(KB)):
                return URIRef(str(LEGACY_KB) + str(t)[len(str(KB)):])
            return t
        with self.s.db.transaction():
            triples = list(self.s.g)
            self.s.g.remove((None, None, None))
            for subject, predicate, obj in triples:
                if predicate in {KB.subject, KB.target, KB.node} and isinstance(obj, Literal):
                    obj = Literal(str(obj).replace(str(KB), str(LEGACY_KB), 1))
                self.s.g.add((old(subject), old(predicate), old(obj)))
            self.s.g.set((LEGACY_KB.schema, LEGACY_KB.version, Literal('2')))
            self.s.g.add(unrelated)
            self.s.db.is_dirty = True
        graph_before = (self.path / '.ontfs.ttl').read_bytes()
        files_before = {p.name: p.read_bytes() for p in (self.path / 'notes').iterdir()}
        with self.assertRaisesRegex(ValueError, 'migrate'):
            Store(self.path)
        with self.assertRaisesRegex(ValueError, 'migrate'):
            Store.initialize(self.path)
        legacy = Store(self.path, allow_legacy=True)
        with patch('mykb.store.atomic_write', side_effect=OSError('backup failed')):
            with self.assertRaisesRegex(OSError, 'backup failed'):
                legacy.migrate()
        self.assertEqual((self.path / '.ontfs.ttl').read_bytes(), graph_before)
        result = legacy.migrate()
        self.assertEqual(result['schemaVersion'], 3)
        self.assertGreater(result['renamedTerms'], 0)
        self.assertEqual((self.path / result['backup']).read_bytes(), graph_before)
        upgraded = Store(self.path)
        self.assertEqual({n['id']: n for n in upgraded.search('')}, before)
        self.assertEqual(upgraded.edges(), edges)
        self.assertEqual(upgraded.proposals(''), history)
        self.assertIn(unrelated, upgraded.g)
        self.assertFalse(any(isinstance(t, URIRef) and str(t).startswith(str(LEGACY_KB))
                             for triple in upgraded.g for t in triple))
        self.assertEqual({p.name: p.read_bytes() for p in (self.path / 'notes').iterdir()}, files_before)
        self.assertIsNone(upgraded.migrate()['backup'])
        proposal = next(p for p in upgraded.proposals() if p['kind'] == 'type')
        upgraded.decide(proposal['id'], True, 'test user')
        self.assertEqual(upgraded.get(a['id'])['type'], 'experiment')

    def test_namespace_upgrade_rejects_collisions_and_future_versions(self):
        """R6/R10: mixed identifiers or unknown schemas cannot silently merge data."""
        from mykb.store import LEGACY_KB
        with self.s.db.transaction():
            self.s.g.add((LEGACY_KB.schema, LEGACY_KB.version, Literal('2')))
            self.s.db.is_dirty = True
        before = (self.path / '.ontfs.ttl').read_bytes()
        with self.assertRaisesRegex(ValueError, 'collision'):
            Store(self.path, allow_legacy=True).migrate()
        self.assertEqual((self.path / '.ontfs.ttl').read_bytes(), before)
        with self.s.db.transaction():
            self.s.g.remove((LEGACY_KB.schema, None, None))
            self.s.g.set((KB.schema, KB.version, Literal('999')))
            self.s.db.is_dirty = True
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            Store(self.path)

    def test_markdown_paths_reject_traversal_and_symlinks(self):
        """R2/R7: graph references cannot read files outside the capture directory."""
        node = self.capture()['node']
        uri = URIRef(node['id'])
        self.s.g.set((uri, KB.contentFile, Literal('../outside.md')))
        with self.assertRaises(ValueError): self.s.get(node['id'])
        self.s.g.set((uri, KB.contentFile, Literal(node['content_file'])))
        file = self.path / node['content_file']
        file.unlink()
        file.symlink_to(Path(self.tmp.name) / 'outside.md')
        with self.assertRaises(ValueError): self.s.get(node['id'])

    def test_unknown_type_and_additive_vocabulary(self):
        """R4/R6; proposed type adoption reclassifies only its intended node."""
        old = self.capture('Existing note', 'Content', 'note')['node']
        result = self.capture('Experimental setup', 'Samples measured', 'experiment')
        new = result['node']
        self.assertEqual(new['type'], 'note')
        p = next(p for p in self.s.proposals() if p['kind'] == 'type')
        self.assertIn('Alternatives:', p['reason'])
        self.s.decide(p['id'], False, 'user')
        self.assertEqual(self.s.get(new['id'])['type'], 'note')
        proposal = self.s.propose_vocab('type', 'experiment', 'Setup and measured observations', 'note', new['id'])
        self.s.decide(proposal, True, 'user')
        reopened = Store(self.path)
        self.assertEqual(reopened.get(new['id'])['type'], 'experiment')
        self.assertEqual(reopened.get(old['id'])['type'], 'note')
        self.assertIn('experiment', [v['name'] for v in reopened.vocabulary('type')])
        self.assertGreater(len(list(reopened.g.subjects(RDF.type, KB.VocabularyEvent))), 13)
        self.assertEqual(len(reopened.search('', 'experiment')), 1)

    def test_new_relation_direction_and_search_filters(self):
        """R3/R5/R6: future predicates participate without code changes."""
        a = self.capture('Battery experiment', 'Measured lithium capacity', 'note')['node']['id']
        b = self.capture('Battery concept', 'Lithium battery model', 'concept')['node']['id']
        p = self.s.propose_vocab('relation', 'tests', 'Source experiment tests target concept', 'related-to')
        self.s.decide(p, True, 'user')
        p = self.s.propose_link(a, 'tests', b, 'Measurement tests capacity model')
        self.assertEqual(self.s.search('', relation='tests'), [])
        self.s.decide(p, True, 'user')
        self.assertIn({'source': a, 'relation': 'tests', 'target': b}, self.s.edges())
        self.assertEqual({n['id'] for n in self.s.search('', relation='tests')}, {a, b})
        self.assertEqual([n['id'] for n in self.s.search('lithium', 'concept', 'tests')], [b])
        self.assertEqual(self.s.search('unmatched'), [])
        self.assertEqual(self.s.search('', 'missing-type'), [])
        exported = self.s.export('', 'concept')
        self.assertEqual(len(exported['nodes']), 1)
        self.assertEqual(exported['edges'], [])

    def test_ranking_prefix_ties_and_zero(self):
        """R3; RankedRetrieval-rank/top-k, exact independently specified scores."""
        a = self.capture('Graph', 'Graph model')['node']
        b = self.capture('Other', 'Graph model')['node']
        c = self.capture('Other', 'Graph model')['node']
        expected = [a['id']] + sorted([b['id'], c['id']])
        actual = self.s.search('GRAPH')
        self.assertEqual([n['id'] for n in actual], expected)
        self.assertEqual([n['score'] for n in actual], [4, 1, 1])
        for k in range(5):
            self.assertEqual([n['id'] for n in self.s.search('graph', limit=k)], expected[:k])
        self.assertEqual(self.s.search('graph', limit=0), [])
        self.assertEqual(self.s.search('absent'), [])
        with self.assertRaises(ValueError): self.s.search(limit=-1)

    def test_invalid_mutations_are_atomic(self):
        """R2/R4/R5/R10: invalid inputs preserve the canonical file."""
        node = self.capture()['node']['id']
        before = (self.path / '.ontfs.ttl').read_bytes()
        operations = [lambda: self.capture(body=''),
                      lambda: self.s.capture('Title', 'Body', ''),
                      lambda: self.s.propose_vocab('type', '../bad', 'description'),
                      lambda: self.s.propose_vocab('type', 'experiment', 'description', 'missing'),
                      lambda: self.s.propose_link(node, 'supports', 'urn:missing', 'reason'),
                      lambda: self.s.propose_link(node, 'missing', node, 'reason'),
                      lambda: self.s.decide('urn:missing', True, 'reviewer')]
        for op in operations:
            with self.assertRaises(ValueError): op()
            self.assertEqual((self.path / '.ontfs.ttl').read_bytes(), before)

    def test_cli_config_file_stdin_and_override(self):
        """R1/R2/R8: first-run, explicit config, file capture and KB override."""
        config = Path(self.tmp.name) / 'config.json'
        def run(args, text=''):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), RedirectStdin(io.StringIO(text)):
                code = main(['--config', str(config)] + args)
            return code, out.getvalue(), err.getvalue()
        code, _, error = run(['recall'])
        self.assertEqual(code, 2); self.assertIn('First run', error)
        self.assertEqual(run(['init', str(self.path)])[0], 0)
        file = Path(self.tmp.name) / 'note.txt'; file.write_text('File evidence α')
        code, out, _ = run(['capture', '--title', 'File', '--source', str(file), '--file', str(file)])
        self.assertEqual(code, 0); self.assertEqual(json.loads(out)['node']['content'], 'File evidence α')
        code, out, _ = run(['capture', '--title', 'Stdin', '--source', 'session:test'], 'selected session text')
        self.assertEqual(code, 0); self.assertEqual(json.loads(out)['node']['content'], 'selected session text')
        other = Path(self.tmp.name) / 'other'; Store.initialize(other)
        self.assertEqual(json.loads(run(['--kb', str(other), 'recall'])[1]), [])
        self.assertEqual(len(json.loads(run(['recall'])[1])), 2)

    def test_http_read_only_filters_and_hosts(self):
        """R7: real HTTP projection, query filtering, static assets and isolation."""
        self.capture(body='<script>inert content</script>')
        try:
            server = make_server(self.path, 0)
        except PermissionError as error:
            self.skipTest('Environment disallows loopback sockets: ' + str(error))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.addCleanup(thread.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f'http://127.0.0.1:{server.server_port}'
        with urlopen(url + '/api/graph?q=atomic&type=concept') as r:
            self.assertEqual(len(json.load(r)['nodes']), 1)
        with urlopen(url + '/api/graph?q=zzzz') as r:
            self.assertEqual(json.load(r)['nodes'], [])
        with urlopen(url + '/') as r:
            self.assertIn(b'Knowledge graph', r.read())
            self.assertIn("script-src 'self'", r.headers['Content-Security-Policy'])
        for request, code in [(Request(url + '/', headers={'Host': 'evil.example'}), 403),
                              (Request(url + '/', headers={'Origin': 'https://evil.example'}), 403),
                              (Request(url + '/api/graph', method='POST'), 404),
                              (Request(url + '/../../dependency-lock.json'), 404)]:
            with self.assertRaises(HTTPError) as e: urlopen(request)
            self.assertEqual(e.exception.code, code)

    def test_http_handler_in_memory(self):
        """R7: exercise actual HTTP parser/handler without a network socket."""
        from types import SimpleNamespace
        node = self.capture(body='<script>inert content</script>')['node']
        class Connection:
            def __init__(self, request):
                self.input = io.BytesIO(request)
                self.output = io.BytesIO()
            def makefile(self, mode, *args): return self.input
            def sendall(self, data): self.output.write(data)
        def request(path='/', method='GET', headers=''):
            conn = Connection(f'{method} {path} HTTP/1.0\r\nHost: 127.0.0.1:8765\r\n{headers}\r\n'.encode())
            handler_for(self.path)(conn, ('127.0.0.1', 1), SimpleNamespace(server_port=8765))
            return conn.output.getvalue().split(b'\r\n\r\n', 1)
        head, body = request('/api/graph?q=atomic&type=concept')
        self.assertIn(b'200 OK', head)
        self.assertEqual(len(json.loads(body)['nodes']), 1)
        self.assertIn('<script>', json.loads(body)['nodes'][0]['content'])
        self.assertEqual(json.loads(body)['nodes'][0]['content_file'], node['content_file'])
        (self.path / node['content_file']).write_text('# Current Markdown\nUpdated body')
        head, body = request('/api/content?id=' + node['id'])
        self.assertIn(b'text/plain; charset=utf-8', head)
        self.assertEqual(body, b'# Current Markdown\nUpdated body')
        self.assertIn(b'404', request('/api/content?id=../../outside.md')[0])
        self.assertEqual(json.loads(request('/api/graph?q=zzzz')[1])['nodes'], [])
        self.assertIn(b"script-src 'self'", request()[0])
        for path, method, headers, status in [('/', 'GET', 'Origin: https://evil.example\r\n', b'403'),
                                              ('/api/graph', 'POST', '', b'404'),
                                              ('/../../dependency-lock.json', 'GET', '', b'404')]:
            self.assertIn(status, request(path, method, headers)[0])
        for path in ['/app.js', '/style.css', '/fonts/Inter.ttf', '/fonts/SourceSerif4.ttf']:
            self.assertIn(b'200 OK', request(path)[0])
            if path.startswith('/fonts/'):
                head, body = request(path)
                self.assertIn(b'font/ttf', head)
                self.assertTrue(body.startswith(b'\x00\x01\x00\x00'))
        self.assertIn(b'404', request('/fonts/../app.js')[0])

    def test_graph_editing_and_tombstone(self):
        """R5/R6/R7: RDFGraph insert/contains; exact active membership, finite deletion contract."""
        from mykb.store import KB, term
        from rdflib import Literal, URIRef
        from rdflib.namespace import RDF
        a = self.capture()['node']
        b = self.capture()['node']
        store = Store(self.path)
        result = store.add_edge(a['id'], 'supports', b['id'], 'Evidence', 'Alice')
        store.add_edge(b['id'], 'supports', a['id'], 'Reverse evidence', 'Alice')
        store.add_edge(a['id'], 'supports', a['id'], 'Self evidence', 'Alice')
        with self.assertRaises(ValueError):
            store.add_edge(a['id'], 'supports', b['id'], 'duplicate', 'Alice')
        pending = store.propose_link(b['id'], 'related-to', a['id'], 'Candidate')
        before = (self.path / a['content_file']).read_bytes()
        store.delete_node(a['id'], 'Alice')
        fresh = Store(self.path)
        self.assertEqual(fresh.edges(), [])
        self.assertEqual([n['id'] for n in fresh.search()], [b['id']])
        with self.assertRaises(ValueError): fresh.get(a['id'])
        with self.assertRaises(ValueError): fresh.delete_node(a['id'], 'Alice')
        with self.assertRaises(ValueError): fresh.add_edge(b['id'], 'supports', a['id'], 'bad', 'Alice')
        self.assertEqual((self.path / a['content_file']).read_bytes(), before)
        self.assertIn((URIRef(a['id']), RDF.type, KB.DeletedCapture), fresh.g)
        self.assertEqual(fresh.value(URIRef(a['id']), KB.reviewer), 'Alice')
        history = {p['id']:p for p in fresh.proposals('')}
        self.assertEqual(history[result['id']]['status'], 'accepted')
        self.assertEqual(history[pending]['status'], 'rejected')
        self.assertTrue(fresh.vocabulary('relation'))

    def test_http_graph_writes_in_memory(self):
        """R7: real parser, token/origin/content validation and persisted writes without sockets."""
        from types import SimpleNamespace
        a, b = self.capture()['node'], self.capture()['node']
        handler = handler_for(self.path)
        class Connection:
            def __init__(self, request):
                self.input, self.output = io.BytesIO(request), io.BytesIO()
            def makefile(self, mode, *args): return self.input
            def sendall(self, data): self.output.write(data)
        def request(path, payload=None, token='', origin='', raw=None, mime='application/json'):
            body = (json.dumps(payload).encode() if raw is None else raw) if payload is not None or raw is not None else b''
            method = 'POST' if payload is not None or raw is not None else 'GET'
            headers = f'Host: localhost:8765\r\nContent-Type: {mime}\r\nContent-Length: {len(body)}\r\nX-MyMem-Token: {token}\r\n'
            if origin: headers += f'Origin: {origin}\r\n'
            conn = Connection(f'{method} {path} HTTP/1.0\r\n{headers}\r\n'.encode()+body)
            handler(conn, ('127.0.0.1',1), SimpleNamespace(server_port=8765))
            return conn.output.getvalue().split(b'\r\n\r\n',1)
        token = json.loads(request('/api/graph')[1])['mutationToken']
        edge = dict(subject=a['id'], relation='supports', target=b['id'], reason='Evidence', reviewer='Browser user')
        self.assertIn(b'403', request('/api/edges',edge)[0])
        self.assertIn(b'403', request('/api/edges',edge,token,origin='https://evil.example')[0])
        self.assertIn(b'415', request('/api/edges',edge,token,mime='text/plain')[0])
        for invalid in [[], dict(edge, target='missing'), dict(edge, relation='unknown'), dict(edge, reviewer=''), dict(edge, reason=3)]:
            self.assertIn(b'400', request('/api/edges',invalid,token)[0])
        self.assertIn(b'400', request('/api/edges',token=token,raw=b'{')[0])
        self.assertEqual(Store(self.path).edges(), [])
        self.assertIn(b'200', request('/api/edges',edge,token)[0])
        self.assertEqual(len(Store(self.path).edges()),1)
        self.assertIn(b'200', request('/api/nodes/delete',dict(node=a['id'],reviewer='Alice'),token)[0])
        self.assertEqual(Store(self.path).edges(),[])
        self.assertIn(b'404', request('/api/content?id='+a['id'])[0])

    def test_concurrent_capture_preserves_all_writes(self):
        """R6/R10: ONTFS cross-process transaction prevents lost updates."""
        file = Path(self.tmp.name) / 'concurrent.txt'; file.write_text('Concurrent graph evidence')
        processes = [subprocess.Popen([sys.executable, str(ROOT / 'scripts/kb'), '--kb', str(self.path),
                     'capture', '--title', f'Worker {i}', '--source', 'test:concurrent', '--file', str(file)],
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                     for i in range(4)]
        for process in processes:
            out, err = process.communicate()
            self.assertEqual(process.returncode, 0, err)
        self.assertEqual(len(Store(self.path).search('')), 4)

    def test_installed_skill_executes_outside_checkout(self):
        """R8: self-contained copy and launcher work from another directory."""
        destination = Path(self.tmp.name) / 'agent-skills'
        subprocess.run([sys.executable, str(ROOT / 'scripts/install.py'), '--destination', str(destination)], check=True, capture_output=True)
        launcher = destination / 'mymem/scripts/kb'
        p = subprocess.run([sys.executable, str(launcher), '--kb', str(self.path), 'recall'], cwd=self.tmp.name, check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout), [])
        p = subprocess.run([sys.executable, str(ROOT / 'scripts/install.py'), '--destination', str(destination)], capture_output=True)
        self.assertEqual(p.returncode, 2)
        subprocess.run([sys.executable, str(ROOT / 'scripts/install.py'), '--destination', str(destination), '--update'], check=True, capture_output=True)
        node = self.capture(body='Installed runtime Markdown evidence')['node']
        p = subprocess.run([sys.executable, str(launcher), '--kb', str(self.path), 'show', node['id']], cwd=self.tmp.name, check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout)['content_file'], node['content_file'])


# contextlib has no redirect_stdin in supported Python versions.
class RedirectStdin(contextlib._RedirectStream):
    _stream = 'stdin'


if __name__ == '__main__': unittest.main()
