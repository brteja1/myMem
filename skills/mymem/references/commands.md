# Commands

Run the skill's `scripts/kb` (or the repository's `scripts/kb`). Global options
`--kb PATH` and `--config PATH` precede the subcommand. `MYKB_CONFIG` changes the
default config file; otherwise it is `~/.config/mykb/config.json`.

```sh
scripts/kb init /path/chosen/by/user
scripts/kb migrate
scripts/kb capture --title 'Atomic graph writes' --source 'session:2026-11-25' --locator 'selected discussion' --type best-practice --file /tmp/excerpt.txt
scripts/kb recall 'atomic graph' --type best-practice --limit 10
scripts/kb recall '' --relation depends-on
scripts/kb show urn:mymem:node/UUID
scripts/kb vocabulary type
scripts/kb vocabulary relation
scripts/kb proposals
scripts/kb propose-vocabulary type experiment --description 'Experimental setup, observations and limitations' --parent note --node urn:mymem:node/UUID
scripts/kb propose-vocabulary relation tests --description 'Source experiment tests target claim'
scripts/kb propose-link SOURCE_ID supports TARGET_ID --reason 'Specific evidence supporting the target'
scripts/kb decide PROPOSAL_ID accept --reviewer 'user approval in this session'
scripts/kb decide PROPOSAL_ID reject --reviewer 'user decision in this session'
scripts/kb export /path/mymem-backup.zip
scripts/kb import /path/mymem-backup.zip
scripts/kb --kb /chosen/restore/path import /path/mymem-backup.zip
scripts/kb serve --port 8765
```

Use `--status accepted`, `--status rejected` or `--status ''` to inspect history.
An empty query browses captures. Query tokens use Unicode case-folding, OR
matching, title hits weighted 3 and body hits 1. Types/relations are exact slug
filters; relation selects nodes incident to an accepted edge of that kind. Sort
by descending integer score and ascending stable ID. Limit zero returns none.

Unknown requested type returns a proposal; until approved, the capture is a note.
Suggested links are reified proposals and do not appear as asserted graph edges.
Approval is atomic and auditable. Ontology additions are additive; renames,
deletions, content edits and inferred entailments are deliberately outside v1.

After capture, the agent reads `vocabulary relation`, uses `recall` with relevant
terms and synonyms, and reads candidate notes with `show`. These CLI operations
support the skill's semantic connection review; capture itself only supplies
lexical candidates. Use supported predicates with `propose-link` and explain the
note pair, direction and evidence. Report no justified matches or incomplete review.
For a missing predicate, use `propose-vocabulary relation NAME --description TEXT`
(with `--parent EXISTING_RELATION` if useful), present its proposal ID, and wait
for user approval before `decide ... accept`. Only then propose the concrete edge;
accepting vocabulary alone does not approve edges. Check existing links and pending
proposals before suggesting duplicates.

Capture bodies live in separate UTF-8 Markdown files at `notes/<stable-id>.md`.
The `.ontfs.ttl` graph stores relative `contentFile` references, titles, source
metadata, original capture checksums, vocabularies, links and proposal history.
`show`, `recall`, `export` and the browser read those files. Manual Markdown edits
are visible on the next query or browser refresh. Checksums record the original
captured text, not subsequent manual edits.

Run `migrate` explicitly on an older KB to upgrade to schema 3 (`urn:mymem:`).
It backs up the graph and converts legacy URI terms and proposal endpoints, while
preserving UUID suffixes and existing Markdown filenames/bytes. Old external IDs
need updating. Unknown versions and namespace collisions fail.
For an RDF-only KB, it writes each body verbatim before
atomically replacing RDF bodies with file references. Conflicting files cause an
error; links are preserved under the prefix mapping. Repeating migration is safe. An interrupted
write can leave unreferenced Markdown files; retry migration to finish. Legacy
namespace KBs require migration before other commands.

Back up `.ontfs.ttl` and `notes/` together. ONTFS uses `.ontfs.ttl.lock` during
writes. No secondary index is required. The JSON config only remembers the path.
Never place a private KB inside a plugin bundle or commit its data by accident.

## Portable ZIP archives

`export ARCHIVE.zip` exports the complete KB, including all current Markdown bytes,
RDF metadata, unrelated triples, accepted edges, vocabulary and all proposal/review
history. It writes a version-1 `manifest.json` with file sizes and SHA-256 hashes,
`.ontfs.ttl` and valid `notes/*.md` (including orphan notes). No-argument JSON export
has been removed. An existing ZIP is never overwritten. Export outside the KB.
Config, locks, historical backups and runtime code are not restoration inputs.
Only schema-3 KBs are supported; run authorized migration first for older schemas.

`import ARCHIVE.zip` returns a JSON preview containing `incoming`, `existing`,
`duplicateCandidates`, `conflicts`, `reviewToken` and a `review` template. Full
content and provenance are provided so an agent can review semantic duplication
beyond lexical candidates. No data is written by preview. ZIP paths/inventory,
hashes, schema and referenced UTF-8 files are validated before apply. Limits:
10,000 entries, 64 MiB per member, 256 MiB total expanded and 256 MiB ZIP bytes.

After semantic review, showing duplicates to the user and receiving approval,
save a review file based on the template, for example:

```json
{
  "reviewToken": "TOKEN_FROM_PREVIEW",
  "reviewer": "actual user approval in this session",
  "semanticDuplicates": [
    {"incoming": "INCOMING_ID", "existing": "EXISTING_ID", "reason": "Same claim expressed in different words"}
  ],
  "semanticReviewCompleted": true,
  "decision": "keep-separate",
  "userApproved": true
}
```

Use `semanticDuplicates: []` only after completing the review and finding none.
Apply with `scripts/kb import ARCHIVE.zip --apply --review /tmp/review.json`.
Existing-ID or note conflicts fail rather than overwrite; accepted duplicate
captures retain distinct IDs and provenance. No automatic semantic detector or
node coalescing is claimed. The review is a cooperative agent/user record, not
proof of reviewer identity or review completeness. Changed target data, target
path or archive bytes invalidate approval. Repeat import adds no triples.
`--kb /new/path` restores a new KB without changing the shared configuration;
`init /new/path` can select it later. Note publication precedes the atomic graph
commit; failed writes may leave orphan notes. Retry from a fresh preview/review.
