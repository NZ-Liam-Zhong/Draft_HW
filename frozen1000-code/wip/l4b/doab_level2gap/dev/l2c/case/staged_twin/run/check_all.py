"""Run the live gate for every explicitly free item, without importing scene.py."""
import ast,subprocess
module=ast.parse(open('scene.py').read())
for node in module.body:
 if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FREE_OBJECTS' for t in node.targets):
  names=ast.literal_eval(node.value);break
else:raise RuntimeError('FREE_OBJECTS is missing')
cmd=['./ctl','check','--camera','phone','--steps','100']
for name in names:cmd+=['--object',name]
raise SystemExit(subprocess.call(cmd))
