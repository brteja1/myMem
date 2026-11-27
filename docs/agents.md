# Agent adapters

One skill and CLI define behavior for every host. Native manifests are
`.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and
`gemini-extension.json`. Claude/Gemini scan `skills/`; Codex's manifest explicitly
points there. The standalone installer is available when a marketplace is not
configured. No host settings are edited automatically.

Examples after installing the skill:

- “Save the part of this discussion about atomic writes to my research KB.”
- “Capture these PDF findings as research-finding and suggest connections.”
- “What does my KB say about causal graphs? Include original sources.”
- “This experiment doesn't fit the types. Suggest a new type and definition.”
- “Show the knowledge graph and filter by supports relations.”

The CLI has no access to any host's hidden history. The agent must extract the
requested visible context and use its tools to fetch or convert other sources.
The runtime is identical across hosts; conversational behavior still depends on
the host loading and following the skill. No live model sessions were used as
compatibility tests. Manifest validation and standalone execution are narrower
checks and do not establish all versions of all agents work.

Packaging references checked 2026-11-25:
[Claude plugin manifest](https://code.claude.com/docs/en/plugins/manifest-reference),
[Gemini extension reference](https://geminicli.com/docs/extensions/reference/).
Codex manifest shape was checked against installed curated plugin manifests and
local CLI help; direct Agent Skills installation avoids marketplace assumptions.
