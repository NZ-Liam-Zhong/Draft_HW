import json
from pathlib import Path
M = Path.home() / "rss/m34"
st = json.loads((M / "orch2_state.json").read_text())
ids = [s for s, S in st["s"].items() if "prestale" in S]
done = {s: st["s"][s].get("final") for s in ids if st["s"][s].get("final")}
print(json.dumps({"n": len(ids), "done": len(done), "finals": done}))
