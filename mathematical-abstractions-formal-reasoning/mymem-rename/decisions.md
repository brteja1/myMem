# DEC-001: rename discovery, preserve persistence

User selected mymem and authorized repository and installed skill updates.
Rename skills/research-kb to skills/mymem and plugin names; rename the installed
folder then refresh it using the installer. Retain mykb Python modules,
~/.config/mykb/config.json, MYKB_CONFIG, urn:research-kb IDs and the chosen KB path.
This avoids an unnecessary data/config migration. Old skill invocation is replaced
by $mymem. No duplicate old installed skill is retained. Validate through TEST-001.

User confirmed myMem for display and mymem for lowercase host identifiers.

# DEC-002: namespace upgrade

User explicitly selected urn:mymem: and installed-version upgrade on 2026-11-27.
Supersedes DEC-001 namespace/ID preservation; config and mykb module stay shared.
Use schema 3 and explicit migration, preserve suffixes and existing opaque content
paths rather than rename files. Convert all URI positions and proposal endpoint
literals; preserve unrelated literals. Back up graph before change, reject mixed
URI collisions and future versions. Refresh installed runtime then migrate the
configured KB with user-authorized filesystem permissions.
