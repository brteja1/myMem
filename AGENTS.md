# Research KB development and use

For research capture/recall, read `skills/research-kb/SKILL.md` and use its CLI.
The same skill supports all agents; do not add agent-dependent storage formats.
For code changes, preserve docs/spec.md requirements and docs/plan.md mappings.
Run `python3 -m unittest discover -s tests -v` and `node --check web/app.js`.
Keep ONTFS source unchanged; use the pinned submodule. Do not store research data
in this plugin checkout unless the user explicitly chooses that location.
