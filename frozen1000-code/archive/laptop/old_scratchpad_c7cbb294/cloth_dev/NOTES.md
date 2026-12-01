# dev/cloth (E) -- cloth/paper soft bodies in Isaac, library dev (2026-11-07)

Nothing here is deployed. Snapshot of the shared exporter: base/ (md5 base/md5.txt, taken at base/SNAPSHOT_TIME;
shared usd_export.py 907226d6..., isaac_check.py a371b57f... unchanged at last check).

Layout: base/ = production copy; dev/ = dev exporter (usd_export.py + soft_gap.py; isaac_check.py = production);
chk/ = dev isaac_check.py (gate change, proposal only); scenes/, regress/ = twins copied from the NAS (no clip.mp4, no run/);
out/<tag>, out/<tag>.logs; logs/; tools/ (diag_gaps.py, summ.py, break_label.py); export_dev.sh = copy of
~/rss/runner/export_e.sh with DEV_TREE first on PYTHONPATH (+ thread caps); chk_one.sh = dev check on an export copy.

## Findings
- 019ff123: every one of 133 soft pieces starts closer to a soft neighbour (0.35-0.40 mm: strips to their wrapper film,
  fan strips to the soft table_cover) than PhysX rest distance with the cap (0.5+0.5 = 1.0 mm). -> blasted (3.7 m).
- 019ff276: towel + tag go non-finite in RSS XPBD during the exporter settle (step <100); exported 150 km wide.
  Production checker (motion tol since 11-06) already FAILS it (145 km); delivered report is from the old checker.
- 019ff5f1: bags touch at 0-80 um; keyholder drift 45 mm; "label" rests perfectly still -> "not simulated" quirk;
  stock bags still moving (RSS SuperDex bags never settle: twin issue).
- reka de0956b4: parked by user (needs layout rebuild); RSS itself fails rest (printed_panel 298 mm in 60 steps).

## Changes (dev)
1. usd_export: soft rest offset fitted to the starting clearance (soft_gap.py; RSS_SOFT_REST_FIT=0 disables;
   share 0.45 of the gap per piece, floor 0.1 mm); manifest soft_rest_fit + workarounds.soft_rest_fit.
2. usd_export: deformables non-finite/escaped (>1 m) after the settle exported as built (as rigid bodies/rods);
   manifest escaped_deformables + note. RSS_SOFT_ESCAPE_RESET=0 disables.
3. isaac_check (proposal): resting deformable confirmed via PhysX tensor view (negative control: an unparseable sheet
   stays "not simulated"); t=0 sanity (finite, extent < 10 m); unreadable deformables fail; peak motion reported only.

## Results (production isaac_check unless "dev check")
- 019ff123: base FAIL (44 strips >0.1 m, worst 3.66 m) -> dev PASS strict (worst 0.061 m, rigid 0.4 mm), roundtrip ok, twin unchanged.
- 019ff276: base FAIL (towel 145 km) -> dev (as-built fallback) PASS strict x2 (towel 3.6 mm, tag 4.9/34.9 mm, rigid 2.2 mm).
  First dev run without the fallback FAILED (rings 0.75 m: settle wreckage under ESCAPE_M). Twin still blows up in RSS.
- 019ff5f1: base FAIL (keyholder 44.6 mm, label not simulated, 3 bags >0.1) -> dev FAIL with prod check (label
  "not simulated"; 1-5 bags 0.10-0.14 m, rigid 16-25 mm); dev check: PASS relaxed. Bags still move in RSS (twin).
- regressions dev vs base (both strict pass): 019feff3, EM1-1300, GX011529, 019fd5b1. 019fe10c fails on base too (3/3
  dev, 2/2 base; delivered relaxed pass not reproducible; an Isaac re-check of one stage: 5 -> 24 pieces over 0.1 m).
- reka de0956b4 (parked): base FAIL (glue gun 54 mm; soft relaxed) / dev FAIL (gun trigger 90 mm; 1 diecut 0.19 m).
- delivered flips (rescore, numbers only): 19 of 56 known big-motion soft scenes still carry old-checker passes;
  the same 19 flip with the production checker rescore (motion tol dates from 2026-11-06). Random 25 soft: 0 flips.
