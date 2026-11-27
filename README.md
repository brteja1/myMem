# myMem

myMem is a portable AI skill for capturing research, recalling it with provenance,
and exploring an evolving knowledge graph. Codex, Claude Code, Gemini CLI and
other agents share Markdown notes and an ONTFS RDF metadata graph.

## Capabilities and commands

Invoke the skill as `$mymem` and describe what you want to save, recall or explore.
It can capture selected discussions, files and fetched sources; search notes with
source references; suggest connections; propose new types and relations for your
approval; export the graph; and open a local read-only graph viewer.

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
scripts/kb export
scripts/kb serve --port 8765
scripts/kb migrate
```

Recall uses deterministic lexical search and exact type/relation filters. Link
suggestions and vocabulary additions remain pending until explicitly approved.
The viewer runs at `http://127.0.0.1:8765`. See the [skill instructions](skills/mymem/SKILL.md)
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
