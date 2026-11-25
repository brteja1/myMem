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
mykb/server.py and web/* R7; scripts/* R8/R9; skills/research-kb and adapter docs R8;
tests/* R10 and checks for R1-R7; .gitmodules/dependency-lock.json R9.
