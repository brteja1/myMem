# Mapping and implementation plan

Reviewed before implementation by the implementing agent, 2026-11-25.
No independent reviewer or universal proof is claimed.

1. R9: pin ONTFS, prepare bootstrap and tracked source snapshot; verify revision.
2. R1/R2/R4/R5/R6: implement Markdown content plus RDF metadata store and CLI,
   retryable legacy migration, then persistence and lifecycle tests.
3. R3: deterministic lexical recall with filters; exercise ties and empty results.
4. R7: read-only HTTP projection and graph viewer with Markdown-backed details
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
