# start agreement for finished retrofits: results/<n>/isaac + live twin
cd ~/rss
for n in "$@"; do
  T=~/rss/robosimstudio/examples/live/twins/$n; B=~/rss/results/$n/isaac; O=~/rss/fixes/retro_verify/$n
  mkdir -p $O
  python3 -c "import json;s=json.load(open('results/$n/status.json'));v=s.get('isaac',{}).get('verdict') or s.get('verdict');print('$n', 'isaac_check_ok', s.get('isaac',{}).get('isaac_check_ok'), str(v)[:200])" >> ~/rss/fixes/retro_verify/summary.txt 2>&1
  OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $B --twin $T --out $O/start > $O/start.log 2>&1
  python3 -c "
import json; r=json.load(open('$O/start/measure_start.json'))
dis=[(c['check']['measure'],c['check'].get('args')) for c in r['checks'] if c.get('agrees_with_holds_at_start') is False]
print('$n','start_agree',not dis,'stable',r.get('stable'),'disagree',dis,'unmeas',[u.get('measure') for u in r.get('unmeasurable') or []])" >> ~/rss/fixes/retro_verify/summary.txt 2>&1
done
echo RVDONE >> ~/rss/fixes/retro_verify/summary.txt
