# myMem

myMem is a portable AI skill for capturing research, recalling it with provenance,
and exploring an evolving knowledge graph. Codex, Claude Code, Gemini CLI and
other agents share Markdown notes and an ONTFS RDF metadata graph.

## Capabilities and commands

Invoke the skill as `$mymem` and describe what you want to save, recall or explore.
It can capture selected discussions, files and fetched sources; search notes with
source references; suggest connections; propose new types and relations for your
approval; export and import complete ZIP archives with duplicate review; and open
a local read-only 3D graph explorer with search. The Theme selector switches
between a shaded warm light theme and a soft charcoal dark theme, remembering
your choice. Inter interface text and Source Serif 4 reading text are bundled
for offline use.

The skill uses the following CLI commands. Run them from this checkout or use the
installed skill's absolute `scripts/kb` path.

```sh
scripts/kb init /your/chosen/mymem
scripts/kb capture --title 'Graph storage' --source /path/note.md --type concept --file /path/note.md
scripts/kb recall 'graph storage' --type concept --limit 10
scripts/kb show urn:mymem:node/UUID
scripts/kb vocabulary type
scripts/kb vocabulary relation
scripts/kb propose-link SOURCE_ID supports TARGET_ID --reason 'Evidence connecting these notes'
scripts/kb propose-vocabulary type experiment --description 'Experimental observations' --parent note
scripts/kb proposals
scripts/kb decide PROPOSAL_ID accept --reviewer 'user approval in this session'
scripts/kb export /path/mymem-backup.zip
scripts/kb --kb /path/destination import /path/mymem-backup.zip
# After reviewing duplicates and approving the import:
scripts/kb --kb /path/destination import /path/mymem-backup.zip --apply --review /path/review.json
scripts/kb serve --port 8765
scripts/kb migrate
```

Recall uses deterministic lexical search and exact type/relation filters. Link
suggestions and vocabulary additions remain pending until explicitly approved.
ZIP exports contain the full RDF graph, Markdown notes and a checksum manifest.
Import previews show content for semantic duplicate review before approval;
approved imports preserve distinct note IDs and provenance. The skill guides
review and prepares the required review file.

The viewer runs at `http://127.0.0.1:8765`. Drag to orbit, Shift + drag to pan,
scroll to zoom, or use the camera buttons and arrow keys. Search by text, type
and relation; select a node or result to focus its connections and read its source.
All rendering stays local and works offline. See the [skill instructions](skills/mymem/SKILL.md)
and [command reference](skills/mymem/references/commands.md) for full usage.

## Ontology

The RDF vocabulary uses `urn:mymem:` identifiers and starts with concept,
best-practice, note, meeting, research-finding and question types. Types and directed
relations can grow through reviewed proposals, including descriptions and parents.
Accepted edges, pending suggestions and review history remain distinct.

Capture text lives in `notes/*.md`; the graph stores file references, provenance,
types and relationships. Recall and the viewer read the current Markdown files.
Back up the notes and graph together. Use `migrate` to upgrade older KBs to schema 3.

## ONTFS dependency

[ONTFS](https://github.com/brteja1/ONTFS) provides RDF persistence and locked graph
transactions. It is included as the pinned `deps/ONTFS` Git submodule; its revision
is recorded in [dependency-lock.json](dependency-lock.json). The runtime requires
Python 3.10+ and rdflib 7+. Standalone skill installations bundle the ONTFS runtime.

```sh
git submodule update --init --recursive
python3 scripts/bootstrap.py --check
```
