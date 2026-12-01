"""Count failed or blocked tool calls in an agent's JSON event log (Gemini stream-json, Claude stream-json, Codex --json).
Usage: python3 blocked_calls.py agent.jsonl  -> prints JSON {calls, blocked, examples}; exit 2 if any read was blocked.
"Blocked" = the harness refused the call (workspace, permission, policy, sandbox), not an ordinary command failure."""
import json, re, sys
# Only the harness's own deny messages count, looked for at the START of the error (a command that exits non-zero
# and prints a document mentioning "blocked" is an ordinary failure, not a block).
BLOCK = re.compile(r"not in workspace|outside the allowed workspace|haven't granted|has been denied|denied by policy|"
                   r"is ignored by|requires approval|tool \S+ is not available|was blocked|permission to use|"
                   r"operation not permitted by (the )?sandbox|sandbox denied|EACCES", re.I)
calls = blocked = 0; ex = []
for line in open(sys.argv[1], errors="replace"):
    try: e = json.loads(line)
    except Exception: continue
    items = []
    if e.get("type") == "tool_use": calls += 1
    if e.get("type") == "tool_result" and e.get("status") == "error": items.append(str(e.get("output") or e.get("error")))
    for c in (e.get("message") or {}).get("content", []) if isinstance(e.get("message"), dict) else []:
        if isinstance(c, dict) and c.get("type") == "tool_use": calls += 1
        if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("is_error"): items.append(str(c.get("content")))
    it = e.get("item") or {}
    if it.get("type") in ("command_execution", "file_change", "mcp_tool_call"): calls += 1
    if it.get("status") == "declined" or "sandbox" in str(it.get("aggregated_output", ""))[:300].lower(): items.append(str(it)[:300])
    for s in items:
        if s.startswith("<tool_use_error>Blocked: sleep") or "sudo" in s[:80]:
            continue  # Claude Code's own refusal of a long foreground sleep is not a harness block
        if re.match(r"\s*(Exit code \d+|exit status \d+)", s):
            continue  # the command ran and failed: its output is the program's, not the harness's
        if BLOCK.search(s[:300]): blocked += 1; ex.append(s[:200])
print(json.dumps({"calls": calls, "blocked": blocked, "examples": ex[:5]}))
sys.exit(2 if blocked else 0)
