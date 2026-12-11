# Mapping and implementation plan

Reviewed before implementation by the implementing agent, 2026-11-25.
No independent reviewer or universal proof is claimed.

1. R9: pin ONTFS, prepare bootstrap and tracked source snapshot; verify revision.
2. R1/R2/R4/R5/R6: implement Markdown content plus RDF metadata store and CLI,
   retryable legacy migration, then persistence and lifecycle tests.
3. R3: deterministic lexical recall with filters; exercise ties and empty results.
4. R7: loopback HTTP projection and graph viewer with Markdown-backed details
   and source endpoint; verify HTTP, JS behavior, and live Chrome rendering/filtering.
5. R8: portable skill plus adapter installation; validate skill metadata.
6. R10: run full tests, reverse traceability review and executable assurance gate.
Dependencies: 2 needs 1; 3/4/5 need 2; 6 needs all preceding tasks.

RDFGraph (urn:csabs:concept/RDFGraph): finite rdflib triples with RDF term
identity; capture inserts triples, accepted links add membership, pending links
are reified and do not entail asserted links. No inference/isomorphism proof.
RankedRetrieval (urn:csabs:concept/RankedRetrieval): candidate capture IDs, exact
integer lexical scores, descending score then ascending URI, top-k prefix.
Candidate selection is separate. No semantic quality guarantee.

Reverse mapping: mykb/store.py implements R1-R6; mykb/cli.py R1-R5/R8;
mykb/server.py and web/* R7; scripts/* R8/R9; skills/mymem and adapter docs R8;
tests/* R10 and checks for R1-R7; .gitmodules/dependency-lock.json R9.


## Skill rename to mymem (2026-11-27)

1. R8/O3: rename skill directory, frontmatter, manifests, adapters and installer;
   validate metadata, native manifests and standalone execution.
2. R1/R2/R6/O1: retain Python module, config path, MYKB_CONFIG, RDF namespace and
   capture files; verify installed recall uses the same configured KB.
3. R7/O2: align viewer and CLI display name; rerun existing browser checks.
4. R10/O1-O3: update mapped paths and review records, then impact, rerun all
   declared checks and check admission. Dependencies: 2/3 follow 1; 4 follows all.

No storage migration, data recapture or ONTFS source change is required.


## Namespace upgrade (2026-11-27; supersedes namespace preservation above)

1. R2/R6/R8, O1/O3: schema 3 and urn:mymem: for new stores; explicit locked
   migration from research-kb schemas 1/2 with pre-change graph backup, collision
   rejection, URI-term/proposal-reference conversion and unchanged content files.
2. R5/R10, O1: check accepted edges, pending type references, provenance, exact
   note bytes, backup failure, repeat migration, conflicts and unsupported versions.
3. R8, O3: update portable instructions, refresh shared installation and explicitly
   migrate configured KB; compare content/metadata/history and retain backup.
4. O1-O3: update review and indexed reasoning; impact then all declared assurance
   checks and admission. Step 3 depends on 1/2; final evidence follows all edits.

Existing RDFGraph mapping covers term conversion as finite triple reconstruction;
no semantic inference or new mathematics is claimed. Injectivity is checked by
rejecting destinations already present. Existing ONTFS source/pin remain unchanged.

## Local reasoning notes (2026-11-27)

R8/O1-O3: retain reasoning notes locally, ignore and untrack their directory,
remove their ledger dependencies and make local index consultation conditional.
Retire artifact IDs A36-A42 without renumbering remaining artifacts or requirements.
Use spec-driven-development and its verification maintenance workflow: impact,
rerun affected checks, then check admission before committing and pushing.
No runtime or mathematical mapping changes.

## README scope (2026-11-27)

R8/O3: keep README to summary, capabilities and skill commands, ontology and ONTFS
dependency. Existing skill and command references retain detailed usage. Follow
spec-driven-development verification maintenance; refresh affected O1-O3 checks.
No runtime, requirement or mathematical mapping changes.

## Portable archive and reviewed import (2026-11-27)

Plan reviewed before coding by implementing agent; user requests ZIP restoration
and semantic duplicate visibility. R11/O1/O3; R2/R5/R6/R8 compatibility.
1. Add mykb/archive.py: validated manifest/graph/Markdown snapshots, portable ZIP
   publication and import preview. Keep internal store.export projection for web callers; CLI export becomes ZIP-only per user clarification.
2. Add CLI ZIP destination and import preview/apply with review file. Bind review
   token to archive bytes, target path, graph and all note bytes. Preflight every
   conflict under ONTFS lock, publish missing notes before graph; reuse identical
   files/subjects, refuse different subject definitions, preserve unrelated data.
3. Update mymem workflow: compare complete content for semantic duplication,
   present findings/reasons to user and record approval; keep duplicate IDs distinct
   if approved. No embeddings or automatic semantic-equivalence claim.
4. Add roundtrip, merge/review, stale-review, collision, corrupt/unsafe archive,
   retry and standalone CLI regressions; map R11 to existing finite RDFGraph
   mapping (triple preservation/union) and O1 behavior, O3 packaging.
5. Same-agent conformance/reverse-traceability review, impact, all affected checks
   through assurance runner, then check admission. Steps 2/3 follow 1, 4 follows
   1/2; 5 follows final artifact edits. Source/pin of ONTFS unchanged.

No new mathematical result is needed: archive integrity and semantic-review
obligations are software contracts, not catalog theorems. The existing RDFGraph
mapping covers exact triple identity and membership; lexical cues retain the
RankedRetrieval mapping and do not establish semantic equivalence.

R11 RDFGraph operation mapping: `RDFGraph-insert`/`RDFGraph-contains` map to
rdflib add and independent source triple preservation; `RDFGraph-isomorphic`
maps to rdflib.compare.isomorphic on roundtrips and rooted shared resource
definitions. Scoped archive blank nodes prevent cross-graph aliasing. Exact
IRIs/literals stay fixed; tests are finite evidence and do not prove rdflib.
Reverse mapping: mykb/archive.py implements R11; tests/test_archive.py verifies
R11 and compatibility; CLI/skill/commands expose the reviewed workflow.

R8/R11 README delivery: retain the concise overview and show ZIP preview for an
explicit destination plus reviewed apply. Use spec-driven-development verification
maintenance, refresh affected O1-O3 checks, then commit and push the archive work.

## 3D knowledge explorer (2026-11-28)

Plan reviewed before implementation by implementing agent. R7/O2 extends the
existing viewer while preserving R3 filtering, R6 accepted-edge semantics and
R8 offline packaging. Apply spec-driven-development and verification maintenance;
finish with implementation-conformance assurance review.
1. Replace concentric rings with deterministic XYZ positions, perspective
   projection, depth ordering and pointer/keyboard orbit, pan and zoom. Keep SVG
   rendering local, with no external graphics dependency or WebGL prerequisite.
2. Add a dark explorer shell, type legend, view controls, selection/neighborhood
   emphasis and camera focus from graph or keyboard-accessible capture results.
   Preserve server-side text/type/relation filters, details, source and proposals.
3. Extend DOM and real Chrome checks for depth, camera input, selection, directed
   and self edges, race handling, empty/reset states and narrow screens.
4. Update R7, review and ledger scopes; run impact, all declared checks through
   the assurance runner and final admission. No ONTFS or stored research edits.
Dependencies: 2 follows 1; 3 follows 1/2; final evidence follows all tracked edits.
The existing RDFGraph mapping covers nodes and asserted directed edges. Camera
coordinates are presentation state, not graph data or a mathematical claim.

## Viewer themes (2026-11-28)

R7/O2, R8 packaging: reviewed implementation plan before changes.
1. Bundle Inter and Source Serif 4 Latin fonts with OFL licenses, inspired by
   the reference site's observed pairing. Serve through explicit local routes.
2. Add a labeled light/dark switch; remember explicit preference in localStorage,
   otherwise follow system appearance. Storage failures must not block the graph.
3. Use flat white/charcoal surfaces and shared CSS variables for UI and SVG
   strokes, labels and selection. Theme changes preserve graph/camera/filter state.
4. Verify switching, reload persistence, system default and storage failure;
   inspect desktop/mobile screenshots in both themes. Update spec/review/ledger,
   refresh all checks and install the skill. Steps 2/3 depend on 1; 4 follows all.
No research or ONTFS changes; no new mathematical claims or catalog mappings.

### Softer palette refinement (2026-11-28)

R7/O2: user finds pure white too bright. Before editing, reviewed a small
appearance-only increment: replace light surfaces with warm shaded neutrals,
use soft charcoal and subdued text for dark, and label the selector Light/Dark.
Keep the stored light/dark values. Update existing browser color expectations,
review desktop/mobile screenshots and refresh all ten required checks because
the dependency graph is incomplete. No new behavior tests or math mappings.


## README prompt examples (2026-11-28)

R8/O3, with R1-R7/R11 workflow compatibility: replace the README CLI capability
examples with standalone prompts users can give an AI agent. Cover storage
selection, capture, recall, vocabulary, proposal review/approval, archives,
exploration and migration; retain CLI reference and dependency setup commands.
Reviewed before editing: each prompt maps to an existing skill workflow; source
access depends on agent tools, and import/proposal approval stays explicit.
Use spec-driven-development verification maintenance and scoped same-agent
implementation-conformance review. Preserve requirement/obligation IDs and
existing mathematical mappings; no runtime behavior or new mathematics.
After final documentation/review/ledger edits, run impact, refresh all ten checks
conservatively through assurance.py run, then check admission.

## Post-capture connection review (2026-11-28)

R5/O1 and R8/O3: reviewed before editing. Strengthen the portable skill's existing
relation review without changing the CLI, storage or approval semantics.
1. After each successful capture, read current relation vocabulary, inspect the
   new note and existing candidates, search alternate terms and assess meaning.
   Prefer supported precise predicates; report evidence, direction and uncertainty.
2. Suggest a new predicate only when existing definitions cannot express a useful
   connection; present definition, alternatives and example direction, leave its
   vocabulary proposal pending until approval, then propose its edge separately.
3. Align the command reference, README, R5 contract and ledger validation/review.
   Report no justified connections or incomplete review explicitly. Reassess local
   indexed evidence; existing finite lifecycle tests remain applicable.
4. Validate skill metadata and review the workflow against actual CLI operations;
   run impact, refresh all ten checks through the assurance runner, then check.
Dependencies: 2 follows 1; 3 follows 1/2; final evidence follows all edits.
Skills: skill-creator for the focused skill edit; spec-driven-development and its
verification-maintenance reference for assurance; implementation-conformance in
scoped assurance review mode. No new mathematical premise or runtime change.

## Makefile installation lifecycle (2026-11-28)

R8/O3: reviewed before implementation. Add `make install` (install or refresh)
and `make uninstall`, defaulting to `$(HOME)/.agents/skills` with `SKILLS_DIR`
and `PYTHON` overrides. Reuse scripts/install.py; add guarded removal of only
the named mymem installation, treating absence as success and refusing symbolic
links or unrecognized directories. Preserve external KB/config and sibling skills.
Map Makefile and lifecycle tests into the existing ledger. Test a temporary path
containing spaces, refresh, runnable installed CLI, repeat removal, unrelated
data preservation and refusal paths. Align README/spec/review/verification,
then impact and refresh required assurance checks before final admission.
Skills: spec-driven-development maintenance and scoped implementation-conformance
assurance review. Existing catalog mappings remain unchanged: filesystem packaging
has no new mathematical premise. Implementation follows this reviewed plan;
verification follows final source and documentation edits.

R8/R11, O1/O3 extension: `make uninstall EXPORT=ARCHIVE.zip` runs the existing
CLI export for the configured KB before deleting the bundle. Validate the target
and reject archive paths inside it before export. Test the archive contents and
confirm refusal or export failure leaves the installation intact, then refresh
the existing assurance checks. The same maintenance and review skills apply.


## Browser graph editing, 2026-12-11
R5/R6/R7, O1/O2; same-agent requirement and plan review before implementation.
Withdraw read-only guarantee for two explicit actions; retain approval, vocabulary,
inert content, loopback isolation, filtering, camera and archive preservation.
1. Atomic Store.add_edge records accepted proposal and directed RDF triple;
   Store.delete_node tombstones, removes approved incident edges, rejects pending
   references and records reviewer/time while preserving files and history.
2. Exact POST routes validate token/header/origin/JSON and bounded bodies.
3. Selected capture panel supplies labeled target/relation/reason/reviewer inputs,
   edge submission and deletion confirmation; reload after success, inline errors.
4. Store, in-memory HTTP, DOM and Chrome scenarios cover writes and rejection;
   run impact, all existing assurance checks and final check; report gates.
Skills: mymem, spec-driven-development, implementation-conformance. Optional
observability off per user. RDFGraph insert/contains cover edge membership and
term identity; tombstone and incident removal are explicit software contracts,
not a catalog theorem (catalog RDFGraph has no delete operation). Trusted local
filesystem and ONTFS lock remain assumptions; finite tests are not proofs.
