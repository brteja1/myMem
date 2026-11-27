"""R11/O1/O3 finite archive checks; RDFGraph exact triple membership/isomorphism.

Roundtrips compare independent source bytes/triples, rather than calling export
on both sides as an oracle. Semantic quality remains an agent review obligation.
"""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from rdflib import BNode, Literal, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF
from mykb.archive import export_archive, import_archive, inventory
from mykb.cli import main
from mykb.store import KB, Store

ROOT = Path(__file__).resolve().parents[1]


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = Store.initialize(self.root / 'source')
        self.archive = self.root / 'backup.zip'
        self.target = self.root / 'target'

    def capture(self, store, title='Durable writes', body='Publish persistent data atomically.'):
        return store.capture(title, body, 'session:archive', locator='selected text')['node']

    def review(self, path=None, duplicates=None):
        report = import_archive(path or self.target, self.archive)
        review = dict(report['review'], reviewer='test user', userApproved=True, semanticReviewCompleted=True, decision='keep-separate')
        review['semanticDuplicates'] = duplicates or []
        return review

    def data(self, path):
        return {str(p.relative_to(path)): p.read_bytes() for p in path.rglob('*') if p.is_file() and not p.name.endswith('.lock')}

    def rewrite(self, change):
        with zipfile.ZipFile(self.archive) as z:
            files = {n: z.read(n) for n in z.namelist()}
        change(files)
        with zipfile.ZipFile(self.archive, 'w') as z:
            for name, data in files.items():
                z.writestr(name, data)

    def test_complete_roundtrip_preserves_notes_graph_and_all_history(self):
        """R2/R5/R6/R11; RDFGraph contains: source triples survive, notes byte equal."""
        a = self.capture(self.source)
        b = self.capture(self.source, 'Backup', 'A second observation.')
        accepted = self.source.propose_link(a['id'], 'supports', b['id'], 'Evidence')
        self.source.decide(accepted, True, 'source reviewer')
        rejected = self.source.propose_link(b['id'], 'contradicts', a['id'], 'Not supported')
        self.source.decide(rejected, False, 'source reviewer')
        self.source.propose_vocab('type', 'trial', 'Trial definition', node=b['id'])
        blank = BNode()
        unrelated = (URIRef('urn:unrelated'), URIRef('urn:predicate'), blank)
        with self.source.db.transaction():
            self.source.g.add(unrelated)
            self.source.g.add((blank, URIRef('urn:value'), Literal('extra α')))
            self.source.db.is_dirty = True
        # Manual Markdown changes must be backed up verbatim, despite old checksum.
        note = self.source.path / a['content_file']
        note.write_bytes(b'# Current\r\n\r\nUpdated bytes \xce\xb1\n')
        (self.source.path / 'notes/orphan.md').write_bytes(b'Unreferenced note\r\n')
        source = Store(self.source.path)
        before_graph = set(source.g)
        before_notes = self.data(source.path)
        result = export_archive(source, self.archive)
        self.assertEqual(result['captures'], 2)
        with zipfile.ZipFile(self.archive) as z:
            manifest = json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['version'], 1)
            self.assertEqual(manifest['files'], inventory({n: z.read(n) for n in z.namelist() if n != 'manifest.json'}))
            self.assertNotIn('.ontfs.ttl.lock', z.namelist())
        preview = import_archive(self.target, self.archive)
        self.assertFalse(self.target.exists())
        self.assertEqual(len(preview['incoming']), 2)
        self.assertEqual(preview['existing'], [])
        import_archive(self.target, self.archive, True, self.review())
        restored = Store(self.target)
        self.assertEqual(restored.get(a['id']), source.get(a['id']))
        self.assertEqual(restored.proposals(''), source.proposals(''))
        self.assertEqual(restored.edges(), source.edges())
        self.assertEqual(restored.vocabulary('type'), source.vocabulary('type'))
        for name, data in before_notes.items():
            if name.startswith('notes/'):
                self.assertEqual((self.target / name).read_bytes(), data)
        # Remove only the new audit event, then compare graph isomorphism to source.
        stripped = restored.g
        for event in list(stripped.subjects(RDF.type, KB.ImportEvent)):
            stripped.remove((event, None, None))
        self.assertTrue(isomorphic(stripped, source.g))
        self.assertEqual(len(before_graph), len(stripped))
        before = self.data(self.target)
        result = import_archive(self.target, self.archive, True, self.review())
        self.assertEqual(result['addedTriples'], 0)
        self.assertEqual(self.data(self.target), before)

    def test_existing_import_requires_semantic_review_and_keeps_provenance(self):
        """R11: exact/lexical hints and full cross-corpus review; no auto-coalescing."""
        a = self.capture(self.source, 'Weather', 'Rain falls.')
        existing = Store.initialize(self.target)
        exact = self.capture(existing, 'Observation', 'Rain falls.')
        paraphrase = self.capture(existing, 'Precipitation', 'Water descends from clouds.')
        before = self.data(self.target)
        export_archive(self.source, self.archive)
        report = import_archive(self.target, self.archive)
        self.assertEqual(self.data(self.target), before)
        self.assertTrue(report['semanticReviewRequired'])
        self.assertEqual(len(report['existing']), 2)
        self.assertEqual(report['duplicateCandidates'][0]['basis'], 'exact-content')
        self.assertNotIn(paraphrase['id'], [p['existing'] for p in report['duplicateCandidates']])
        with self.assertRaisesRegex(ValueError, 'requires --review'):
            import_archive(self.target, self.archive, True)
        review = self.review()
        review['userApproved'] = False
        with self.assertRaisesRegex(ValueError, 'userApproved'):
            import_archive(self.target, self.archive, True, review)
        duplicate = {'incoming': a['id'], 'existing': paraphrase['id'], 'reason': 'Same rain observation expressed with different words.'}
        result = import_archive(self.target, self.archive, True, self.review(duplicates=[duplicate]))
        self.assertEqual(result['semanticDuplicates'], [duplicate])
        merged = Store(self.target)
        self.assertEqual(len(merged.search('')), 3)
        self.assertEqual(merged.get(a['id'])['source'], a['source'])
        self.assertEqual(merged.get(exact['id'])['content'], exact['content'])
        event = next(merged.g.subjects(RDF.type, KB.ImportEvent))
        self.assertEqual(json.loads(str(merged.g.value(event, KB.review)))['semanticDuplicates'], [duplicate])

    def test_review_staleness_graph_notes_archive_and_destination(self):
        """R11: exact snapshot binding prevents apply after content/data changes."""
        self.capture(self.source)
        existing = Store.initialize(self.target)
        node = self.capture(existing, 'Different', 'Existing body')
        export_archive(self.source, self.archive)
        review = self.review()
        (self.target / node['content_file']).write_text('Changed manually')
        with self.assertRaisesRegex(ValueError, 'stale'):
            import_archive(self.target, self.archive, True, review)
        review = self.review()
        self.capture(existing, 'New target capture', 'Another body')
        with self.assertRaisesRegex(ValueError, 'stale'):
            import_archive(self.target, self.archive, True, review)
        review = self.review()
        self.capture(self.source, 'New source capture', 'More source content')
        newer = self.root / 'new.zip'; export_archive(self.source, newer)
        with self.assertRaisesRegex(ValueError, 'stale'):
            import_archive(self.target, newer, True, review)
        elsewhere = self.root / 'elsewhere'
        with self.assertRaisesRegex(ValueError, 'stale'):
            import_archive(elsewhere, self.archive, True, review)
        self.assertFalse(elsewhere.exists())
        # Simulate a change between preflight and acquiring the write lock.
        import mykb.archive as module
        real_locked = module.locked
        @contextlib.contextmanager
        def raced(path):
            self.capture(Store(self.target), 'Racing writer', 'Another writer')
            with real_locked(path):
                yield
        review = self.review()
        with patch('mykb.archive.locked', raced):
            with self.assertRaisesRegex(ValueError, 'stale'):
                import_archive(self.target, self.archive, True, review)

    def test_identifier_and_file_conflicts_never_overwrite(self):
        """R6/R11: shared ID differences/file collisions fail, preserve target bytes."""
        node = self.capture(self.source)
        export_archive(self.source, self.archive)
        import_archive(self.target, self.archive, True, self.review())
        existing = Store(self.target)
        with existing.db.transaction():
            existing.g.set((URIRef(node['id']), KB.source, Literal('different provenance')))
            existing.db.is_dirty = True
        (self.target / node['content_file']).write_text('Different note')
        before = self.data(self.target)
        report = import_archive(self.target, self.archive)
        self.assertTrue(any('file' in c for c in report['conflicts']))
        self.assertTrue(any('id' in c for c in report['conflicts']))
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            import_archive(self.target, self.archive, True, self.review())
        self.assertEqual(self.data(self.target), before)

    def test_corruption_missing_notes_and_unsafe_members_rejected(self):
        """R11: manifest, paths, duplicates, symlinks, sizes and schemas fail closed."""
        self.capture(self.source)
        export_archive(self.source, self.archive)
        original = self.archive.read_bytes()
        cases = [lambda f: f.__setitem__('../escape.md', b'bad'),
                 lambda f: f.__setitem__('/absolute.md', b'bad'),
                 lambda f: f.__setitem__('notes\\escape.md', b'bad'),
                 lambda f: f.__setitem__('manifest.json', b'{}'),
                 lambda f: f.__setitem__('.ontfs.ttl', b'bad'),
                 lambda f: f.pop(next(n for n in f if n.startswith('notes/')))]
        for change in cases:
            self.archive.write_bytes(original)
            self.rewrite(change)
            with self.assertRaises(ValueError): import_archive(self.target, self.archive)
            self.assertFalse(self.target.exists())
        def valid_manifest_but_missing_note(files):
            files.pop(next(n for n in files if n.startswith('notes/')))
            manifest = json.loads(files.pop('manifest.json'))
            manifest['files'] = inventory(files)
            files['manifest.json'] = json.dumps(manifest).encode()
        self.archive.write_bytes(original); self.rewrite(valid_manifest_but_missing_note)
        with self.assertRaisesRegex(ValueError, 'snapshot'): import_archive(self.target, self.archive)
        self.archive.write_bytes(original)
        with zipfile.ZipFile(self.archive, 'a') as z:
            symlink = zipfile.ZipInfo('notes/link.md'); symlink.external_attr = 0o120777 << 16
            z.writestr(symlink, b'/tmp/escape')
        with self.assertRaisesRegex(ValueError, 'Unsafe'): import_archive(self.target, self.archive)
        self.archive.write_bytes(original)
        with patch('mykb.archive.MAX_MEMBER', 1):
            with self.assertRaisesRegex(ValueError, 'oversized'): import_archive(self.target, self.archive)
        with patch('mykb.archive.MAX_ENTRIES', 1):
            with self.assertRaisesRegex(ValueError, 'limits'): import_archive(self.target, self.archive)
        self.archive.write_bytes(b'not a zip')
        with self.assertRaisesRegex(ValueError, 'Invalid archive'): import_archive(self.target, self.archive)

    def test_write_failure_retry_and_symlink_destinations(self):
        """R2/R11: graph publication failure preserves graph; retry reuses orphans."""
        self.capture(self.source)
        export_archive(self.source, self.archive)
        review = self.review()
        with patch('ontfs.rdf_handler.atomic_write', side_effect=OSError('graph failed')):
            with self.assertRaisesRegex(OSError, 'graph failed'):
                import_archive(self.target, self.archive, True, review)
        self.assertFalse((self.target / '.ontfs.ttl').exists())
        self.assertTrue(list((self.target / 'notes').glob('*.md')))
        import_archive(self.target, self.archive, True, self.review())
        self.assertEqual(len(Store(self.target).search('')), 1)
        notes = self.target / 'notes'
        moved = self.root / 'moved'; notes.rename(moved); notes.symlink_to(moved)
        with self.assertRaisesRegex(ValueError, 'symbolic'):
            import_archive(self.target, self.archive)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            export_archive(self.source, self.archive)
        with self.assertRaisesRegex(ValueError, 'outside'):
            export_archive(self.source, self.source.path / 'bad.zip')

    def test_installed_zip_cli_and_config_remain_portable(self):
        """R1/R8/R11/O3: installed ZIP CLI works off-checkout, config unmodified."""
        self.capture(self.source)
        config = self.root / 'config.json'
        config.write_text(json.dumps({'schemaVersion': 1, 'kb': str(self.source.path)}))
        before = config.read_bytes()
        destination = self.root / 'skills'
        subprocess.run([sys.executable, str(ROOT / 'scripts/install.py'), '--destination', str(destination)], check=True, capture_output=True)
        launcher = destination / 'mymem/scripts/kb'
        def run(*args):
            return subprocess.run([sys.executable, str(launcher), '--config', str(config), *args], cwd=self.root, capture_output=True, text=True)
        result = run('export', str(self.archive)); self.assertEqual(result.returncode, 0, result.stderr)
        result = run('--kb', str(self.target), 'import', str(self.archive))
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertFalse(self.target.exists())
        review = dict(report['review'], reviewer='test user', userApproved=True, semanticReviewCompleted=True, decision='keep-separate')
        review_file = self.root / 'review.json'; review_file.write_text(json.dumps(review))
        result = run('--kb', str(self.target), 'import', str(self.archive), '--apply', '--review', str(review_file))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(config.read_bytes(), before)
        self.assertEqual(len(Store(self.target).search('')), 1)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main(['--kb', str(self.source.path), 'import', str(self.archive), '--apply'])
        self.assertEqual(code, 2)
        self.assertIn('requires --review', err.getvalue())
