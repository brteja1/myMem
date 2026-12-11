"""R1-R6: canonical RDF, vocabulary and proposal lifecycle."""
import hashlib
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deps' / 'ONTFS'))
from ontfs.rdf_handler import OntFSGraph
from ontfs.storage import atomic_write
from rdflib import Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD

KB = Namespace('urn:mymem:')
LEGACY_KB = Namespace('urn:research-kb:')
SCHEMA_VERSION = '3'
SEED_TYPES = {
    'concept': 'An idea or definition.',
    'best-practice': 'Recommended practice with context and limitations.',
    'note': 'A research note awaiting a more precise classification.',
    'meeting': 'Meeting notes, decisions and actions.',
    'research-finding': 'An observation or conclusion with supporting evidence.',
    'question': 'An open research question.',
}
SEED_RELATIONS = {
    'related-to': 'Shares a topic; no stronger logical claim.',
    'supports': 'Source supplies evidence supporting target.',
    'contradicts': 'Source conflicts with a claim in target.',
    'depends-on': 'Source requires target.',
    'applies-to': 'Source practice or finding applies to target.',
    'refines': 'Source makes target more specific.',
    'derived-from': 'Source was derived from target.',
}


def now():
    return datetime.now(timezone.utc).isoformat()


def ident():
    return URIRef(KB['node/' + str(uuid.uuid4())])


def slug(value):
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,63}', value):
        raise ValueError('Vocabulary names must match [a-z][a-z0-9-]{0,63}')
    return value


def term(kind, name):
    return URIRef(KB[kind + '/' + slug(name)])


def tokens(text):
    return set(re.findall(r'[^\W_]+', text.casefold(), re.UNICODE))


class Store:
    def __init__(self, path, allow_legacy=False):
        self.path = Path(path).expanduser().resolve()
        if not (self.path / '.ontfs.ttl').is_file():
            raise ValueError('KB is not initialized. Run: scripts/kb init PATH')
        self.db = OntFSGraph(str(self.path))
        legacy_version = self.g.value(LEGACY_KB.schema, LEGACY_KB.version)
        if legacy_version is not None:
            if str(legacy_version) not in ('1', '2'):
                raise ValueError('Unsupported legacy KB schema version: ' + str(legacy_version))
            if not allow_legacy:
                raise ValueError('Legacy namespace detected. Run scripts/kb migrate to upgrade to urn:mymem:')
        elif str(self.g.value(KB.schema, KB.version) or '') not in ('1', '2', SCHEMA_VERSION):
            raise ValueError('KB schema is missing or unsupported. Run init for an existing ONTFS graph.')

    @property
    def g(self):
        return self.db.graph

    @classmethod
    def initialize(cls, path):
        path = Path(path).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        db = OntFSGraph(str(path))
        with db.transaction():
            g = db.graph
            if g.value(LEGACY_KB.schema, LEGACY_KB.version) is not None:
                raise ValueError('Legacy namespace detected. Run scripts/kb migrate first')
            version = g.value(KB.schema, KB.version)
            if version is not None and str(version) not in ('1', '2', SCHEMA_VERSION):
                raise ValueError('Unsupported myMem schema version: ' + str(version))
            if version is None:
                g.add((KB.schema, KB.version, Literal(SCHEMA_VERSION)))
            for kind, values in [('type', SEED_TYPES), ('relation', SEED_RELATIONS)]:
                for name, description in values.items():
                    uri = term(kind, name)
                    if (uri, RDF.type, KB.Vocabulary) not in g:
                        cls._vocab(g, kind, name, description, '')
            db.is_dirty = True
        return cls(path)

    @staticmethod
    def _vocab(g, kind, name, description, parent):
        uri = term(kind, name)
        g.add((uri, RDF.type, KB.Vocabulary))
        g.add((uri, KB.kind, Literal(kind)))
        g.add((uri, RDFS.label, Literal(name)))
        g.add((uri, RDFS.comment, Literal(description)))
        if parent:
            g.add((uri, RDFS.subClassOf if kind == 'type' else RDFS.subPropertyOf, term(kind, parent)))
        event = ident()
        g.add((event, RDF.type, KB.VocabularyEvent))
        g.add((event, KB.target, uri))
        g.add((event, KB.created, Literal(now(), datatype=XSD.dateTime)))
        return uri

    def value(self, s, p):
        return str(self.g.value(s, p) or '')

    def content_path(self, relative):
        """Only local Markdown capture files may be referenced by the graph."""
        if not re.fullmatch(r'notes/[a-zA-Z0-9-]+\.md', relative):
            raise ValueError('Invalid capture Markdown path')
        path = self.path / relative
        if path.is_symlink() or (self.path / 'notes').is_symlink():
            raise ValueError('Capture Markdown paths must not be symbolic links')
        return path

    @staticmethod
    def markdown_name(node):
        return 'notes/' + hashlib.sha256(str(node).encode()).hexdigest() + '.md'

    def migrate(self):
        """Upgrade legacy terms and bodies under one lock; preserve existing files."""
        backup = None
        renamed = 0
        with self.db.transaction():
            old_version = self.g.value(LEGACY_KB.schema, LEGACY_KB.version)
            current_version = self.g.value(KB.schema, KB.version)
            if old_version is not None and str(old_version) not in ('1', '2'):
                raise ValueError('Unsupported legacy KB schema version: ' + str(old_version))
            if old_version is None and str(current_version or '') not in ('1', '2', SCHEMA_VERSION):
                raise ValueError('Unsupported KB schema version')
            triples = list(self.g)
            uris = {t for triple in triples for t in triple if isinstance(t, URIRef)}
            mapping = {t: URIRef(str(KB) + str(t)[len(str(LEGACY_KB)):])
                       for t in uris if str(t).startswith(str(LEGACY_KB))}
            if any(target in uris for target in mapping.values()):
                raise ValueError('Namespace migration collision; mixed legacy and mymem identifiers')
            if mapping or str(current_version) != SCHEMA_VERSION:
                backup = '.ontfs.ttl.pre-mymem-' + uuid.uuid4().hex + '.bak'
                atomic_write(self.path / backup, self.db.db_path.read_bytes().decode('utf-8'))
            if mapping:
                # Proposal endpoints are plain literals in the original storage contract.
                reference_fields = {LEGACY_KB.subject, LEGACY_KB.target, LEGACY_KB.node}
                converted = []
                for subject, predicate, obj in triples:
                    if (predicate in reference_fields and isinstance(obj, Literal)
                            and str(obj).startswith(str(LEGACY_KB))):
                        obj = Literal(str(KB) + str(obj)[len(str(LEGACY_KB)):],
                                      lang=obj.language, datatype=obj.datatype)
                    converted.append(tuple(mapping.get(t, t) for t in (subject, predicate, obj)))
                self.g.remove((None, None, None))
                for triple in converted:
                    self.g.add(triple)
                renamed = len(mapping)
            pending = []
            for n in self.g.subjects(RDF.type, KB.Capture):
                legacy = self.g.value(n, KB.content)
                if legacy is None:
                    continue
                relative = self.value(n, KB.contentFile) or self.markdown_name(n)
                path = self.content_path(relative)
                content = str(legacy)
                if path.exists() and path.read_bytes() != content.encode('utf-8'):
                    raise ValueError('Migration would overwrite different Markdown: ' + relative)
                pending.append((n, relative, path, content))
            for n, relative, path, content in pending:
                atomic_write(path, content)
                self.g.set((n, KB.contentFile, Literal(relative)))
                self.g.remove((n, KB.content, None))
            self.g.set((KB.schema, KB.version, Literal(SCHEMA_VERSION)))
            self.db.is_dirty = True
        return {'kb': str(self.path), 'migrated': len(pending), 'renamedTerms': renamed,
                'schemaVersion': int(SCHEMA_VERSION), 'namespace': str(KB), 'backup': backup}

    def vocabulary(self, kind):
        return sorted([{'name': self.value(s, RDFS.label), 'description': self.value(s, RDFS.comment),
                        'parent': self.value(s, RDFS.subClassOf if kind == 'type' else RDFS.subPropertyOf)}
                       for s in self.g.subjects(KB.kind, Literal(kind))
                       if (s, RDF.type, KB.Vocabulary) in self.g], key=lambda x: x['name'])

    def _exists(self, kind, name):
        return (term(kind, name), RDF.type, KB.Vocabulary) in self.g

    def _node(self, uri):
        uri = URIRef(uri)
        if (uri, RDF.type, KB.Capture) not in self.g:
            raise ValueError('Unknown capture: ' + str(uri))
        return uri

    def _proposal(self, kind, **fields):
        p = ident()
        self.g.add((p, RDF.type, KB.Proposal))
        for key, value in dict(fields, kind=kind, status='pending', created=now()).items():
            self.g.add((p, KB[key], Literal(value)))
        return str(p)

    def capture(self, title, content, source, node_type='note', locator=''):
        if not title.strip() or not content.strip() or not source.strip():
            raise ValueError('Title, content and source must be nonempty')
        slug(node_type)
        with self.db.transaction():
            if self.value(KB.schema, KB.version) != SCHEMA_VERSION:
                raise ValueError('Run scripts/kb migrate to move existing content to Markdown first')
            n = ident()
            relative = self.markdown_name(n)
            atomic_write(self.content_path(relative), content)
            known = self._exists('type', node_type)
            for p, value in [(RDF.type, KB.Capture), (KB.nodeType, term('type', node_type if known else 'note')),
                             (RDFS.label, Literal(title)), (KB.contentFile, Literal(relative)),
                             (KB.source, Literal(source)), (KB.locator, Literal(locator)),
                             (KB.created, Literal(now(), datatype=XSD.dateTime)),
                             (KB.checksum, Literal(hashlib.sha256(content.encode()).hexdigest()))]:
                self.g.add((n, p, value))
            proposals = []
            if not known:
                proposals.append(self._proposal('type', name=node_type,
                    description='Proposed capture type: ' + node_type, parent='', node=str(n),
                    reason='Requested type is unknown. Alternatives: ' + ', '.join(v['name'] for v in self.vocabulary('type'))))
            # Candidate selection and scoring are lexical; the agent reviews semantics.
            candidates = self.search(title + ' ' + content, limit=6)
            candidates = [c for c in candidates if c['id'] != str(n)][:5]
            for c in candidates:
                proposals.append(self._proposal('link', subject=str(n), relation='related-to', target=c['id'],
                    reason='Shared tokens: ' + ', '.join(sorted(tokens(title + ' ' + content) & tokens(c['title'] + ' ' + c['content']))[:20])))
            self.db.is_dirty = True
        return {'node': self.get(str(n)), 'proposals': proposals, 'candidates': candidates,
                'message': 'Review candidates for precise relations.' if candidates else 'No lexical overlap; inspect broader recall before proposing links.'}

    def get(self, node):
        n = self._node(node)
        relative = self.value(n, KB.contentFile)
        content = (self.content_path(relative).read_bytes().decode('utf-8') if relative
                   else self.value(n, KB.content))
        return {'id': str(n), 'title': self.value(n, RDFS.label), 'content': content,
                'content_file': relative,
                'type': self.value(n, KB.nodeType).rsplit('/', 1)[-1], 'source': self.value(n, KB.source),
                'locator': self.value(n, KB.locator), 'created': self.value(n, KB.created),
                'checksum': self.value(n, KB.checksum)}

    def edges(self):
        return sorted([{'source': str(s), 'relation': name['name'], 'target': str(o)}
                       for name in self.vocabulary('relation')
                       for s, o in self.g.subject_objects(term('relation', name['name']))
                       if (s, RDF.type, KB.Capture) in self.g and (o, RDF.type, KB.Capture) in self.g],
                      key=lambda x: (x['source'], x['relation'], x['target']))

    def search(self, query='', node_type='', relation='', limit=20):
        if limit < 0:
            raise ValueError('Limit must be nonnegative')
        words = tokens(query)
        connected = {e[k] for e in self.edges() if e['relation'] == relation for k in ('source', 'target')} if relation else None
        results = []
        for n in self.g.subjects(RDF.type, KB.Capture):
            d = self.get(str(n))
            if node_type and d['type'] != node_type or connected is not None and str(n) not in connected:
                continue
            score = len(words & tokens(d['title'])) * 3 + len(words & tokens(d['content']))
            if words and not score:
                continue
            results.append(dict(d, score=score))
        return sorted(results, key=lambda x: (-x['score'], x['id']))[:limit]

    def propose_vocab(self, kind, name, description, parent='', node=''):
        if kind not in ('type', 'relation') or not description.strip():
            raise ValueError('Vocabulary needs type/relation kind and a description')
        slug(name)
        with self.db.transaction():
            if self._exists(kind, name):
                raise ValueError('Vocabulary already exists')
            if parent and not self._exists(kind, parent):
                raise ValueError('Unknown vocabulary parent')
            if node:
                if kind != 'type':
                    raise ValueError('Only a type proposal can classify a node')
                self._node(node)
            p = self._proposal(kind, name=name, description=description, parent=parent, node=node)
            self.db.is_dirty = True
        return p

    def propose_link(self, subject, relation, target, reason):
        if not reason.strip():
            raise ValueError('A link proposal needs a reason')
        with self.db.transaction():
            self._node(subject)
            self._node(target)
            if not self._exists('relation', relation):
                raise ValueError('Propose and approve the relation vocabulary first')
            p = self._proposal('link', subject=subject, relation=relation, target=target, reason=reason)
            self.db.is_dirty = True
        return p

    def proposals(self, status='pending'):
        return sorted([dict(id=str(p), **{str(pred)[len(str(KB)):]: str(obj)
                       for pred, obj in self.g.predicate_objects(p) if str(pred).startswith(str(KB))})
                       for p in self.g.subjects(RDF.type, KB.Proposal)
                       if not status or self.value(p, KB.status) == status], key=lambda x: x['id'])

    def decide(self, proposal, accept, reviewer):
        if not reviewer.strip():
            raise ValueError('Reviewer is required')
        with self.db.transaction():
            p = URIRef(proposal)
            if (p, RDF.type, KB.Proposal) not in self.g or self.value(p, KB.status) != 'pending':
                raise ValueError('Unknown or already resolved proposal')
            kind = self.value(p, KB.kind)
            if accept:
                if kind == 'link':
                    s = self._node(self.value(p, KB.subject))
                    t = self._node(self.value(p, KB.target))
                    r = self.value(p, KB.relation)
                    if not self._exists('relation', r):
                        raise ValueError('Unknown relation')
                    self.g.add((s, term('relation', r), t))
                else:
                    name, parent = self.value(p, KB.name), self.value(p, KB.parent)
                    if parent and not self._exists(kind, parent):
                        raise ValueError('Unknown parent')
                    if not self._exists(kind, name):
                        self._vocab(self.g, kind, name, self.value(p, KB.description), parent)
                    n = self.value(p, KB.node)
                    if n:
                        self.g.set((self._node(n), KB.nodeType, term('type', name)))
            self.g.set((p, KB.status, Literal('accepted' if accept else 'rejected')))
            self.g.add((p, KB.reviewer, Literal(reviewer)))
            self.g.add((p, KB.decided, Literal(now(), datatype=XSD.dateTime)))
            self.db.is_dirty = True
        return {'id': proposal, 'status': 'accepted' if accept else 'rejected'}

    def add_edge(self, subject, relation, target, reason, reviewer):
        """Explicit browser approval, atomically persisted with its audit record."""
        if not reason.strip() or not reviewer.strip():
            raise ValueError('Reason and reviewer are required')
        with self.db.transaction():
            source, destination = self._node(subject), self._node(target)
            if not self._exists('relation', relation):
                raise ValueError('Unknown relation; approve vocabulary first')
            predicate = term('relation', relation)
            if (source, predicate, destination) in self.g:
                raise ValueError('This directed edge already exists')
            proposal = self._proposal('link', subject=subject, relation=relation,
                                      target=target, reason=reason)
            p = URIRef(proposal)
            self.g.add((source, predicate, destination))
            self.g.set((p, KB.status, Literal('accepted')))
            self.g.add((p, KB.reviewer, Literal(reviewer)))
            self.g.add((p, KB.decided, Literal(now(), datatype=XSD.dateTime)))
            self.db.is_dirty = True
        return {'id': proposal, 'status': 'accepted'}

    def delete_node(self, node, reviewer):
        """Remove from active graph; preserve Markdown, metadata and audit history."""
        if not reviewer.strip():
            raise ValueError('Reviewer is required')
        with self.db.transaction():
            n = self._node(node)
            for relation in self.vocabulary('relation'):
                predicate = term('relation', relation['name'])
                self.g.remove((n, predicate, None))
                self.g.remove((None, predicate, n))
            stamp = Literal(now(), datatype=XSD.dateTime)
            for proposal in self.proposals():
                if node in [proposal.get(k) for k in ('subject', 'target', 'node')]:
                    p = URIRef(proposal['id'])
                    self.g.set((p, KB.status, Literal('rejected')))
                    self.g.add((p, KB.reviewer, Literal(reviewer)))
                    self.g.add((p, KB.decided, stamp))
                    self.g.add((p, KB.resolutionReason, Literal('Referenced capture deleted')))
            self.g.remove((n, RDF.type, KB.Capture))
            self.g.add((n, RDF.type, KB.DeletedCapture))
            self.g.add((n, KB.deleted, stamp))
            self.g.add((n, KB.reviewer, Literal(reviewer)))
            self.db.is_dirty = True
        return {'id': node, 'status': 'deleted'}

    def export(self, query='', node_type='', relation=''):
        nodes = self.search(query, node_type, relation, limit=1000000)
        ids = {n['id'] for n in nodes}
        return {'nodes': nodes, 'edges': [e for e in self.edges() if e['source'] in ids and e['target'] in ids],
                'types': self.vocabulary('type'), 'relations': self.vocabulary('relation'),
                'proposals': self.proposals()}
