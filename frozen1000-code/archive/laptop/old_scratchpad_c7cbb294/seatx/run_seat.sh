#!/bin/bash
# run_seat.sh <scene_id> <script> [ASIDE list]
s=$1; scr=$2; aside=$3; F=/mnt/nas/Finished_Scenes/rss/$s/retrofit_failed
ssh -o BatchMode=yes rss-c-u 'rm -rf /home/rss/seatchk; mkdir -p /home/rss/seatchk' 2>/dev/null
(cd $F && tar --exclude=twin/run -cf - twin) | ssh -o BatchMode=yes rss-c-u 'tar -C /home/rss/seatchk -xf -' 2>/dev/null
scp -q -o BatchMode=yes $scr rss-c-u:/home/rss/seatchk/st.py 2>/dev/null
ssh -o BatchMode=yes rss-c-u "cd /home/rss/seatchk && ASIDE=$aside NOFILTER=$NOFILTER timeout 1200 /home/rss/rss/robosimstudio/.venv/bin/python st.py /home/rss/seatchk/twin 2>&1 | grep -v -e ^Module | tail -6; rm -rf /home/rss/seatchk" 2>&1 | grep -v setlocale
