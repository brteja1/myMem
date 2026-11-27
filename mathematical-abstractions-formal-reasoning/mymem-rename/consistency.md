# ARG-001: compatibility review

R8 names the discoverable skill mymem. R1/R6 retain shared location configuration
and capture identity. Discovery labels and persisted identifiers are independent:
updating directory/frontmatter/adapter references does not change CLI storage
resolution or RDF predicates. Inspect diffs and test the new installed launcher
against the existing configured KB. This is documentary reasoning, not a proof.

# ARG-002: namespace and file compatibility

R2/R6/R8 now explicitly permit prefix changes. Finite triple conversion preserves
suffixes and edge direction. Reject existing destination URI terms to avoid merging
identities. Proposal references require separate literal conversion; source/reason
text is intentionally preserved. Existing contentFile references are authoritative,
so old filename hashes need no renaming. Backup precedes graph mutation; atomic
ONTFS publication retains old graph on failure. Tests inspect these finite cases;
this is review reasoning, not an isomorphism proof.
