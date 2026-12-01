# cmp4_sum.py: base l4g f1j/cmp2/<sid>/new2.out (deployed screw exporter 01271686) vs l4h f1z/cmp4/<sid>/new4.out (clamp bc00902d)
# Same score() as l4g f1j/cmp2_sum.py. Usage: python3 cmp4_sum.py
import json, subprocess, sys
VM = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/vm.sh"
def pull(vm, pat):
    cmd = f"cd ~/rss/fixes; for f in {pat}; do s=$(basename $(dirname $f)); d=0; [ -e $(dirname $f)/done ] && d=1; echo \"$s\t$d\t$(tail -n1 $f)\"; done"
    out = subprocess.run([VM, vm, cmd], capture_output=True, text=True, timeout=120).stdout
    r = {}
    for ln in out.splitlines():
        p = ln.split("\t", 2)
        if len(p) == 3: r[p[0]] = (p[1] == "1", p[2])
    return r
def load(txt):
    try: s = json.loads(txt)
    except Exception: s = {}
    l1 = s.get("level1") or {}; ms = s.get("measure_start") or {}; rx = s.get("reexport") or {}
    return {"l1": l1.get("pass"), "checks": l1.get("checks"), "stable": l1.get("stable"), "fail": l1.get("failing"),
            "start_ok": ms.get("start_agreement"), "start_stable": ms.get("stable"),
            "gates": {k: rx.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok")}}
def score(x):
    c = x["checks"] or "0/1"; a, b = map(int, c.split("/")); return (bool(x["l1"]), a / max(b, 1), bool(x["stable"]), bool(x["start_ok"]), bool(x["start_stable"]))
base = pull("l4g", "f1j/cmp2/*/new2.out"); new = pull("l4h", "f1z/cmp4/*/new4.out")
for k, v in pull("l4f", "f1z/cmp4/*/new4.out").items():
    if v[0] or k not in new: new[k] = v  # 5 scenes split to l4f at 04:55Z
cnt = {}
for sid, (done, txt) in sorted(new.items()):
    if not done: continue
    o = load(base.get(sid, (0, ""))[1]); n = load(txt)
    v = "same" if score(o) == score(n) and o["gates"] == n["gates"] else ("BETTER" if score(n) > score(o) else ("WORSE" if score(n) < score(o) else "gates differ"))
    if sid not in base: v = "NOBASE"
    cnt[v] = cnt.get(v, 0) + 1
    print(sid[:60].ljust(60), v.ljust(12), "base", o["l1"], o["checks"], o["stable"], o["start_ok"], o["gates"], "| new4", n["l1"], n["checks"], n["stable"], n["start_ok"], n["gates"], (n["fail"] or "")[:80] if isinstance(n["fail"], str) else "")
print(cnt, "done", sum(cnt.values()), "of 37")
