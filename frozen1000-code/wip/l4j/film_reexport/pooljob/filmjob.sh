#!/bin/bash
# filmjob.sh <jobid> <sid> <crease|volbind> <toolkit_md5>: ONE film re-export as a pool job (owner film @ l4j).
# Re-runnable from scratch (Spot): wipes ~/rss/pool/<jobid>/ and starts again; final only when RESULT.md is uploaded.
# Writes ONLY under ~/rss/pool/<jobid>/ (work/, tk/, job.log, RESULT.md); reads the live runtime (~/rss/isaac, robosimstudio, rss_real2sim_pipeline, isaac_doab) read-only.
# Same per-scene claim (film_reexport/claims_<mode>/<sid>) + runner (tools/<mode>_one.sh) + markers as the l4j fleets, so a scene never runs twice.
set -u
J=$1; S=$2; M=$3; TK=$4
G=gs://rss-frozen1000-sync; B=$G/film_reexport; I=$G/jobpool/inputs/film/toolkit; O=$G/jobpool/out/film/$J
P=$HOME/rss/pool/$J; W=$P/work; R=$W/film_reexport; C=$P/tk; T0=$(date +%s); H=$(hostname)
case $M in crease) RUN=crease_one.sh; DONE=CREASE; CL=claims_crease;; volbind) RUN=volbind_one.sh; DONE=VOLBIND; CL=claims_volbind;; selfcoll) RUN=selfcoll_one.sh; DONE=SELFCOLL; CL=claims_selfcoll;; live) RUN=live_one.sh; DONE=LIVE; CL=claims_live;; livefull) RUN=livefull_one.sh; DONE=LIVE; CL=claims_livefull;; spot) RUN=spot_one.sh; DONE=SPOT; CL=claims_spot;;
  *) echo "bad mode $M"; exit 2;; esac
export PYTHONDONTWRITEBYTECODE=1; [ -d $P ] && find $P -mindepth 1 -maxdepth 1 ! -name filmjob.sh -exec rm -rf {} +
mkdir -p $W; JL=$P/job.log; exec > >(tee -a $JL) 2>&1
fin() { # fin <DONE|FAILED|SKIPPED> <text>
  { echo "# $J $1"; echo "sid $S mode $M host $H toolkit $TK runtime_s $(( $(date +%s)-T0 )) end $(date -u +%FT%TZ)"; echo "$2"
    [ -n "${SHU:-}" ] && echo "shared usd_export $SHU isaac_check ${SHI:-?}"; [ -f $W/marker.txt ] && echo "marker: $(cat $W/marker.txt)"; } > $P/RESULT.md
  [ -d $R/logs/$S ] && tar -C $R/logs -czf $P/logs.tgz $S && gsutil -q cp $P/logs.tgz $O/logs.tgz
  [ -f $R/logs/${M}_$S.line ] && gsutil -q cp $R/logs/${M}_$S.line $O/line.json
  gsutil -q cp $JL $O/job.log; gsutil -q cp $P/RESULT.md $O/RESULT.md
  [ "${FILMJOB_KEEP:-0}" = 1 ] || rm -rf $W $C; rm -f $P/logs.tgz; echo "RESULT $1"; exit 0; }
echo "start $(date -u +%FT%TZ) $H job $J sid $S mode $M tk $TK"
# 1 runtime (fr_one.sh uses these)
for f in ~/rss/isaac/bin/python ~/rss/robosimstudio/.venv/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py ~/rss/isaac_doab/level1.py; do
  [ -e $f ] || fin FAILED "runtime missing: $f"; done
# 2 toolkit (cached per md5, md5-verified)
mkdir -p $C; if [ ! -f $C/ok ]; then gsutil -q cp $I/filmtk_$TK.tgz $I/MANIFEST_$TK.txt $C/ || fin FAILED "toolkit fetch failed"
  [ "$(md5sum $C/filmtk_$TK.tgz | cut -d' ' -f1)" = $TK ] || fin FAILED "toolkit md5 mismatch"; touch $C/ok; fi
SHU=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -d' ' -f1); SHI=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py | cut -d' ' -f1)
EU=$(awk '$1=="shared_usd_export"{print $2}' $C/MANIFEST_$TK.txt)
[ "$SHU" = "$EU" ] || echo "NOTE: live shared usd_export $SHU != toolkit build-time $EU; the export uses the toolkit's own pinned pipe (POOL.md toolkit pinning), live md5s recorded in RESULT"
rm -rf $W/film_reexport; tar -C $W -xzf $C/filmtk_$TK.tgz || fin FAILED "untar failed"
grep -rl '/rss/film_reexport' $R/tools $R/pipe 2>/dev/null | xargs -r sed -i "s#/rss/film_reexport#/rss/pool/$J/work/film_reexport#g"
mkdir -p $R/logs $R/out $R/src
# 3 live paired-goal hold list (never replace a paired out/ bundle): must come from the bucket, not the snapshot
gsutil -q cp $B/tools_dist/wait_$M.txt $R/tools/wait_$M.txt || fin FAILED "live hold list tools_dist/wait_$M.txt missing: not run"
grep -qxF $S $R/tools/wait_$M.txt && fin SKIPPED "held: paired goal (wait_$M.txt), nothing done"
# 3b src twin must be in the bucket (same gate as fr_fleet.sh); else nothing is claimed or written to out/
SRCOK=0; for _t in 1 2 3; do if gsutil -q stat $B/src/$S/UPLOADED; then SRCOK=1; break; fi; sleep 10; done  # retry: a killed/transient stat gave false no-src skips
[ $SRCOK = 1 ] || fin SKIPPED "no src: $B/src/$S/UPLOADED missing after 3 tries, nothing done (re-post after NAS upload)"
# 4 claim (create-only); a re-run of this same job (preempted) re-uses its own claim
if ! echo "pool:$J $H $(date -u +%FT%TZ)" | gsutil -q -h x-goog-if-generation-match:0 cp - $B/$CL/$S 2>/dev/null; then
  OWN=$(gsutil cat $B/$CL/$S 2>/dev/null | head -1)
  case "$OWN" in "pool:$J "*) echo "re-run of own claim: $OWN"
      # a preempted earlier run may have left out/ without its bundle: put the saved previous ACCEPTED back first
      if ! gsutil -q stat $B/out/$S/ACCEPTED && gsutil -q stat $B/out_prev/$S/ACCEPTED; then
        gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; echo "restored out_prev"; fi
      echo "pool:$J $H $(date -u +%FT%TZ)" | gsutil -q cp - $B/$CL/$S;;
    *) gsutil -q stat $B/out/$S/$DONE && fin SKIPPED "already done: $(gsutil cat $B/out/$S/$DONE | head -1)"
       TS=$(gsutil ls -l $B/$CL/$S | awk 'NR==1{print $2}'); AGE=$(( ($(date +%s)-$(date -d "$TS" +%s))/3600 ))
       [ $AGE -ge 4 ] || fin SKIPPED "claimed by another worker ($OWN, ${AGE} h): nothing done"
       echo "taking over ${AGE} h old claim: $OWN"; echo "pool:$J $H $(date -u +%FT%TZ)" | gsutil -q cp - $B/$CL/$S;;
  esac; fi
# 5 run (one Isaac slot; the runner keeps/restores the previous ACCEPTED out/ bundle itself)
TS0=$(date -u +%FT%TZ); cd $R && bash tools/$RUN $S 0 > $W/run.out 2>&1; RC=$?; tail -3 $W/run.out
# marker freshness from the marker's own text (last ISO time in it; written by tools/<mode>_one.sh), retried; ls -l columns differ between gsutil builds
for k in 1 2 3; do gsutil cat $B/out/$S/$DONE > $W/marker.txt 2>>$W/marker.err && [ -s $W/marker.txt ] && break; sleep 10; done
MT=$(grep -o '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9:]*Z' $W/marker.txt 2>/dev/null | tail -1)
echo "marker check: TS0=$TS0 MT=${MT:-none} marker=$(head -c 200 $W/marker.txt 2>/dev/null) err=$(tail -c 200 $W/marker.err 2>/dev/null)"
if [ -n "$MT" ] && [ "$MT" \> "$TS0" ]; then
  fin DONE "rc $RC; $DONE marker written by this job; line: $(cat $R/logs/${M}_$S.line 2>/dev/null)"; fi
gsutil -q rm $B/$CL/$S 2>/dev/null   # infra failure: free the claim so the scene is retried
fin FAILED "rc $RC; no new $DONE marker (infra; claim released, safe to re-post). run.out tail: $(tail -2 $W/run.out | tr '\n' ' ')"
