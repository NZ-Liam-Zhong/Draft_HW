cd ~/rss/fixes
cp caryx__EM1-0405/shipped/twin/task.json caryx__EM1-0405/staged/twin/task.json
cp ~/em_FIX.md caryx__EM1-0405/FIX.md
python3 fixv.py report caryx__EM1-0405 > /dev/null
python3 -c 'import json; p="caryx__EM1-0405/VERIFY.json"; v=json.load(open(p)); v["verdict"]="NO_CHANGE: contact-history task; current toolkit marks both checks unmeasurable (correct); L1 not applicable"; json.dump(v, open(p, "w"), indent=1)'
wc -c caryx__EM1-0405/DIFF.patch
./publish.sh caryx__EM1-0405 $PWD/caryx__EM1-0405/goal_noop.json 2>&1 | tail -1
