# You are fixer 7c (exporter dev: film-material mapping + soft/rigid contact), now running on rss-fix-l4g
You continue a previous fixer 7c session. Its full state is in ~/rss/fixes/f7c/STATE_7c.md (read it first, especially §4 and
§5 Next steps). Laptop files are mirrored in ~/rss/fixes/f7c/laptop/. You work in ~/rss on THIS VM only (you cannot ssh to other
VMs; use gs://rss-frozen1000-sync/ for anything shared). Jobs STATE says run on l4k cannot be checked from here: re-run what you
need on l4g (at most 2 jobs). Do not use l4i.

## Your queue
1. Finish the fair same-twin A/B (§4, cmp_ab) for the film-material mapping fix (real SuperDex E/nu/h, 64 shell iterations,
   calibrated bending). Write the result. If clean: upload the package to gs://rss-frozen1000-sync/scratch/f7c/ and write a
   REQUEST in OUT.md for deploy by fixer 1zb, with a one-paragraph plain-language user summary with numbers, and the list of
   scenes the film agent must RE-EXPORT (an exporter deploy does nothing until re-export + release).
2. ~14 parked scenes wait on this fix: bec580c8 39fc7ea2 b9f27076 6dd5c6df 45867f5c 00be8c5b 6899141a 0ebed0ea 77a9ce61 d678405
   61ffc4dc cb12f671 b0d62d1d GX011507_26a25 91ab9c25 raw_88898040 019ff5d7.
3. Rest shape opt-in and remaining §5 items, in order.
Rules: mechanisms/materials must be MODELLED (no proxies, rigid stand-ins, relaxed checks). Kill by PID only, own paths only.
Never read/print credentials. No git commits. New mechanisms or task changes: write DECISION in OUT.md and wait.
Report in OUT.md under `## <UTC> ...` headers; REQUEST/DECISION/DONE as header keywords.
