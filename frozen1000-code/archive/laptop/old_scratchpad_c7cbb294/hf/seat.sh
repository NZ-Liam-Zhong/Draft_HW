#!/bin/bash
# seat.sh <scene> [script] [extra args]: sync handfix_wip/twin to C seatwork and run a seat test there (GPU 1)
s=$1; sc=${2:-seat_test.py}; shift 2; W=/autodl-fs/data/rss/hosts/C/diag/seatwork/$s; SP=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
ssh -n -o BatchMode=yes rss-c "mkdir -p $W/twin" 2>/dev/null
rsync -az --delete --exclude run -e "ssh -o BatchMode=yes" /mnt/nas/Finished_Scenes/rss/$s/handfix_wip/twin/ rss-c:$W/twin/ </dev/null || exit 1
rsync -az -e "ssh -o BatchMode=yes" $SP/seat_test.py $SP/hf/*.py rss-c:/autodl-fs/data/rss/hosts/C/diag/seatwork/ </dev/null
ssh -n -o BatchMode=yes rss-c "chown -R rss:rss /autodl-fs/data/rss/hosts/C/diag/seatwork; su - rss -c 'cd $W/twin; CUDA_VISIBLE_DEVICES=1 PYTHONPATH=/autodl-fs/data/rss/shared/robosimstudio timeout 900 /autodl-fs/data/rss/shared/robosimstudio/.venv/bin/python /autodl-fs/data/rss/hosts/C/diag/seatwork/$sc $W/twin $*'" 2>&1 | grep -v -i "setlocale\|warp\|^Module\|kernel" | tail -40
