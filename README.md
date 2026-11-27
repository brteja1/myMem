# myMem

A portable AI skill plugin for capturing research, recalling it with provenance,
and exploring an evolving knowledge graph. All agents share Markdown capture
files and one ONTFS RDF metadata graph.
The agent reviews semantic connections; the CLI supplies lexical candidates and
keeps suggested links and new types pending until the user approves them.

## Start

Python 3.10+ and rdflib 7 are required. From this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/kb init /your/chosen/mymem
.venv/bin/python scripts/kb capture --title 'Graph storage' --source /path/note.md --type concept --file /path/note.md
.venv/bin/python scripts/kb recall 'graph storage'
.venv/bin/python scripts/kb serve
```

Open `http://127.0.0.1:8765` for the local graph, search and source details.
The KB location is selected on first use, remembered in
`~/.config/mykb/config.json`, and shared across agents. Use `--kb PATH` or
`--config PATH` before the command for isolated projects. Captured text lives in
separate `notes/*.md` files. The KB's `.ontfs.ttl` stores file references, types,
relations, provenance and proposal history. Recall and the browser read the
Markdown files; details include an Open Markdown source link. Back up both together.

For an existing RDF-only KB, run `scripts/kb migrate` before capturing more content.
Migration preserves IDs, links and review history and is safe to repeat.

## Use with agents

The canonical [myMem skill](skills/mymem/SKILL.md) follows the portable
SKILL.md format. It handles selected session excerpts, files and sources fetched
with the host agent's tools. No agent account, API key or model SDK is required.

- **Claude Code plugin:** `claude --plugin-dir /absolute/path/to/mykb`.
- **Gemini CLI extension:** `gemini extensions link /absolute/path/to/mykb`.
- **Codex / other Agent Skills hosts:** install the self-contained skill into a
  host's configured skills directory. For example:
  `python3 scripts/install.py --destination /path/to/agent/skills`.
  For Codex a user installation can use `~/.agents/skills`; project discovery can
  use `<project>/.agents/skills`. Restart/reload the host after installation.
- **Any agent with a shell:** instruct it to read the skill's absolute SKILL.md
  path and use its `scripts/kb`. Host discovery is optional for this route.

The installer copies the runtime, ONTFS code and license alongside the skill, so
it works outside this checkout. Use `--update` to refresh an existing standalone
installation while preserving its ONTFS runtime. Point
its executable at a Python environment with the required rdflib dependency.
See [adapter details and validation limits](docs/agents.md).

## Ontology and review

Default types: concept, best-practice, note, meeting, research-finding, question.
Vocabulary is stored as RDF resources, not a hard-coded allowlist. Each capture
returns existing-node candidates and pending link suggestions. The skill directs
the agent to read candidates, search related concepts and suggest precise directed
relations. Lexical ranking alone does not establish semantic relationships.

An unknown type creates a proposal and temporarily classifies the capture as a
note. Approving it adds the new type and reclassifies that node. New types and
relations can have definitions and parents; old data remains valid. Accepted
edges, pending proposals and historical decisions remain distinguishable.
See [commands](skills/mymem/references/commands.md) for approval and extension.

## ONTFS dependency

[ONTFS](https://github.com/brteja1/ONTFS) is registered as the Git submodule
`deps/ONTFS`, pinned at `05f166cd3ba37f13984b2746ddbbe56de24d8113`.
The parent Git index and child checkout are verified against
[dependency-lock.json](dependency-lock.json).

```sh
git submodule update --init --recursive
python3 scripts/bootstrap.py --check
```

The bootstrap can register the pinned submodule in a new parent repository.
It never deletes an existing dependency snapshot or local modifications.

## Development

[Contract](docs/spec.md), [mapping and plan](docs/plan.md),
[assurance ledger](ledger.json), [verification report](docs/verification.md).

```sh
python3 -m unittest discover -s tests -v
node --check web/app.js
node tests/test_viewer.cjs
# Optional real-browser check: Chrome and websocket-client required
python3 tests/browser_check.py
```

Recall is deterministic lexical search, with exact type and incident-relation
filters. It does not provide semantic embeddings or inferred hierarchy search.
The viewer is read-only and loopback-only. The current implementation loads the
RDF graph in memory and is intended for personal research collections.

The display name is **myMem**; invoke the skill as `$mymem`. The earlier
`research-kb` skill has been renamed. Existing `~/.config/mykb/config.json`,
`MYKB_CONFIG` and KB contents remain shared. Schema 3 uses `urn:mymem:` identifiers.
Run `scripts/kb migrate` explicitly on an older KB to upgrade `urn:research-kb:`
terms and proposal references. It creates a `.ontfs.ttl.pre-mymem-*.bak` backup,
preserves UUID suffixes and Markdown files, and is safe to repeat. Update old IDs
in external bookmarks/scripts. New commands reject legacy namespaces with migration
instructions; unknown schemas and mixed identifier collisions fail explicitly.
