# TEST-001: portable renamed skill

R8/O3: test_installed_skill_executes_outside_checkout uses mymem/scripts/kb,
executes recall/show outside the repository and verifies Markdown references.
Skill metadata validation checks folder/frontmatter agreement. Native manifest
validators exercise host packaging. Existing R1-R7 tests are retained because
config, storage and viewer compatibility must hold after refreshing runtime.

Run python3 -m unittest discover -s tests -v and node --check web/app.js via the
existing assurance behavior/javascript checks; run every declared check because
dependencyGraphComplete is false. Actual outputs are in ../../.assurance/;
../../ledger.json is the source of current admission status. No new law tests.

Installed validation: mymem SKILL.md passes quick_validate.py; its launcher recalls
the existing configured capture identically from /tmp. Shared config, ONTFS data
and Markdown file hashes match the pre-rename snapshot. The old shared skill path
is absent. Evidence refresh covers all ten declared checks before delivery.

# TEST-002: namespace migration

R2/R5/R6/R8/R10: test_namespace_upgrade_preserves_content_edges_and_review
checks schema-2 legacy terms to schema 3, backup bytes, failure/retry, exact note
bytes, proposal endpoints (including subsequent type acceptance), accepted links,
metadata/history, unrelated literals and idempotence.
test_namespace_upgrade_rejects_collisions_and_future_versions checks fail-closed
behavior with persisted graph preservation. Existing body migration tests remain.
All declared checks rerun through assurance.py; receipts determine admission.

Installed upgrade verified 2026-11-27: shared launcher from /tmp returns the
existing capture with urn:mymem: prefix; export comparison permits only mapped
identifier fields, note hashes and config bytes remain identical. Graph backup
bytes match original; second migration renames zero terms. Details and backup
location are in docs/verification.md. This is observed integration evidence,
separate from fixture tests and same-agent review.
