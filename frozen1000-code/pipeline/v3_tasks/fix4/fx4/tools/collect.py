"""Collect v3h re-run results (out/v3h/r0N/lines.txt + per-scene out/l2op/<jid>/RESULT.md) and update FIX4.tsv after/final."""
import csv, os, re, subprocess, sys
FX = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RW = os.path.dirname(FX)
B = "gs://rss-frozen1000-sync/jobpool/out"
def cat(u):
    r = subprocess.run(["gsutil", "-q", "cat", u], capture_output=True, text=True); return r.stdout if r.returncode == 0 else ""
res = {}
for n in ("r01", "r02", "r03") + tuple(sys.argv[1:]):
    for ln in cat(f"{B}/v3h/{n}/lines.txt").splitlines():
        p = ln.split("\t")
        if len(p) >= 2: res[p[0]] = p
rows = list(csv.reader(open(f"{RW}/FIX4.tsv"), delimiter="\t"))
hdr, body = rows[0], rows[1:]
out = []
for r in body:
    s = r[0]
    if s in res and ("pending" in r[4] or r[4] in ("", "-") and r[1] in ("TASK", "CRASH")):
        p = res[s]
        if p[1] == "SKIPPED_SAMEHOST":
            r[4] = f"skipped: landed on previous host {p[2]} (needs re-post)"
        else:
            v = p[4] if len(p) > 4 else ""
            m = re.search(r"L1 (PASS|FAIL) \(level1 control (\w+), trials ([\d.]+|None)\)", v)
            pf = re.search(r"pass ([\d.]+) \((\d+)/(\d+)\)", v)
            verdict = v.split(" ")[1] if v.count(" ") > 1 else v
            held = f"{pf.group(2)}/{pf.group(3)} held" if pf else "trials n/a"
            if m:
                r[4] = f"L1 {m.group(1)} (control {m.group(2)}, {held}, {verdict}) host {p[2]} {p[0] and p[1]}"
                if m.group(1) == "PASS": r[5] = "PASS"
                else:
                    why = "control fails" if m.group(2) != "True" else f"trials {m.group(3)} < 0.8"
                    r[5] = f"EXCLUDED: NOT_READY ({r[1]} fix did not reach L1: {why})"
            else:
                r[4] = f"no L1 line: {v[:200]} host {p[2]}"
                r[5] = ("EXCLUDED: GPU_CRASH (no result on 2 hosts)" if r[1] == "CRASH" else f"EXCLUDED: NOT_READY (re-run produced no verdict: {v[:80]})")
    out.append(r)
with open(f"{RW}/FIX4.tsv", "w") as f:
    f.write("\t".join(hdr) + "\n")
    for r in out: f.write("\t".join(r) + "\n")
print(len(res), "results;", sum(1 for r in out if r[5] == "PASS"), "PASS rows")
