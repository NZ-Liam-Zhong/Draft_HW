"""Fix-queue writes for the L1 re-run (queue owner's rules, 2026-11-13). Under the flock: re-read the file, keep every
line byte-for-byte except the ones this rule edits, never delete rows, never touch a row with a claimed_by, mode 0664.
  - re-run landed for an ID with an UNCLAIMED row: VALID -> claimed_by="resolved:L1 VALID <utc>";
    still NOT_VALID -> failure_detail prefixed "[RERUN <utc>: <verdict>] " (old text kept after it).
  - NOT_VALID ID with no owner and no row: append a row (claimed_by empty)."""
import csv, fcntl, io, os, tempfile
from pathlib import Path

DESK = Path.home() / "Desktop"
QUEUE = DESK / "frozen1000_fix_queue.csv"; QUEUE_LK = DESK / ".frozen1000_fix_queue.csv.lock"


def _enc(row):
    b = io.StringIO(); csv.writer(b).writerow(row); return b.getvalue()


def apply(landed, append):
    """landed: {id: (verdict_text, utc, is_valid)}; append: [row dicts with the queue's columns]. Returns change list."""
    changes = []
    with open(QUEUE_LK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            raw = open(QUEUE, newline="").read()
            lines = raw.splitlines(keepends=True)
            hdr = next(csv.reader([lines[0]])); ix = {c: k for k, c in enumerate(hdr)}
            parsed = [next(csv.reader([l])) for l in lines[1:]]
            if any(len(p) != len(hdr) for p in parsed):
                return [("ABORT", "queue has a line that is not one record; nothing written")]
            out = [lines[0]]; have = set()
            for l, p in zip(lines[1:], parsed):
                i = p[ix["id"]]; have.add(i)
                if i in landed and not p[ix["claimed_by"]].strip():
                    v, utc, ok = landed[i]
                    if ok:
                        p[ix["claimed_by"]] = f"resolved:L1 VALID {utc}"; l = _enc(p); changes.append(("resolved", i, utc))
                    elif not p[ix["failure_detail"]].startswith(f"[RERUN {utc}:"):
                        p[ix["failure_detail"]] = f"[RERUN {utc}: {v}] " + p[ix["failure_detail"]]; l = _enc(p); changes.append(("prefixed", i, v, utc))
                out.append(l)
            if out[-1] and not out[-1].endswith("\n"):
                out[-1] += "\r\n"
            for r in append:
                if r["id"] not in have:
                    out.append(_enc([r.get(c, "") for c in hdr])); have.add(r["id"]); changes.append(("appended", r["id"], r.get("family"), r.get("failure_class")))
            fd, tmp = tempfile.mkstemp(dir=str(DESK), prefix=".frozen1000_fix_queue.", suffix=".tmp")
            with os.fdopen(fd, "w", newline="") as f:
                f.write("".join(out))
            os.chmod(tmp, 0o664); os.replace(tmp, QUEUE)
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)
    return changes
