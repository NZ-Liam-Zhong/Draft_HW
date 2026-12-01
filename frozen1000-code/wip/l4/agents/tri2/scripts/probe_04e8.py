import sys, numpy as np
sys.path.insert(0, '/home/test/rss/isaac_doab')
import level1, doab_eval
orig = doab_eval.Scene.sample
cnt = {'n': 0}
def sample(self, t, *a, **k):
    r = orig(self, t, *a, **k)
    if cnt['n'] % 8 == 0:
        for n in ('tag_batch_1', 'tag_batch_2', 'sorted_tag_stack'):
            d = self.deformable_of(n); P = self.deform_points(d)
            raw = np.asarray(self.stage.GetPrimAtPath(d).GetAttribute('points').Get())
            print('PROBE t=%.2f %s world min %s max %s | raw mean %s' % (t, n, P.min(0).round(4), P.max(0).round(4), raw.mean(0).round(4)), flush=True)
    cnt['n'] += 1
    return r
doab_eval.Scene.sample = sample
sys.exit(level1.main(sys.argv[1:]))
