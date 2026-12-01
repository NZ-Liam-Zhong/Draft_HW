#!/usr/bin/env python3
"""Use --base absent to CREATE a new shared file (only where it does not exist yet).
The only way to change a shared file on the fleet (2026-11-13). Stops two agents overwriting each other.

    shared_deploy.py deploy --file isaac_doab/doab_eval.py --src /path/new.py --base <md5-8> --owner <agent> [--vms all|l4d,l4e]
    shared_deploy.py status            # current md5 of every shared file on every VM (drift report)
    shared_deploy.py locks             # who holds which lock

How a deploy works:
1. Take a lock for that file in the bucket (gs .../deploy/locks/<file>). The lock is created with
   if-generation-match=0, so only one agent can hold it. A lock older than 90 min is stale and can be taken over.
2. On each VM, write only if the file's current md5 (first 8 chars) == --base. If someone else changed it
   since you read it, that VM is SKIPPED and reported. Rebase your change and deploy again; never force it.
3. Back up to <file>.bak_<old md5>, then write a temp file and mv it in (atomic; running processes keep the old module).
4. Record each deploy in gs .../deploy/ledger/<utc>_<file>.json (owner, base, new md5, VMs done/skipped), then release the lock.
--file is relative to ~/rss on the VMs."""
import argparse, datetime as dt, hashlib, json, subprocess, sys, tempfile

P = "domino-514406"
B = "gs://rss-frozen1000-sync/deploy"
VMS = {"rss-fix-l4": "asia-southeast1-a", "rss-fix-l4b": "asia-southeast1-a", "rss-fix-l4d": "asia-southeast1-c",
       "rss-fix-l4e": "asia-southeast1-c", "rss-fix-l4f": "asia-southeast1-c", "rss-fix-l4g": "asia-southeast1-c",
       "rss-fix-l4h": "asia-southeast1-c", "rss-fix-l4i": "asia-southeast1-c", "rss-fix-l4j": "asia-southeast1-c",
       "rss-fix-l4k": "asia-southeast1-c", "rss-fix-l4m": "asia-southeast1-c"}
SHARED = ["rss_real2sim_pipeline/rss_isaac_export/cloth_mesh.py", "rss_real2sim_pipeline/rss_isaac_export/crease.py", "rss_real2sim_pipeline/rss_isaac_export/crease_runtime.py", "rss_real2sim_pipeline/rss_isaac_export/grain_check.py", "rss_real2sim_pipeline/rss_isaac_export/__init__.py", "rss_real2sim_pipeline/rss_isaac_export/isaac_check.py", "rss_real2sim_pipeline/rss_isaac_export/latch_runtime.py", "rss_real2sim_pipeline/rss_isaac_export/__main__.py", "rss_real2sim_pipeline/rss_isaac_export/roundtrip.py", "rss_real2sim_pipeline/rss_isaac_export/soft_gap.py", "rss_real2sim_pipeline/rss_isaac_export/soft_inset.py", "rss_real2sim_pipeline/rss_isaac_export/usd_export.py", "rss_real2sim_pipeline/rss_isaac_export/validate.py", "isaac_doab/doab_eval.py", "isaac_doab/level1.py", "isaac_doab/twin_info.py", "isaac_doab/measure_start.py",
          "isaac_doab/level2/level2.py", "isaac_doab/level2/mech_runtime.py", "isaac_doab/level2/planner.py",
          "isaac_doab/level2/planner_lib.py", "isaac_doab/level2/primitives.py", "isaac_doab/level2/gripper.py",
          "robosimstudio/robosimstudio/scene/mechanisms.py", "robosimstudio/robosimstudio/core/mechanisms.py",
          # 2026-11-17 window 1 (1zb): gate records 951f9785/7872fea7/5969b7b2/d199c518
          "robosimstudio/robosimstudio/scene/physics/backends.py", "robosimstudio/robosimstudio/__init__.py", "robosimstudio/robosimstudio/core/clamp_friction.py", "robosimstudio/robosimstudio/specs/mechanism.py",
          "robosimstudio/robosimstudio/scene/entity.py", "robosimstudio/robosimstudio/domains/rigid/entity.py",
          "robosimstudio/robosimstudio/engines/superdex/bridge.py", "robosimstudio/robosimstudio/engines/feedback.py", "robosimstudio/robosimstudio/engines/superdex/mirror.py",
          "isaac_doab/level2gap/gap_connector.py", "isaac_doab/level2gap/mech_prims.py", "isaac_doab/level2gap/run_gap.py", "isaac_doab/level2gap/batch_gap.py",
          # 2026-11-15 coordinator: all level2gap/* and level2/* so vm_sync carries live L2 files to Spot runners
          "isaac_doab/level2gap/author.py", "isaac_doab/level2gap/ext_patches.py", "isaac_doab/level2gap/graph_check.py", "isaac_doab/level2gap/level2_parkfix.py", "isaac_doab/level2gap/migrate_params.py", "isaac_doab/level2gap/moved_groups.py", "isaac_doab/level2gap/plan_all.py", "isaac_doab/level2gap/plan_moved.py", "isaac_doab/level2gap/routine_gap.py", "isaac_doab/level2gap/scene_facts.py", "isaac_doab/level2gap/val_table.py", "isaac_doab/level2/pick_place_eval.py", "isaac_doab/level2/pouch_seal_test.py", "isaac_doab/level2/routine_box.py", "isaac_doab/level2/stick_test.py", "isaac_doab/level2/two_grippers.py"]
STALE_MIN = 90
import os as _os, shlex as _shlex
PLAIN = _os.environ.get("SD_PLAIN_SSH", "1") == "1"
GSVM = "rss-fix-l4d.asia-southeast1-c." + "domino-514406"
_SSHO = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]


def _host(vm):
    return f"{vm}.{VMS[vm]}.{P}"


def gs(args, local_in=None, timeout=180):
    """gcloud storage <args>; a local file arg (local_in) is streamed via stdin as '-'."""
    if not PLAIN:
        return sh(["gcloud", "storage"] + args, timeout=timeout)
    data = open(local_in).read() if local_in else None
    args = ["-" if (local_in and a == local_in) else a for a in args]
    cmd = "gcloud storage " + " ".join(_shlex.quote(a) for a in args)
    return sh(["ssh"] + _SSHO + [GSVM, cmd], inp=data, timeout=timeout)

GATED = {"rss_real2sim_pipeline/rss_isaac_export/cloth_mesh.py", "rss_real2sim_pipeline/rss_isaac_export/crease.py", "rss_real2sim_pipeline/rss_isaac_export/crease_runtime.py", "rss_real2sim_pipeline/rss_isaac_export/isaac_check.py", "rss_real2sim_pipeline/rss_isaac_export/latch_runtime.py", "rss_real2sim_pipeline/rss_isaac_export/__main__.py", "rss_real2sim_pipeline/rss_isaac_export/soft_gap.py", "rss_real2sim_pipeline/rss_isaac_export/soft_inset.py", "rss_real2sim_pipeline/rss_isaac_export/usd_export.py", "robosimstudio/robosimstudio/engines/superdex/bridge.py", "robosimstudio/robosimstudio/engines/feedback.py", "robosimstudio/robosimstudio/engines/superdex/mirror.py", "isaac_doab/doab_eval.py", "isaac_doab/level1.py", "isaac_doab/twin_info.py", "isaac_doab/measure_start.py",
         "isaac_doab/level2/mech_runtime.py"}


def sh(cmd, inp=None, timeout=180):
    r = subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def ssh(vm, cmd, timeout=120):
    return sh(["ssh"] + _SSHO + [_host(vm), cmd], timeout=timeout) if PLAIN else sh(["gcloud", "compute", "ssh", vm, "--project", P, "--zone", VMS[vm], "--command", cmd], timeout=timeout)


def lockname(f):
    return f"{B}/locks/{f.replace('/', '__')}"


def take_lock(f, owner):
    body = json.dumps({"owner": owner, "utc": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as t:
        t.write(body)
    rc, _, err = gs(["cp", "--if-generation-match=0", t.name, lockname(f)], local_in=t.name)
    if rc == 0:
        return True, None
    rc2, cur, _ = gs(["cat", lockname(f)])
    try:
        held = json.loads(cur)
        age = (dt.datetime.utcnow() - dt.datetime.strptime(held["utc"], "%Y-%m-%dT%H:%M:%SZ")).total_seconds() / 60
    except Exception:
        held, age = {"raw": cur, "cp_rc": rc, "cp_stderr": (err or "")[-600:]}, 0
    if age > STALE_MIN:
        gs(["rm", lockname(f)])
        rc, _, _ = gs(["cp", "--if-generation-match=0", t.name, lockname(f)], local_in=t.name)
        if rc == 0:
            return True, f"took over stale lock {held}"
    return False, held


def release(f):
    gs(["rm", lockname(f)])


def deploy(a):
    new = open(a.src, "rb").read()
    newmd5 = hashlib.md5(new).hexdigest()[:8]
    if a.file in GATED:
        # scoring/runtime files: a passing regression report for THIS exact file version must exist first
        rc, out, _ = gs(["cat", f"{B}/tests/{newmd5}.json"])
        try:
            rep = json.loads(out)
        except Exception:
            rep = {}
        if not (rep.get("pass") is True and rep.get("md5") == newmd5 and rep.get("n_cases", 0) >= 20):
            print(f"REFUSED: {a.file} is gated. Run the regression suite on {newmd5} and upload "
                  f"{B}/tests/{newmd5}.json with pass=true, md5, n_cases>=20 first.")
            sys.exit(3)
    ok, info = take_lock(a.file, a.owner)
    if not ok:
        print(f"LOCKED by {info}: nobody else may deploy {a.file} now. Retry later; do not bypass.")
        sys.exit(2)
    if info:
        print(info)
    vms = list(VMS) if a.vms == "all" else [v if v.startswith("rss-") else f"rss-fix-{v}" for v in a.vms.split(",")]
    done, skipped = [], {}
    try:
        for vm in vms:
            path = f"~/rss/{a.file}"
            rc, out, _ = ssh(vm, f"[ -f {path} ] && md5sum < {path} | cut -c1-8 || echo MISSING")
            cur = out.strip().splitlines()[-1] if out.strip() else "UNREACHABLE"
            if cur == newmd5:
                done.append(vm); continue
            creating = (a.base == "absent")
            if creating and cur != "MISSING":
                skipped[vm] = f"exists ({cur}); not creating"; continue
            if not creating and cur != a.base:
                skipped[vm] = cur; continue
            tmp = f"/tmp/shared_deploy_{newmd5}"
            rc, _, err = (sh(["scp"] + _SSHO + [a.src, f"{_host(vm)}:{tmp}"]) if PLAIN else sh(["gcloud", "compute", "scp", "--project", P, "--zone", VMS[vm], a.src, f"{vm}:{tmp}"]))
            if rc:
                skipped[vm] = f"scp failed: {err[-200:]}"; continue
            # re-check the base right before the swap, then back up and mv atomically
            if creating:  # new file: only if still absent; parent dir must already exist
                rc, out, _ = ssh(vm, f"f={path}; [ -e $f ] && {{ echo EXISTS; exit 3; }}; [ -d $(dirname $f) ] || {{ echo NODIR; exit 3; }}; "
                                     f"cp {tmp} $f.new_{newmd5} && mv -n $f.new_{newmd5} $f && rm -f {tmp} && md5sum < $f | cut -c1-8")
            else:
                rc, out, _ = ssh(vm, f"f={path}; c=$(md5sum < $f | cut -c1-8); [ \"$c\" = {a.base} ] || {{ echo CHANGED $c; exit 3; }}; "
                                     f"cp -p $f $f.bak_$c && cp {tmp} $f.new_{newmd5} && mv $f.new_{newmd5} $f && rm -f {tmp} && "
                                     f"md5sum < $f | cut -c1-8")
            got = out.strip().splitlines()[-1] if out.strip() else ""
            (done.append(vm) if got == newmd5 else skipped.__setitem__(vm, got or "write failed"))
        rec = {"utc": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "file": a.file, "owner": a.owner,
               "base": a.base, "new": newmd5, "done": done, "skipped": skipped, "note": a.note}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as t:
            json.dump(rec, t, indent=1)
        gs(["cp", t.name, f"{B}/ledger/{rec['utc']}_{a.file.replace('/', '__')}.json"], local_in=t.name)
        print(json.dumps(rec, indent=1))
        if skipped:
            print("SKIPPED VMs had a different base: someone else changed the file. Rebase onto their version and redeploy.")
    finally:
        release(a.file)


def status(_):
    q = "cd ~/rss; for f in " + " ".join(SHARED) + "; do [ -f $f ] && echo \"$f $(md5sum < $f | cut -c1-8)\" || echo \"$f -\"; done"
    tab = {}
    for vm in VMS:
        rc, out, _ = ssh(vm, q)
        for line in out.splitlines():
            p = line.split()
            if len(p) == 2 and p[0] in SHARED:
                tab.setdefault(p[0], {})[vm] = p[1]
    for f in SHARED:
        row = tab.get(f, {})
        vals = {v for v in row.values() if v != "-"}
        flag = "OK   " if len(vals) <= 1 else "DRIFT"
        print(f"{flag} {f}: " + ", ".join(f"{vm.replace('rss-fix-', '')}={row.get(vm, '?')}" for vm in VMS))


def locks(_):
    rc, out, _ = gs(["ls", f"{B}/locks/"])
    for l in out.split():
        print(l, gs(["cat", l])[1].strip())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("deploy"); d.add_argument("--file", required=True); d.add_argument("--src", required=True)
    d.add_argument("--base", required=True); d.add_argument("--owner", required=True); d.add_argument("--vms", default="all")
    d.add_argument("--note", default="")
    sp.add_parser("status"); sp.add_parser("locks")
    a = ap.parse_args()
    {"deploy": deploy, "status": status, "locks": locks}[a.cmd](a)
