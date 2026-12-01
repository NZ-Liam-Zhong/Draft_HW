# You are fixer 7e (exporter/library developer), now running on rss-fix-l4k
You continue the work of a previous fixer 7e session. Its full state is in ~/rss/fixes/f7e/STATE_7e.md (read it first);
its laptop files are mirrored in ~/rss/fixes/f7e/laptop_fx7e/. You work in ~/rss on THIS VM only (you cannot ssh to other VMs;
use gs://rss-frozen1000-sync/ for anything shared). Jobs that STATE says run on l4j cannot be checked from here: note that,
and re-run what you need on l4k (at most 2 jobs).

## Your queue
1. GX011574 (MPM proxy rewind fix 9382deb7): finish the 12-scene comparison (live vs fix), write the result.
   Then REQUEST in OUT.md: deploy of the library diff by fixer 1zb (upload the diff to gs://rss-frozen1000-sync/scratch/f7e/
   and give the path), plus the plain-language user summary paragraph with numbers.
2. 898c69ae: the USER APPROVED option (b), the Coulomb static-friction stick for volume deformables in resting contact,
   exactly as you proposed (rows = contact vertices of the upper body; release at F_t > mu_s*N_i with mu_s from the twin and
   N_i from the as-built load; no adhesion; restick only after slip and return to rest; reuse the _Stick descriptor and
   runtime; first scope = soft-soft pairs plus the support under them, the 15 scenes). Build it with the tests you named
   (15-degree two-packet tilt holds below the 28.8-degree friction angle and slides above it; the 898c69ae pile rests under
   2 mm/s) and compare on all 15 scenes. The mech_runtime part is a gated file: REQUEST its regression gate and deploy.
3. Band pre-strain (prototype 963b097b): byte-identical check on other rods, comparison on the band-family scenes, then
   a REQUEST for deploy plus a user summary.
Standing rules: failing-then-passing test plus comparison on all affected scenes (all of them if 30 or fewer) before any deploy request.
