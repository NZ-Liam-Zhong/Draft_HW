import sys, types, math, numpy as np, ast
src=open("grasp3/deploy_gap_connector.py").read()
tree=ast.parse(src)
fn=[n for c in tree.body if isinstance(c,ast.ClassDef) and c.name=="IsaacOperator" for n in c.body if isinstance(n,ast.FunctionDef) and n.name=="_pinch_pts"][0]
code=compile(ast.Module([fn],[]),"x","exec"); g={"math":math}; exec(code,g)
P=types.SimpleNamespace(_mul=lambda a,k:tuple(np.multiply(a,k)),_add=lambda a,b:tuple(np.add(a,b)),
 _norm=lambda a:tuple(np.asarray(a)/np.linalg.norm(a)),_cross=lambda a,b:tuple(np.cross(a,b)),_dot=lambda a,b:float(np.dot(a,b)),
 _quat_from_cols=lambda X,Y,Z:np.column_stack([X,Y,Z]))
# rest sheet 0.2 x 0.1 flat at z=0.75 ; current: slid +y... with last 25 mm beyond y=0 edge drooping down
xs,ys=np.meshgrid(np.linspace(0,0.2,41),np.linspace(-0.1,0,21)); P0=np.column_stack([xs.ravel(),ys.ravel(),np.full(xs.size,0.75)])
cur=P0.copy(); cur[:,1]+=0.025
over=cur[:,1]>0; cur[over,2]=0.75-cur[over,1]; cur[over,1]=0.0005
self=types.SimpleNamespace(P=P,_rest={"m":P0},world=types.SimpleNamespace(points=lambda n:cur))
out=list(g["_pinch_pts"](self,"m"))
tcp,R,w,th,u=out[0]; print(len(out),"first tcp",np.round(tcp,4),"u",np.round(u,3),"jaw",np.round(R[:,1],3),"w",w,"th",th)
