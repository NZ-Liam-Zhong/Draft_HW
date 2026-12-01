from pathlib import Path
import math, json
import numpy as np
import trimesh as tm
from PIL import Image, ImageDraw
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, Gf, Sdf
ROOT=Path.cwd()/ 'assets';ROOT.mkdir(exist_ok=True)
WHITE=(.86,.85,.80); RIM=(.78,.78,.73); GREEN=(.34,.51,.09);METAL=(.45,.48,.47); BLACK=(.025,.028,.025);YELLOW=(.95,.52,.006)
def box(size,at=(0,0,0)):
 m=tm.creation.box(extents=size);m.apply_translation(at);return m
def cyl(r,h,at=(0,0,0),axis=(0,0,1),n=64):
 m=tm.creation.cylinder(radius=r,height=h,sections=n);m.apply_transform(tm.geometry.align_vectors([0,0,1],axis));m.apply_translation(at);return m
def sphere(r,at,scale=(1,1,1)):
 m=tm.creation.icosphere(subdivisions=2,radius=r);m.apply_scale(scale);m.apply_translation(at);return m
def ring(r0,r1,z0,z1,n=96):
 # annulus with vertical walls
 v=[]
 for z,r in [(z0,r0),(z0,r1),(z1,r0),(z1,r1)]:
  for a in np.linspace(0,2*np.pi,n,endpoint=False):v.append([r*np.cos(a),r*np.sin(a),z])
 f=[]
 for a,b in [(0,n),(2*n,3*n),(0,2*n),(n,3*n)]:
  for i in range(n):
   j=(i+1)%n;f.extend([[a+i,a+j,b+j],[a+i,b+j,b+i]])
 return tm.Trimesh(v,f,process=False)
def tube(points,r=.0006):
 meshes=[]
 for a,b in zip(points[:-1],points[1:]):
  a=np.array(a);b=np.array(b);meshes.append(cyl(r,np.linalg.norm(b-a),(a+b)/2,b-a,n=8))
 return tm.util.concatenate(meshes)
def obj(name,parts):
 # write one material per color, sections merged by material
 groups={}
 for mesh,color in parts:groups.setdefault(tuple(color),[]).append(mesh)
 lines=['mtllib '+name+'.mtl']; mats=[];offset=1
 for j,(color,meshes) in enumerate(groups.items()):
  m=tm.util.concatenate(meshes);lines+=['o part_'+str(j),'usemtl mat_'+str(j)]
  lines += ['v %.8f %.8f %.8f'%tuple(v) for v in m.vertices]
  lines += ['f %d %d %d'%tuple(f+offset) for f in m.faces];offset+=len(m.vertices)
  mats+=['newmtl mat_'+str(j),'Kd '+' '.join(map(str,color)),'Ka 0 0 0','Ks 0.1 0.1 0.1','Ns 20']
 (ROOT/(name+'.obj')).write_text('\n'.join(lines)+'\n');(ROOT/(name+'.mtl')).write_text('\n'.join(mats)+'\n')
def proxy(name,meshes):
 paths=[]
 for i,m in enumerate(meshes):
  p=ROOT/f'{name}_col_{i:02d}.obj';m.export(p);paths.append(str(p))
 return paths
def shell():
 p=[(cyl(.075,.0025,(0,0,.00125)),WHITE),(ring(.073,.075,0,.014),WHITE)]
 # screw bosses and moulded ribs
 for angle in [45,135,225,315]:
  a=np.radians(angle);x=.063*np.cos(a);y=.063*np.sin(a)
  p.extend([(ring(.0012,.0028,.0025,.010,32).apply_translation([x,y,0]),WHITE),(cyl(.0011,.0003,(x,y,.0101)),(.22,.24,.22))])
 for y in [-.044,.044]:
  p.append((box((.045,.004,.005),(0,y,.005)),WHITE))
  for x in [-.02,0,.02]:p.append((box((.002,.009,.003),(x,y,.004)),WHITE))
 for a in np.linspace(0,2*np.pi,16,endpoint=False):
  x,y=.070*np.cos(a),.070*np.sin(a);m=box((.004,.0016,.007),(x,y,.006));m.apply_transform(tm.transformations.rotation_matrix(a,[0,0,1],point=[x,y,0]));p.append((m,WHITE))
 # battery, contacts, circuit board, USB port, copper electrode
 p.extend([(cyl(.009,.065,(.006,-.004,.012),axis=(0,1,0)),(.57,.22,.43)),(cyl(.0065,.001,(.006,.029,.012),axis=(0,1,0)),METAL),(box((.034,.031,.0015),(.050,.003,.008)),(.018,.20,.105)),(box((.006,.012,.005),(.069,.009,.010)),METAL),(box((.001,.009,.0025),(.0722,.009,.010)),BLACK),(box((.013,.014,.0005),(-.037,-.003,.0029)),(.34,.115,.045))])
 # mounted PCB parts
 rng=np.random.default_rng(6)
 for i in range(25):
  x=rng.uniform(.036,.061);y=rng.uniform(-.008,.015)
  p.append((box((.0022,.0012,.0012),(x,y,.0094)),(.12,.13,.10) if i%3 else (.60,.62,.55)))
 for x,y,sx,sy in [(.049,.001,.006,.007),(.060,-.004,.004,.004),(.039,.011,.004,.006)]:p.append((box((sx,sy,.0015),(x,y,.010)),BLACK))
 for i in range(14):
  x=.035+i*.002;p.append((box((.0005,.024,.0001),(x,.003,.0089)),(.10,.43,.24)))
 p.append((box((.017,.037,.002),(.072,0,.0035)),WHITE))
 return p
parts=shell();obj('housing',parts)
# flat protective flap with stitched border and slotted strap
flap=[(cyl(.062,.003,(0,0,.0015)),(.83,.82,.76)),(ring(.061,.062,0,.0035),(.72,.71,.67))]
# strap extends towards negative x; actual opening near tip
flap.extend([(box((.063,.029,.003),(-.092,0,.0015)),WHITE),(box((.016,.004,.003),(-.131,.0125,.0015)),WHITE),(box((.016,.004,.003),(-.131,-.0125,.0015)),WHITE),(box((.004,.021,.003),(-.141,0,.0015)),WHITE),(box((.003,.021,.003),(-.122,0,.0015)),WHITE)])
for a in np.linspace(0,2*np.pi,130,endpoint=False):
 x,y=.060*np.cos(a),.060*np.sin(a);m=box((.0009,.00035,.0002),(x,y,.0036));m.apply_transform(tm.transformations.rotation_matrix(a+np.pi/2,[0,0,1],point=[x,y,0]));flap.append((m,(.59,.58,.54)))
obj('folding_cover',flap)
# create articulated USD with visual groups and primitive contact proxies
stage=Usd.Stage.CreateNew(str(ROOT/'device.usda'));UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z);UsdGeom.SetStageMetersPerUnit(stage,1.)
root=UsdGeom.Xform.Define(stage,'/Device');stage.SetDefaultPrim(root.GetPrim());UsdPhysics.ArticulationRootAPI.Apply(root.GetPrim())
matcache={}
def material(color):
 key=tuple(color)
 if key in matcache:return matcache[key]
 path='/Device/Materials/m'+str(len(matcache));m=UsdShade.Material.Define(stage,path);s=UsdShade.Shader.Define(stage,path+'/shader');s.CreateIdAttr('UsdPreviewSurface');s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.55);m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');matcache[key]=m;return m
def visual_body(name,parts,position,mass):
 path='/Device/'+name;b=UsdGeom.Xform.Define(stage,path);b.AddTranslateOp().Set(Gf.Vec3d(*position));UsdPhysics.RigidBodyAPI.Apply(b.GetPrim());ma=UsdPhysics.MassAPI.Apply(b.GetPrim());ma.CreateMassAttr(mass)
 groups={}
 for mesh,color in parts:groups.setdefault(tuple(color),[]).append(mesh)
 for i,(color,meshes) in enumerate(groups.items()):
  mesh=tm.util.concatenate(meshes);um=UsdGeom.Mesh.Define(stage,path+'/visual_'+str(i));um.CreatePointsAttr(mesh.vertices.tolist());um.CreateFaceVertexCountsAttr([3]*len(mesh.faces));um.CreateFaceVertexIndicesAttr(mesh.faces.reshape(-1).tolist());um.CreateSubdivisionSchemeAttr('none');UsdShade.MaterialBindingAPI.Apply(um.GetPrim()).Bind(material(color))
 return path
def collider_box(body,name,size,at):
 c=UsdGeom.Cube.Define(stage,body+'/'+name);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*at));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdPhysics.CollisionAPI.Apply(c.GetPrim());c.CreatePurposeAttr('guide')
def collider_cyl(body,name,r,h,at):
 c=UsdGeom.Cylinder.Define(stage,body+'/'+name);c.CreateRadiusAttr(r);c.CreateHeightAttr(h);c.CreateAxisAttr('Z');c.AddTranslateOp().Set(Gf.Vec3d(*at));UsdPhysics.CollisionAPI.Apply(c.GetPrim());c.CreatePurposeAttr('guide')
a=visual_body('shell',parts,(0,0,0),.19);b=visual_body('flap',flap,(-.140,0,0),.07)
collider_cyl(a,'floor',.075,.0025,(0,0,.00125))
for i,ang in enumerate(np.linspace(0,2*np.pi,32,endpoint=False)):
 x,y=.074*np.cos(ang),.074*np.sin(ang)
 c=UsdGeom.Cube.Define(stage,a+'/rim_'+str(i));c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(x,y,.008));c.AddRotateZOp().Set(float(np.degrees(ang)));c.AddScaleOp().Set(Gf.Vec3f(.002,.0146,.012));UsdPhysics.CollisionAPI.Apply(c.GetPrim());c.CreatePurposeAttr('guide')
collider_box(a,'battery_contact',(.018,.065,.018),(.006,-.004,.012));collider_box(a,'board_contact',(.034,.031,.004),(.050,.003,.008));collider_box(a,'port_contact',(.011,.037,.006),(.074,0,.0035))
collider_cyl(b,'flap_contact',.062,.003,(0,0,.0015));collider_box(b,'strap_contact',(.085,.029,.003),(-.102,0,.0015))
j=UsdPhysics.RevoluteJoint.Define(stage,'/Device/cover_hinge');j.CreateBody0Rel().SetTargets([a]);j.CreateBody1Rel().SetTargets([b]);j.CreateAxisAttr('Y');j.CreateLocalPos0Attr(Gf.Vec3f(-.073,0,.003));j.CreateLocalPos1Attr(Gf.Vec3f(.067,0,.003));j.CreateLowerLimitAttr(0.);j.CreateUpperLimitAttr(175.);stage.GetRootLayer().Save()
# rear shell detached, detailed screw wells and ribs
rear=[(cyl(.072,.002,(0,0,.001)),WHITE),(ring(.0705,.072,.002,.0075),WHITE)]
for x in [-.045,.045]:
 for y in [-.043,.043]:rear.append((ring(.0015,.003,.002,.010,24).apply_translation([x,y,0]),WHITE))
for y in [-.037,.037]:
 rear.append((box((.046,.005,.006),(0,y,.005)),WHITE))
 for x in np.linspace(-.02,.02,5):rear.append((box((.0018,.010,.004),(x,y,.004)),WHITE))
rear.append((ring(.0021,.0033,.002,.016,32).apply_translation([-.045,0,0]),WHITE))
for y in np.linspace(-.026,.026,5):rear.append((box((.004,.004,.004),(.069,y,.004)),WHITE))
obj('rear_cover',rear);proxy('rear_cover',[cyl(.072,.002,(0,0,.001))]+[box((.003,.012,.006),(.071*np.cos(a),.071*np.sin(a),.005)) for a in np.linspace(0,2*np.pi,24,endpoint=False)])
# green bowl lathed profile, thick smooth sides, flat bottom
profile=np.array([[0,0],[.031,0],[.036,.003],[.047,.010],[.064,.023],[.082,.041],[.093,.055],[.092,.057],[.089,.055],[.079,.043],[.061,.026],[.045,.014],[.033,.006],[0,.006]])
bowl=tm.creation.revolve(profile,sections=96);obj('screw_bowl',[(bowl,GREEN)])
cols=[cyl(.035,.006,(0,0,.003))]
for i,a in enumerate(np.linspace(0,2*np.pi,24,endpoint=False)):
 # tapered walls as convex trapezoid prism, radial bands
 for r0,r1,z0,z1 in [(.034,.049,.004,.016),(.048,.069,.014,.033),(.068,.092,.031,.057)]:
  da=np.pi/24*1.03;verts=[]
  for r,z in [(r0,z0),(r0+.003,z0),(r1,z1),(r1+.003,z1)]:
   for an in [a-da,a+da]:verts.append([r*np.cos(an),r*np.sin(an),z])
  cols.append(tm.convex.convex_hull(np.array(verts)))
proxy('screw_bowl',cols)
# screwdrivers lie along y with shafts pointing farward
p=[(box((.014,.061,.014),(0,-.021,.007)),YELLOW),(box((.015,.012,.015),(0,.015,.0075)),BLACK),(cyl(.002,.068,(0,.055,.007),axis=(0,1,0),n=20),METAL),(box((.004,.012,.001),(0,.094,.007)),METAL)]
obj('screwdriver',p);proxy('screwdriver',[box((.014,.074,.014),(0,-.015,.007)),box((.004,.080,.003),(0,.062,.007))])
p=[(box((.017,.109,.012),(0,-.008,.006)),YELLOW),(cyl(.0032,.043,(0,.067,.006),axis=(0,1,0),n=16),METAL),(box((.008,.019,.0006),(0,-.026,.0123)),BLACK),(box((.005,.015,.0007),(0,-.026,.0127)),(.21,.24,.17)),(box((.009,.004,.0008),(0,-.052,.0125)),BLACK)]
obj('voltage_tester',p);proxy('voltage_tester',[box((.017,.110,.012),(0,-.008,.006)),box((.0064,.045,.004),(0,.067,.006))])
p=[(box((.018,.065,.014),(0,-.025,.007)),YELLOW),(box((.011,.047,.0015),(0,.030,.004)),METAL)]
obj('utility_tool',p);proxy('utility_tool',[box((.018,.065,.014),(0,-.025,.007)),box((.011,.047,.0015),(0,.030,.004))])
# cotton swab, rigid tool with white spun cotton tips visual
p=[(cyl(.00075,.067,(0,0,.0021),axis=(0,1,0),n=12),(.66,.46,.22))]
for y in [-.035,.035]:p.append((sphere(.0021,(0,y,.0021),scale=(1,3.0,1)),(.91,.90,.84)))
obj('cotton_swab',p);proxy('cotton_swab',[box((.0032,.081,.0042),(0,0,.0021))])
# screws with head and thread detail
p=[(cyl(.0011,.009,(0,0,.0016),axis=(0,1,0),n=16),METAL),(cyl(.0022,.0015,(0,-.005,.0016),axis=(0,1,0),n=24),METAL)]
for y in np.linspace(-.003,.004,8):p.append((cyl(.00135,.00035,(0,y,.0016),axis=(0,1,0),n=16),(.40,.43,.42)))
obj('screw',p);proxy('screw',[box((.0044,.011,.0032),(0,-.0005,.0016))])
# printed table cover procedural, not copied photograph
im=Image.new('RGB',(1024,1024),(218,219,213));d=ImageDraw.Draw(im)
for k in range(0,1024,128):
 d.line((k,0,k,1024),fill=(42,45,42),width=5);d.line((0,k,1024,k),fill=(42,45,42),width=5)
im.save(ROOT/'grid.png')
print('generated',len(list(ROOT.iterdir())),'assets')
