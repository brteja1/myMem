# myMem development and use

For research capture/recall, read `skills/mymem/SKILL.md` and use its CLI.
The same skill supports all agents; do not add agent-dependent storage formats.

For every repository update, read and follow the spec-driven-development skill:
`/linuxdev/github/mathematical-abstractions/ai/skills/spec-driven-development/SKILL.md`.
Use its verification maintenance workflow and the existing `ledger.json`; keep
work proportional to the requested change and preserve stable requirement and
obligation IDs. Keep `docs/spec.md`, `docs/plan.md`, the ledger, review records
and verification documentation consistent with the change.
Run assurance impact before and after changes, rerun affected checks through
`/linuxdev/github/mathematical-abstractions/scripts/assurance.py run`, then run
its `check` command. Do not claim completion with stale evidence. Report missing,
failed or blocked checks explicitly; never hand-edit receipts to imply success.
If the skill or runner is unavailable, report the missing dependency.

For code changes, preserve docs/spec.md requirements and docs/plan.md mappings.
Run `python3 -m unittest discover -s tests -v` and `node --check web/app.js`.
Keep ONTFS source unchanged; use the pinned submodule. Do not store research data
in this plugin checkout unless the user explicitly chooses that location.

Local reasoning notes in `mathematical-abstractions-formal-reasoning/` are ignored
and are not required by a fresh clone. When present, read PROJECT_MEMORY.md and
the affected task index before modifications and reassess indexed evidence.
Record relevant skill selection and verification in the tracked docs and ledger.
