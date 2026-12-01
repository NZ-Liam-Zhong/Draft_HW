# f7e: single-packet support-friction test scene: exp898 dev export, only packaged_01 active, the exporter's planner
# re-run (kinds=rigid) so the as-built load is the packet's own weight; writes scene + manifest with the descriptors.
import sys, json, copy
sys.path.insert(0, '/home/test/rss/fixes/f7e/fric/dev/rss_isaac_export')
from pxr import Usd
import soft_friction
src, out = sys.argv[1], sys.argv[2]
st = Usd.Stage.Open(src)
st.RemovePrim('/root/Mechanisms')
for p in list(st.Traverse()):
    sp = str(p.GetPath())
    if sp.startswith('/root/Deformables/') and sp.count('/') == 3 and p.GetName() != 'packaged_01':
        p.SetActive(False)
descs, rep = soft_friction.plan(st, kinds=('rigid',), g=9.81, bodies=['/root/Deformables/packaged_01'])
st.GetRootLayer().Export(out + '/scene.usda')
man = json.load(open(src.replace('scene.usda', 'manifest.json')))
man['mechanisms'] = descs
json.dump(man, open(out + '/manifest.json', 'w'))
print(json.dumps({k: v for k, v in rep.items() if k != 'pairs'}), rep['pairs'])
