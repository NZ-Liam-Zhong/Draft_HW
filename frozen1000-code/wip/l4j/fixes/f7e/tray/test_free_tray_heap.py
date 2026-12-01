"""fixer 7e regression test (GX011574): an MPM pin heap resting in a FREE hollow tray must stay as it does in the same
tray made static. Runs tray_probe2.py on tray_scene3.py (the twin's column: three static slab boxes, the free tray at
.273 on the walls below, 45,240 pins, GRANULAR_60HZ at the twin's 6 mm voxel), free and static, 240 control steps (4 s),
no settle. PASS when the free heap's mean-height loss exceeds the static one's by <= 1.5 mm and no grain is below the
floor. Library under test = whatever PYTHONPATH resolves (F7E_PY first in lane.sh).

Measured: live couplers efa8b6b3: excess 10.3 mm (FAIL). Fix (staggered rewind): see STATE_7e.md.
usage: python test_free_tray_heap.py   (from the tray dir, env as lane.sh)"""
import json, os, subprocess, sys

def run(variant):
    env = dict(os.environ, VARIANT=variant, SETTLE="0", STEPS="240", EVERY="240", TW=os.getcwd())
    out = subprocess.run([sys.executable, "tray_probe2.py", "tray_scene3.py"], env=env, capture_output=True, text=True, timeout=1500).stdout
    rows = [json.loads(l) for l in out.splitlines() if l.startswith("{")]
    return rows[0], rows[-1], [l for l in out.splitlines() if l.startswith("bodies")]

res = {}
for v in ("free", "static"):
    a, b, info = run(v)
    res[v] = {"z_mean_loss_mm": round((a["z_mean"] - b["z_mean"]) * 1e3, 2), "below_floor": b["below_floor"],
              "within_2mm_of_floor": b["within_2mm_of_floor"], "tray_xyz": b.get("tray_xyz"), "info": info}
excess = res["free"]["z_mean_loss_mm"] - res["static"]["z_mean_loss_mm"]
ok = excess <= 1.5 and res["free"]["below_floor"] == 0
print(json.dumps({"result": "PASS" if ok else "FAIL", "excess_mm": round(excess, 2), **res}, indent=1))
sys.exit(0 if ok else 1)
