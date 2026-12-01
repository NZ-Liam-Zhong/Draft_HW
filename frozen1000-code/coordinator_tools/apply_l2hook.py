#!/usr/bin/env python3
"""Step 7 (pending l2op 'REQUEST: L2 template ready'): writes l1rs/orch.py.new with the L2 hook. Apply at a cycle boundary:
backup orch.py -> orch.py.bak_l2hook, touch STOP, wait for the PID to exit, mv orch.py.new orch.py, rm STOP, restart (STATE.md),
then start tools/l2_feeder.sh (setsid nohup). Hook: a GOAL VALID re-score row appends 'utc<TAB>sid<TAB>fid' to l1rs/l2_feed.tsv."""
from pathlib import Path
D = Path("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs")
s = (D / "orch.py").read_text()
a = '''            shim.F.write_row(m["row"]); landed.append(m["sid"]); fids.append(m["fid"])\n'''
b = a + '''            if m["row"][2] == "GOAL VALID":  # ops step 7: L1 VALID -> L2 pool job (tools/l2_feeder.sh reads this)
                with open(D / "l2_feed.tsv", "a") as f: f.write(f"{svc.utc(time.time())}\\t{m['sid']}\\t{m['fid']}\\n")\n'''
assert s.count(a) == 1 and "l2_feed.tsv" not in s
(D / "orch.py.new").write_text(s.replace(a, b)); compile((D / "orch.py.new").read_text(), "orch.py.new", "exec"); print("wrote orch.py.new")
