"""R11: portable snapshots and explicit, agent-reviewed additive imports.

Hashes detect damage and stale reviews; they do not authenticate an archive or
prove that an agent/human actually performed the declared semantic review.
"""
import hashlib
import io
import json
import os
import re
import stat
import tempfile
import zipfile
from pathlib import Path

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.compare import isomorphic, to_canonical_graph
from rdflib.namespace import RDF
from .store import KB, LEGACY_KB, SCHEMA_VERSION, Store, now, tokens
from ontfs.rdf_handler import OntFSGraph
from ontfs.storage import atomic_write, locked

MAX_ENTRIES = 10_000
MAX_MEMBER = 64 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
NOTE = re.compile(r'notes/[a-zA-Z0-9-]+\.md\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')


def safe_path(name):
    return name in {'.ontfs.ttl', 'manifest.json'} or NOTE.fullmatch(name) is not None


def read_notes(path):
    directory = path / 'notes'
    if directory.is_symlink():
        raise ValueError('Notes directory must not be a symbolic link')
    files = {}
    if directory.exists():
        for file in sorted(directory.iterdir()):
            relative = 'notes/' + file.name
            if NOTE.fullmatch(relative):
                if file.is_symlink() or not file.is_file():
                    raise ValueError('Archive notes must be regular files: ' + relative)
                files[relative] = file.read_bytes()
    return files


def inspect(files):
    """Validate schema/content and expose the same full capture view as Store."""
    with tempfile.TemporaryDirectory(prefix='mymem-archive-') as tmp:
        root = Path(tmp)
        for name, data in files.items():
            file = root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        try:
            store = Store(root)
            g = store.g
            if (set(g.objects(KB.schema, KB.version)) != {Literal(SCHEMA_VERSION)}
                    or any(isinstance(t, URIRef) and str(t).startswith(str(LEGACY_KB))
                           for triple in g for t in triple)):
                raise ValueError('Archive requires schema 3 and urn:mymem:; migrate before exporting')
            for node in g.subjects(RDF.type, KB.Capture):
                refs = list(g.objects(node, KB.contentFile))
                if len(refs) != 1 or not NOTE.fullmatch(str(refs[0])):
                    raise ValueError('Each capture needs one safe Markdown reference')
                if list(g.objects(node, KB.content)):
                    raise ValueError('Archive contains legacy RDF bodies; migrate first')
            # Validate even unreferenced note bytes, preserving original newlines.
            for name, data in files.items():
                if name.startswith('notes/'):
                    data.decode('utf-8')
            nodes = store.search('', limit=1_000_000)
        except Exception as error:
            raise ValueError('Invalid KB snapshot: ' + str(error)) from error
        return g, nodes


def snapshot(path):
    path = Path(path).expanduser().absolute()
    if path.is_symlink() or (path / '.ontfs.ttl').is_symlink():
        raise ValueError('KB and graph must not be symbolic links')
    graph_file = path / '.ontfs.ttl'
    notes = read_notes(path)
    if not graph_file.exists():
        if path.exists() and any(p.name not in {'.ontfs.ttl.lock', 'notes'} for p in path.iterdir()):
            raise ValueError('New import destination must be empty or an initialized KB')
        return notes, Graph(), []
    # Parse using its original base before portable serialization.
    store = Store(path)
    files = {'.ontfs.ttl': store.g.serialize(format='turtle').encode('utf-8'), **notes}
    g, nodes = inspect(files)
    # Original bytes bind the review to the exact on-disk graph as well.
    files['.ontfs.ttl'] = graph_file.read_bytes()
    return files, g, nodes


def inventory(files):
    return {name: {'size': len(data), 'sha256': digest(data)} for name, data in sorted(files.items())}


def export_archive(store, destination):
    destination = Path(destination).expanduser().absolute()
    if destination.suffix.lower() != '.zip':
        raise ValueError('Export destination must have a .zip extension')
    if destination == store.path or store.path in destination.parents:
        raise ValueError('Export ZIP must be outside the KB directory')
    if destination.exists() or destination.is_symlink():
        raise ValueError('Export destination already exists')
    with store.db.transaction():
        files = {'.ontfs.ttl': store.g.serialize(format='turtle').encode('utf-8'), **read_notes(store.path)}
        _, nodes = inspect(files)
        manifest = {'format': 'mymem-archive', 'version': 1, 'schemaVersion': 3,
                    'namespace': str(KB), 'files': inventory(files)}
        files['manifest.json'] = encoded(manifest)
        if len(files) > MAX_ENTRIES or any(len(b) > MAX_MEMBER for b in files.values()) or sum(map(len, files.values())) > MAX_TOTAL:
            raise ValueError('KB exceeds archive size limits')
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                archive.writestr(name, data)
        payload = output.getvalue()
        if len(payload) > MAX_TOTAL:
            raise ValueError('ZIP exceeds archive size limit')
        # Exclusive publication also refuses a destination created during export.
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.mymem-', delete=False) as handle:
            temporary = Path(handle.name)
            try:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
                # Atomic, no-clobber publication on the same filesystem.
                os.link(temporary, destination)
            finally:
                temporary.unlink()
    return {'archive': str(destination), 'captures': len(nodes), 'files': len(files), 'sha256': digest(payload)}


def load_archive(path):
    path = Path(path).expanduser()
    if path.stat().st_size > MAX_TOTAL:
        raise ValueError('ZIP exceeds archive size limit')
    payload = path.read_bytes()
    files = {}
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            members = archive.infolist()
            if len(members) > MAX_ENTRIES or sum(m.file_size for m in members) > MAX_TOTAL:
                raise ValueError('Archive exceeds expanded size or entry limits')
            for member in members:
                mode = member.external_attr >> 16
                if (not safe_path(member.filename) or member.filename in files
                        or member.file_size > MAX_MEMBER or member.flag_bits & 1
                        or stat.S_ISLNK(mode) or member.is_dir()):
                    raise ValueError('Unsafe, duplicate or oversized archive member: ' + member.filename)
                files[member.filename] = archive.read(member)
        manifest = json.loads(files.pop('manifest.json'))
        if (manifest.get('format') != 'mymem-archive' or manifest.get('version') != 1
                or manifest.get('schemaVersion') != 3 or manifest.get('namespace') != str(KB)):
            raise ValueError('Unsupported archive format or schema')
        if '.ontfs.ttl' not in files or manifest.get('files') != inventory(files):
            raise ValueError('Archive inventory/checksum mismatch')
        g, nodes = inspect(files)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, KeyError, TypeError, AttributeError, UnicodeError) as error:
        raise ValueError('Invalid archive: ' + str(error)) from error
    archive_hash = digest(payload)
    scoped = Graph()
    for triple in to_canonical_graph(g):
        scoped.add(tuple(BNode(archive_hash + str(t)) if isinstance(t, BNode) else t for t in triple))
    return files, scoped, nodes, archive_hash


def definition(graph, subject, relations):
    """A shared resource's definition, including its reachable blank structures."""
    result = Graph()
    pending, visited = [subject], set()
    while pending:
        node = pending.pop()
        if node in visited:
            continue
        visited.add(node)
        for predicate, obj in graph.predicate_objects(node):
            if node == subject and predicate in relations:
                continue
            result.add((node, predicate, obj))
            if isinstance(obj, BNode):
                pending.append(obj)
    return result


def preview(archive_hash, incoming_files, incoming_graph, incoming_nodes, path):
    existing_files, existing_graph, existing_nodes = snapshot(path)
    conflicts = []
    for name, data in incoming_files.items():
        if name != '.ontfs.ttl' and name in existing_files and existing_files[name] != data:
            conflicts.append({'file': name, 'reason': 'Different existing Markdown bytes'})
    # Same resource may have additional accepted relationship edges, but its
    # defining metadata/history must agree. Arbitrary shared subject differences
    # fail closed; never use graph.set to overwrite existing statements.
    relations = {s for g in (incoming_graph, existing_graph)
                 for s in g.subjects(KB.kind, Literal('relation'))
                 if str(s).startswith(str(KB) + 'relation/') and (s, RDF.type, KB.Vocabulary) in g}
    common = set(incoming_graph.subjects()) & set(existing_graph.subjects())
    for subject in sorted((s for s in common if not isinstance(s, BNode)), key=str):
        before = definition(existing_graph, subject, relations)
        after = definition(incoming_graph, subject, relations)
        if not isomorphic(before, after):
            conflicts.append({'id': str(subject), 'reason': 'Different existing resource definition/history'})
    candidates = []
    for incoming in incoming_nodes:
        for existing in existing_nodes:
            if incoming['id'] == existing['id']:
                continue
            exact = incoming['content'] == existing['content']
            shared = tokens(incoming['title'] + ' ' + incoming['content']) & tokens(existing['title'] + ' ' + existing['content'])
            if exact or shared:
                candidates.append({'incoming': incoming['id'], 'existing': existing['id'],
                                   'basis': 'exact-content' if exact else 'lexical-overlap',
                                   'sharedTokens': sorted(shared)})
    token = digest(encoded({'archive': archive_hash, 'destination': str(path), 'files': inventory(existing_files)}))
    return {'mode': 'preview', 'kb': str(path), 'archiveSha256': archive_hash,
            'reviewToken': token, 'conflicts': conflicts,
            'incoming': incoming_nodes, 'existing': existing_nodes,
            'duplicateCandidates': candidates,
            'semanticReviewRequired': bool(existing_nodes and incoming_nodes),
            'message': 'Compare all incoming and existing content for semantic duplicates, including paraphrases without shared tokens. Show findings and reasons to the user before applying. Candidates are lexical hints only.',
            'review': {'reviewToken': token, 'reviewer': '', 'semanticDuplicates': [],
                       'decision': 'pending', 'semanticReviewCompleted': False, 'userApproved': False}}


def validate_review(review, report):
    if not isinstance(review, dict) or review.get('reviewToken') != report['reviewToken']:
        raise ValueError('Missing or stale import review; run import preview again')
    if (not isinstance(review.get('reviewer'), str) or not review['reviewer'].strip()
            or review.get('decision') != 'keep-separate' or review.get('userApproved') is not True
            or review.get('semanticReviewCompleted') is not True
            or not isinstance(review.get('semanticDuplicates'), list)):
        raise ValueError('Import review needs reviewer, semanticDuplicates, decision keep-separate, semanticReviewCompleted and userApproved true')
    incoming = {n['id'] for n in report['incoming']}
    existing = {n['id'] for n in report['existing']}
    for pair in review['semanticDuplicates']:
        if (not isinstance(pair, dict) or pair.get('incoming') not in incoming or pair.get('existing') not in existing
                or not isinstance(pair.get('reason'), str) or not pair['reason'].strip()):
            raise ValueError('Semantic duplicate finding needs valid incoming/existing IDs and reason')


def import_archive(path, archive, apply=False, review=None):
    path = Path(path).expanduser().absolute()
    files, graph, nodes, archive_hash = load_archive(archive)
    if not apply:
        if review is not None:
            raise ValueError('--review requires --apply')
        return preview(archive_hash, files, graph, nodes, path)
    if review is None:
        raise ValueError('Apply requires --review FILE after preview and user approval')
    # Validate before acquiring a lock that can create a new destination directory.
    report = preview(archive_hash, files, graph, nodes, path)
    validate_review(review, report)
    if report['conflicts']:
        raise ValueError('Import conflicts must be resolved before apply: ' + json.dumps(report['conflicts']))
    with locked(path / '.ontfs.ttl'):
        report = preview(archive_hash, files, graph, nodes, path)
        validate_review(review, report)
        if report['conflicts']:
            raise ValueError('Import conflicts must be resolved before apply')
        db = OntFSGraph(str(path))
        existing = db.graph
        event = URIRef(KB['import/' + archive_hash])
        already_imported = (event, RDF.type, KB.ImportEvent) in existing
        # Files precede graph publication, matching capture/migrate crash semantics.
        # Failed publication can leave identical orphan notes; retries reuse them.
        for name, data in files.items():
            if name == '.ontfs.ttl':
                continue
            target = path / name
            if target.is_symlink() or (path / 'notes').is_symlink():
                raise ValueError('Import notes must not be symbolic links')
            if target.exists():
                if target.read_bytes() != data:
                    raise ValueError('Import would overwrite Markdown: ' + name)
            else:
                atomic_write(target, data)
        merged = Graph()
        for triple in existing:
            merged.add(triple)
        before = len(merged)
        if not already_imported:
            for triple in graph:
                merged.add(triple)
        if (event, RDF.type, KB.ImportEvent) not in merged:
            merged.add((event, RDF.type, KB.ImportEvent))
            merged.add((event, KB.created, Literal(now())))
            merged.add((event, KB.review, Literal(encoded(review).decode('utf-8'))))
            merged.add((event, KB.checksum, Literal(archive_hash)))
        added = len(merged) - before
        if added:
            db.graph = merged
            db.is_dirty = True
            db.save()
    return {'mode': 'imported', 'kb': str(path), 'addedTriples': added,
            'captures': len(nodes), 'semanticDuplicates': review['semanticDuplicates'],
            'decision': 'keep-separate', 'reviewEvent': str(event)}
