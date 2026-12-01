# Headless helpers on operator API keys

`helper.sh <name> <sonnet|opus|haiku> <key: 1|2> <prompt-file>` (live copy: laptop `~/Lambda2/autonomy/tools/helper.sh`)
runs a headless Claude Code helper on one of the operator's API keys instead of the interactive plan.

- The key is read at run time from the operator's local keys file (chmod 600, never committed) into this process's environment only; it is never printed.
- Report -> `$OUT_DIR/<name>.md`, log -> `<name>.log` (set `OUT_DIR`; default is a coordinator scratchpad path).
- The script prepends hard rules (dry mode only, no VM start/stop, no git, light local compute, no secrets, short final report).
- Routine jobs on sonnet/haiku; opus for hard fixes/root-cause/gates.
- VM agents (long-running, on VMs) are started with `../agentctl.sh start <vm> <name> <keyno>` instead.
