import numpy as np,trimesh as tm
from PIL import Image,ImageDraw
from pathlib import Path
A=Path('assets')
# Table cover, including the front drape. This is a free cloth mesh.
nx=42;ys=list(np.linspace(-.278,.740,34))
# row order: front hanging hem to far edge, so all top normals face up
profile=[(-.287,.697),(-.287,.715),(-.287,.733),(-.286,.744),(-.282,.7495)]+[(y,.7500) for y in ys]
v=[]
for y,z in profile:
 for x in np.linspace(-.610,.710,nx+1):
  ridge=.0006*np.exp(-((y-.175)/.018)**2)*(1+.3*np.sin(x*31)) if y>-.278 else 0
  ridge+=.00035*np.exp(-((y+.13)/.012)**2) if y>-.278 else 0
  v.append([x,y,z+ridge])
f=[]
for j in range(len(profile)-1):
 for i in range(nx):
  a=j*(nx+1)+i;b=a+1;c=a+nx+1;d=c+1;f.extend([(a,b,d),(a,d,c)])
tm.Trimesh(v,f,process=False).export(A/'tablecloth.obj')
# A rumpled nonwoven wipe, naturally resting on several shallow creases.
nx,ny=20,26;v=[]
for i in range(nx+1):
 for j in range(ny+1):
  s=i/nx;t=j/ny;x=.067*s+.002*np.sin(t*7);y=.090*t+.0025*np.sin(s*5)
  z=.0007+.003*(1+np.sin(s*5*np.pi+.7*np.sin(t*3*np.pi)))
  z+=.001*np.sin(t*7*np.pi)**2
  v.append([x,y,z])
f=[]
for i in range(nx):
 for j in range(ny):
  a=i*(ny+1)+j;b=(i+1)*(ny+1)+j;c=a+1;d=b+1;f.extend([(a,b,d),(a,d,c)])
tm.Trimesh(v,f,process=False).export(A/'cleaning_wipe.obj')
# Slight waviness in the printed tablecloth's grid, authored procedurally.
im=Image.new('RGB',(1024,1024),(210,212,207));d=ImageDraw.Draw(im)
for k in range(0,1024,128):
 d.line([(k+1.5*np.sin(y*.023),y) for y in range(1024)],fill=(33,37,34),width=7)
 d.line([(x,k+2*np.sin(x*.016)) for x in range(1024)],fill=(33,37,34),width=7)
im.save(A/'grid_cloth.png')
print('cloth geometry and grid texture written')
