# myMem

myMem is a portable AI skill for capturing research, recalling it with provenance,
and exploring an evolving knowledge graph. Codex, Claude Code, Gemini CLI and
other agents share Markdown notes and an ONTFS RDF metadata graph.

## Install or uninstall the standalone skill

From the repository root, run the following with GNU Make and Python 3.10+.

```sh
git submodule update --init --recursive
make install
```

`make install` installs or refreshes `~/.agents/skills/mymem`. Run
`make uninstall` to remove the skill bundle. Keep your knowledge base outside
that directory so it survives removal. To choose a different skills directory,
pass the same `SKILLS_DIR` to both targets, for example
`make install SKILLS_DIR="$HOME/.claude/skills"`. Use `PYTHON` to select a Python
executable. Marketplace installations are managed by their host.

To back up the configured knowledge base before removing the skill, run
`make uninstall EXPORT="$HOME/mymem-backup.zip"`. Use a new ZIP path outside
the skill and KB directories. If export fails, the skill stays installed.
Set `MYKB_CONFIG` if you use a custom configuration file.

## What you can ask myMem

Invoke the skill as `$mymem` and describe what you want to save, recall or explore.
It can capture selected discussions, files and fetched sources; search notes with
source references; suggest connections; propose new types and relations for your
approval; export and import complete ZIP archives with duplicate review; and open
a local editable 3D graph explorer with search. The Theme selector switches
between a shaded warm light theme and a soft charcoal dark theme, remembering
your choice. Inter interface text and Source Serif 4 reading text are bundled
for offline use.

Here are example prompts you can give your AI agent. Replace the example paths,
titles and topics with your own. Each prompt is a separate request.

| What you want to do | Example prompt |
| --- | --- |
| Choose where to keep your KB | `$mymem Set up my knowledge base at /your/chosen/mymem and remember that location.` |
| Save part of a conversation | `$mymem Save the decisions and rationale from our discussion about graph storage, including open questions.` |
| Capture a file | `$mymem Save /path/note.md as a concept titled "Graph storage", keeping the file path as its source.` |
| Capture a web source | `$mymem Read https://example.com/article and save its key findings with the URL and section references. Separate quotations from your interpretation.` |
| Recall prior research | `$mymem What have I saved about graph storage? Show up to ten concept notes with their original sources.` |
| Read a specific note | `$mymem Show the full "Graph storage" note and its provenance. If several notes match, list them first.` |
| Inspect the vocabulary | `$mymem List the types and relations currently available in my knowledge base.` |
| Connect notes | `$mymem Review my graph storage notes and suggest directed connections. Explain the evidence for each and leave proposals pending for my review.` |
| Extend the vocabulary | `$mymem Propose an "experiment" type for experimental observations, with "note" as its parent. Show the definition and existing alternatives for my review.` |
| Review proposals | `$mymem Show pending proposals with their IDs and reasons so I can decide which to accept or reject.` |
| Approve a reviewed proposal | `$mymem Accept proposal PROPOSAL_ID that we just reviewed, recording my approval in this session.` |
| Back up the KB | `$mymem Export my knowledge base and Markdown notes to /path/mymem-backup.zip.` |
| Preview an import | `$mymem Preview importing /path/mymem-backup.zip into /path/destination. Compare incoming and existing notes for semantic duplicates, show the findings, and wait for my approval before applying.` |
| Apply a reviewed import | `$mymem I approve the import we just reviewed into /path/destination. Apply it, keeping duplicate notes as separate entries with their provenance.` |
| Explore the graph | `$mymem Open the local knowledge graph explorer and give me its URL.` |
| Upgrade an older KB | `$mymem Upgrade my configured legacy knowledge base to the current schema, creating a graph backup and preserving my Markdown notes and review history.` |

The agent uses the skill's CLI to carry out these requests. Source capture depends
on the agent's available retrieval tools and visible conversation history.

After each capture, the skill reviews new notes for connections to existing notes,
using current predicates and searching beyond word overlap. It explains suggested
links or reports no justified matches. When a new predicate would help, it proposes
a definition and waits for your approval before adding it; links need approval too.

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
Back up the notes and graph together. Ask the skill to upgrade older KBs to schema 3.

## ONTFS dependency

[ONTFS](https://github.com/brteja1/ONTFS) provides RDF persistence and locked graph
transactions. It is included as the pinned `deps/ONTFS` Git submodule; its revision
is recorded in [dependency-lock.json](dependency-lock.json). The runtime requires
Python 3.10+ and rdflib 7+. Standalone skill installations bundle the ONTFS runtime.

```sh
git submodule update --init --recursive
python3 scripts/bootstrap.py --check
```

Select a capture to add a directed edge (choose an existing relation, target,
reason and reviewer) or delete the node after confirmation. Deletion removes it
and its connections from the active graph; Markdown and audit history are kept.
Clear filters to make other captures available as edge targets.
