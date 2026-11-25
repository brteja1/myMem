For research capture and recall, load the bundled research-kb skill in
`skills/research-kb/SKILL.md`. Execute its scripts/kb using its absolute installed
path, rather than assuming the user's working directory is the plugin root.
Use the same ONTFS KB and config across agents. Ask for storage location on first
use; do not automatically capture an entire conversation. Read AGENTS.md for
changes to this repository.
