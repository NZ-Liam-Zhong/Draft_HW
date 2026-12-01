# cmp6_sum.py: tape->stick comparison. old (deployed b55b3531) vs new (proto_tape 5e041afc) per scene, l4h + l4f f1z/cmp6.
# Same score() as f1j/cmp2_sum.py; plus the new export's tape_sticks count and stick names.
import json, subprocess
VM = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/vm.sh"
REMOTE = r'''cd ~/rss/fixes/f1z/cmp6 2>/dev/null || exit 0; for d in */; do s=${d%/}; [ -e $s/done ] || continue; python3 - $s <<'PY'
import json, sys
s = sys.argv[1]
def last(p):
    try: return json.loads(open(p).read().strip().splitlines()[-1])
    except Exception: return {}
try: m = json.load(open(f"{s}/new/staged/isaac/manifest.json"))
except Exception: m = {}
st = [d.get("name") for d in m.get("mechanisms", []) if d.get("type") == "stick" and (d.get("params") or {}).get("peel_law")]
print(json.dumps({"sid": s, "old": last(f"{s}/old.out"), "new": last(f"{s}/new.out"), "tape_sticks": (m.get("counts") or {}).get("tape_sticks"), "sticks": st}))
PY
done'''
def load(s):
    l1 = s.get("level1") or {}; ms = s.get("measure_start") or {}; rx = s.get("reexport") or {}
    return {"l1": l1.get("pass"), "checks": l1.get("checks"), "stable": l1.get("stable"), "start_ok": ms.get("start_agreement"),
            "start_stable": ms.get("stable"), "gates": {k: rx.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok")}, "fail": l1.get("failing")}
def score(x):
    a, b = map(int, (x["checks"] or "0/1").split("/")); return (bool(x["l1"]), a / max(b, 1), bool(x["stable"]), bool(x["start_ok"]), bool(x["start_stable"]))
cnt = {}
for vm in ("l4h", "l4f"):
    out = subprocess.run([VM, vm, REMOTE], capture_output=True, text=True, timeout=300).stdout
    for ln in out.splitlines():
        try: r = json.loads(ln)
        except Exception: continue
        o, n = load(r["old"]), load(r["new"])
        v = "same" if score(o) == score(n) and o["gates"] == n["gates"] else ("BETTER" if score(n) > score(o) else ("WORSE" if score(n) < score(o) else "gates differ"))
        cnt[v] = cnt.get(v, 0) + 1
        print(r["sid"][:58].ljust(58), vm, v.ljust(12), "sticks", r["tape_sticks"], r["sticks"], "| old", o["l1"], o["checks"], o["stable"], o["gates"], "| new", n["l1"], n["checks"], n["stable"], n["gates"], n["fail"] or "")
print(cnt, "done", sum(cnt.values()), "of 24")
