"""mact_vote.py: repeat voting for mech_actuate (l2op 2026-11-17, evaluator request 14:35Z).
majority(verdicts of the judged repeats) -> (majority verdict, 'BREAKS 2/3, WORKS 1/3', marginal)
Tie -> the more severe verdict (SEV order). marginal = the judged repeats disagree."""
from collections import Counter
SEV = ["BREAKS", "DOESNT_HOLD", "NO_CHANGE", "NOT_ACTUATABLE", "WORKS"]


def majority(vs):
    c = Counter(vs)
    best = sorted(c, key=lambda v: (-c[v], SEV.index(v) if v in SEV else 99))
    return best[0], ", ".join(f"{v} {c[v]}/{len(vs)}" for v in best), len(c) > 1
