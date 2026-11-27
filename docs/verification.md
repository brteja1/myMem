# Verification and delivery boundary

## Portable ZIP archives (2026-11-27)

R11/O1/O3: CLI ZIP export replaces JSON export; internal viewer projection stays.
Seven new archive tests extend behavior coverage to 23 scenarios: independent
source graph/byte roundtrip, accepted/rejected/pending history, blank-node
isomorphism and repeat imports; existing-KB exact/paraphrase review; stale
graph/note/archive/path and lock-race reviews; conflict refusal; unsafe/corrupt
ZIPs, missing referenced notes and bounds; graph failure/retry; portable installed
launcher and unchanged config. No external shared installation or personal KB
was modified for this feature. A temporary standalone installation is tested.

Checks are rerun through the assurance runner after final edits. Current
success or blockers are determined by fresh receipts and `assurance.py check
ledger.json`. The sandbox initially skipped the loopback test; the required
behavior runner is rerun with socket access. Same-agent review is recorded in
review.json; agent semantic review is a cooperative workflow, not a proven
semantic duplicate detector or identity-authenticated approval mechanism.


## Namespace upgrade, 2026-11-27

Schema 3 uses urn:mymem:. Explicit migrate converts legacy URI terms and proposal
references with a unique graph backup, unchanged Markdown bytes and retry support.
Sixteen behavior tests include namespace preservation, collision/future-version
rejection and backup failure. Current successful/blocked status is determined by
ledger.json and fresh .assurance receipts, not historical results below. Installed
runtime and configured KB verification was performed separately from fixture tests:
`~/.agents/skills/mymem` was refreshed; `/linuxdev/ai_research/localkb` upgraded
40 URI terms and retained its single capture. Export comparison allowed only
identifier prefix changes; note hashes and config bytes were unchanged. Repeated
migration renamed zero terms. Original graph backup:
`/linuxdev/ai_research/localkb/.ontfs.ttl.pre-mymem-741fb41cf2c4487a9b8eb00ca3a8bdcb.bak`.
Installed recall returns `urn:mymem:node/08dc8022-9bd1-468d-a7a6-83cc0b8299f0`.
Existing ONTFS source and dependency pin are preserved. Same-agent review only.

## myMem rename, 2026-11-27 (historical)

The display name is myMem; skill directory/frontmatter and plugin IDs use mymem.
Existing Python module/config paths and RDF identifiers are retained. The shared
installation is renamed to ~/.agents/skills/mymem. Current assurance status is
reported by `assurance.py check ledger.json`. The installed launcher recalls the
existing capture from /tmp, and config/KB file hashes are unchanged. Both source
and installed SKILL.md pass the skill validator. Historical sections below describe
their original revisions. Reasoning notes are now local-only and excluded from the release ledger.


## Markdown storage update, 2026-11-25

Capture bodies now live in individual `notes/*.md` files; ONTFS stores relative
references and metadata. The configured KB at `/linuxdev/ai_research/localkb` was
migrated: one capture verified against its original checksum, no RDF bodies left.
The standalone skill at `~/.agents/skills/research-kb` was refreshed as well.

All 14 Python scenarios pass, including real loopback HTTP. Added checks cover
exact Markdown bytes, manual edits in recall/export, missing files, path guards,
legacy migration preserving IDs/links/history, conflicting files, write failure,
idempotent migration, and updating the installed standalone runtime. JavaScript
syntax and DOM behavior checks pass. Headless Chrome verified Markdown edits in
search/details, the source link, graph filters, reset and mobile viewport width.

The report below describes the earlier RDF-only implementation and its assurance
receipts. The ledger is now maintained through the spec-driven-development workflow;
current per-check status is available via `assurance.py check ledger.json`.
Direct test results above are supplemented by fresh runner receipts when checks
succeed; missing or failed checks remain explicit blockers. ONTFS source was not edited by this update.

## Original implementation verification

2026-11-25, implementing agent review. Python 3.13.9 / rdflib 7.6.0,
Node 22.22.1; Chrome 158. Exact environment recorded in environment.json.

- R1/R2: first-run path/config, override, file/stdin capture, exact source text,
  locator, checksum, UTC date, durable reopening and idempotent init.
- R3: lexical ranking, stable ID tie break, top-k/zero/empty/no match, combined
  exact type and incident accepted-relation filtering.
- R4-R6: unknown type proposals and fallback, rejection/approval, dynamic types,
  directed future predicates, pending/asserted separation, preserved unrelated
  triples and concurrent process writes under ONTFS locking.
- R7: actual HTTP parser and live loopback API checks, no mutation endpoints,
  host/origin rejection, static paths and filtered JSON. Actual viewer JavaScript
  also checked with a DOM fixture and in headless Chrome: graph/arrow rendering,
  node details, literal hostile text, combined filters, empty/reset states and
  mobile viewport width. Desktop/mobile screenshots visually inspected and stored
  in .assurance/viewer-desktop.png and .assurance/viewer-mobile.png.
- R8: Claude/Gemini native manifest validators, skill metadata validation and
  standalone skill installation/execution outside the checkout.
- R9: real parent gitlink and ONTFS child checkout pinned at
  05f166cd3ba37f13984b2746ddbbe56de24d8113; 32 tracked source files hash-checked.
- R10: all 11 Python scenarios pass with elevated loopback permissions; no skip.
  JavaScript syntax/behavior and real-browser checks pass. Test docstrings map
  assertions to requirement IDs and RDFGraph / RankedRetrieval operations.

The original sandbox blocked parent Git writes and sockets. After user permission,
elevated execution initialized Git, cloned/registered the ONTFS submodule, and
passed the live checks. The original snapshot was preserved in
/tmp/mykb-ontfs-backup-xx_n1kd4/ONTFS. No personal KB or host settings were changed.

Checks found and fixed a vocabulary enumeration bug, corrected graph arrows and
the concurrency test, and exposed an actual browser Reset issue: the button's ID
shadowed form.reset. The reset action now clears the filters explicitly; the
browser regression checks the full graph returns. See review.json.

No live AI model sessions or every host/browser version were tested. Claude's
validator warns about absent author metadata and root CLAUDE.md not being loaded
as plugin context; the workflow is correctly shipped as a skill. Link/type
semantics depend on agent review; lexical retrieval has no relevance guarantee.
No independent stakeholder review, proof or security certification is claimed.

ledger.json uses the requested spec-driven assurance runner. All declared checks
have fresh successful evidence, including real HTTP, browser and parent gitlink.
To refresh after changes, run assurance.py impact, rerun affected checks through
assurance.py run, then assurance.py check. The catalog path is a development
dependency, not a runtime plugin dependency. Evidence is local and unauthenticated.

## Local reasoning notes (2026-11-27)

User requested removal of the reasoning directory from Git tracking. Local files
remain ignored. Artifact IDs A36-A42 are retired; R1-R10 and O1-O3 remain stable.
Fresh clones use tracked spec, plan, review and ledger without local notes.
This changes release inputs, so all ten declared checks require fresh runner
evidence; current admission is reported by assurance.py check ledger.json.

## README scope (2026-11-27)

README simplified to the requested summary, capabilities and commands, ontology
and ONTFS dependency. Command examples reviewed against the command reference.
The tracked README and review change invalidates O1-O3 evidence conservatively;
all ten declared checks must pass through the runner before delivery.

README archive usage now includes explicit-destination preview and approved
apply with a review file. This documentation delivery uses the existing
spec-driven-development maintenance workflow; O1-O3 receipts are refreshed
after final edits before commit and push.
