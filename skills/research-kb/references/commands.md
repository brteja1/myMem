# Commands

Run the skill's `scripts/kb` (or the repository's `scripts/kb`). Global options
`--kb PATH` and `--config PATH` precede the subcommand. `MYKB_CONFIG` changes the
default config file; otherwise it is `~/.config/mykb/config.json`.

```sh
scripts/kb init /path/chosen/by/user
scripts/kb capture --title 'Atomic graph writes' --source 'session:2026-11-25' --locator 'selected discussion' --type best-practice --file /tmp/excerpt.txt
scripts/kb recall 'atomic graph' --type best-practice --limit 10
scripts/kb recall '' --relation depends-on
scripts/kb show urn:research-kb:node/UUID
scripts/kb vocabulary type
scripts/kb vocabulary relation
scripts/kb proposals
scripts/kb propose-vocabulary type experiment --description 'Experimental setup, observations and limitations' --parent note --node urn:research-kb:node/UUID
scripts/kb propose-vocabulary relation tests --description 'Source experiment tests target claim'
scripts/kb propose-link SOURCE_ID supports TARGET_ID --reason 'Specific evidence supporting the target'
scripts/kb decide PROPOSAL_ID accept --reviewer 'user approval in this session'
scripts/kb decide PROPOSAL_ID reject --reviewer 'user decision in this session'
scripts/kb export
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

Back up the chosen KB's `.ontfs.ttl` (canonical content, vocabularies, links and
proposal history). ONTFS uses `.ontfs.ttl.lock` during writes. No secondary index
is required. The JSON config only remembers the path. Never place a private KB
inside a plugin bundle or commit its data by accident.
