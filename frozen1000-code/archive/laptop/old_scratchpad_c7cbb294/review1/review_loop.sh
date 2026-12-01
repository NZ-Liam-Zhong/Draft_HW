#!/bin/bash
# Automatic per-scene visual reviewer (Claude Sonnet on E) for NAS Finished_Scenes/rss.
#   review_loop.sh loop          every 5 min: review scenes delivered after the loop first started
#   review_loop.sh round         one round now
#   review_loop.sh calib <tsv>   dry run (no NAS writes) on lines "<label>\t<scene_dir>\t<expected>"
# Stop: pkill -f '[r]eview_loop.sh loop'
H=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/review1
EH=/home/rss/review1
E=rss-e-u
NAS=/mnt/nas/Finished_Scenes/rss
PAR=3            # parallel reviews on E
PER_ROUND=24     # scenes per round at most
SSHO="-o BatchMode=yes -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4"
cd "$H" || exit 1
log() { echo "$(date -u +%FT%TZ) $*"; }

# run_jobs <job names...>: push jobs to E, run up to $PAR at a time (keys alternate), pull results back.
run_jobs() {
  [ $# -eq 0 ] && return 0
  local args=() i=0 n
  for n in "$@"; do args+=("$n" $(( (i % 2) + 1 ))); i=$((i+1)); done
  timeout 300 rsync -a -e "ssh $SSHO" e/ "$E:$EH/" 2>&1 | grep -v setlocale
  (cd jobs && timeout 600 rsync -a --exclude out.json --exclude err.txt -e "ssh $SSHO" "$@" "$E:$EH/jobs/") 2>&1 | grep -v setlocale
  printf '%s\n' "${args[@]}" | timeout 1500 ssh $SSHO "$E" \
    "cd $EH/jobs && xargs -P $PAR -n 2 sh -c 'bash $EH/review_one.sh $EH/jobs/\$0 \$1'" 2>&1 | grep -v setlocale
  for n in "$@"; do
    timeout 120 rsync -a -e "ssh $SSHO" "$E:$EH/jobs/$n/out.json" "$E:$EH/jobs/$n/err.txt" "jobs/$n/" 2>/dev/null
  done
}

round() {
  exec 9>"$H/round.lock"
  flock -n 9 || { log "previous round still running"; return 0; }
  mapfile -t due < <(python3 -I rv.py scan $PER_ROUND)
  log "round: ${#due[@]} due"
  local todo=() s m mode
  declare -A MT
  for l in "${due[@]}"; do
    s=${l%%$'\t'*}; m=${l##*$'\t'}; MT[$s]=$m
    rm -rf "jobs/$s"; mkdir -p "jobs/$s"
    mode=$(timeout 300 python3 -I prep.py "$NAS/$s" "jobs/$s" 2>>"jobs/$s/prep.err") || mode=prep_error
    case $mode in
      skip) log "$s: $(python3 -I rv.py finalize jobs/$s $s --mtime=$m)";;
      beside|snap) todo+=("$s");;
      *) log "$s: prep failed: $(tail -c 300 jobs/$s/prep.err)"; printf '%s\t%s\n' "$s" "$m" >> tries.tsv
         printf '%s\t%s\tERROR\tcost=None\tprep failed\n' "$(date -u +%FT%TZ)" "$s" >> review_digest.txt;;
    esac
  done
  run_jobs "${todo[@]}"
  for s in "${todo[@]}"; do log "$s: $(python3 -I rv.py finalize jobs/$s $s --mtime=${MT[$s]})"; done
  # keep E's job dir small: drop job folders older than 2 days
  timeout 60 ssh $SSHO "$E" "find $EH/jobs -mindepth 1 -maxdepth 1 -type d -mtime +2 -exec rm -rf {} +" 2>&1 | grep -v setlocale
}

calib() {
  local todo=() lab dir exp
  declare -A EXP
  while IFS=$'\t' read -r lab dir exp; do
    [ -z "$lab" ] && continue
    EXP[$lab]=$exp; mkdir -p "jobs/calib_$lab"
    python3 -I prep.py "$dir" "jobs/calib_$lab" >/dev/null && todo+=("calib_$lab")
  done < "$1"
  run_jobs "${todo[@]}"
  for j in "${todo[@]}"; do
    r=$(python3 -I rv.py finalize "jobs/$j" - --dry)
    printf '%s\texpected=%s\t%s\n' "${j#calib_}" "${EXP[${j#calib_}]}" "$r"
  done
}

case $1 in
  loop)
    [ -s start_marker ] || date +%s > start_marker
    log "loop start (start_marker $(cat start_marker))"
    while true; do round; sleep 300; done;;
  round) [ -s start_marker ] || date +%s > start_marker; round;;
  calib) calib "$2";;
  *) echo "usage: $0 loop|round|calib <tsv>"; exit 2;;
esac
