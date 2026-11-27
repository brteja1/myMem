# Project reasoning navigation

Read this note and the affected task index before modifications; follow the
skill routing in AGENTS.md. Existing spec, plan and ledger remain authoritative.

- [mymem rename](mymem-rename/README.md): R1/R6/R8, O1-O3. Changes skill discovery
  name to mymem while preserving configuration and stored identifiers.
- Active choice DEC-002 supersedes DEC-001 for RDF IDs: schema 3 uses urn:mymem:.
  Keep mykb runtime/config; explicit backed-up migration preserves suffixes, files
  and history. Read mymem-rename index, ARG-002 and TEST-002 before maintenance.
- Evidence: ledger.json and .assurance/ receipts; check current admission before
  relying on old evidence. Skill or runner changes require a new impact check.
