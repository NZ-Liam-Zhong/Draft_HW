import cv2,numpy as np,json
from scipy.spatial.transform import Rotation
K=np.array(json.load(open('ref/camera.json'))['K_rgb'])
vs=[(65,.067),(177,.067),(289,.071),(394,.073),(499,.077),(600,.087),(710,.083),(811,.091),(914,.094),(1016,.101),(1120,.102),(1221,.105),(1327,.105),(1428,.102),(1522,.119),(1620,.122),(1717,.128),(1814,.131)]
hs=[(84,-.074),(170,-.077),(258,-.085),(343,-.084),(433,-.086),(523,-.091),(612,-.093),(704,-.097),(794,-.100),(884,-.103),(975,-.106)]
obj=[];pix=[]
for j,(a,b) in enumerate(hs):
 for i,(c,s) in enumerate(vs):
  if (i>5 and i<14 and j>2) or (i>7 and j<2):continue
  y=(a+b*c)/(1-b*s);x=c+s*y
  obj.append([(i-9)*.05,(6-j)*.05,0]);pix.append([x,y])
obj=np.array(obj,float);pix=np.array(pix,float)
_,rv,tv=cv2.solvePnP(obj,pix,K,None);R=cv2.Rodrigues(rv)[0];eye=-R.T@tv[:,0];C=R.T

def plane(p,z=0):
 ray=C@np.linalg.inv(K)@np.array([*p,1]);return eye+(z-eye[2])/ray[2]*ray
origin=plane((1070,625));eye_rel=eye-origin
print('eye',eye_rel,'angles',Rotation.from_matrix(C).as_euler('xyz',degrees=True),'error',np.linalg.norm(cv2.projectPoints(obj,rv,tv,K,None)[0][:,0]-pix,axis=1).mean())
positions={}
for name,p,z in [('housing',(1070,625),.012),('rear_cover',(846,347),.006),('flap',(801,642),.006),('bowl',(1070,105),.04),('wipe',(1233,310),.004),('screwdriver',(1315,435),.008),('tester',(1370,327),.008),('packet',(1478,30),.025),('spare_tool',(1625,125),.008)]:
 positions[name]=(plane(p,z)-origin).tolist();print(name,positions[name])
json.dump({'eye':(eye_rel+[0,0,.75]).tolist(),'rotation':Rotation.from_matrix(C).as_quat().tolist(),'positions':positions,'origin':origin.tolist(),'plane_R':C.tolist()},open('assets/calibration_full.json','w'),indent=2)
