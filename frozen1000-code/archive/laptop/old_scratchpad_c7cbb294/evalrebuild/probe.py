import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
S = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild'
j = json.load(open(S + '/intake.json'))
def probe(r):
    p = '/mnt/nas/' + r['source']
    e = subprocess.run([FF, '-i', p], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e); v = re.search(r"Video: .*?, (\d+)x(\d+)", e)
    r['src_duration'] = int(m[1])*3600+int(m[2])*60+float(m[3]) if m else None
    r['src_wh'] = [int(v[1]), int(v[2])] if v else None
    return r
with ThreadPoolExecutor(6) as ex: list(ex.map(probe, j['ok']))
json.dump(j, open(S + '/intake.json', 'w'), indent=1, ensure_ascii=False)
for r in j['ok']:
    flag = '' if r['src_duration'] and r['end'] <= r['src_duration'] + 0.5 else '  <-- END PAST SOURCE'
    print(r['id'], r['src_duration'], r['anchor'], r['end'], r['src_wh'], flag)
