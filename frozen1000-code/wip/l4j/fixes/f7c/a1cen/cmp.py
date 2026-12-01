import json, glob, math
def P(v): return v['c'] if 'c' in v else v['p'][:3]
for s in sorted(glob.glob('egoinfinity__*')):
    out = []
    for a in ('live', 'C', 'A1c'):
        try: r = json.load(open(f'{s}/{a}.json'))
        except Exception: continue
        fr = r['frames']; p0 = {k: P(v) for k, v in fr[0]['s'].items()}
        mx = (0.0, None); nan = False
        for f in fr:
            for k, v in f['s'].items():
                nan |= bool(v.get('nan'))
                if k in p0:
                    d = math.dist(P(v), p0[k])
                    if d > mx[0]: mx = (d, k)
        out.append(f"{a}: fed {r['fed_pins']} max {mx[0]*1e3:.1f} mm ({mx[1]}){' NaN' if nan else ''} run {r.get('run_s', 0):.0f}s")
    print(s.split('__')[1][:12], ' | '.join(out))
