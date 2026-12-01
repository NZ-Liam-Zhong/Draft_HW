import cv2,numpy as np,json
K=np.array(json.load(open('ref/camera.json'))['K_rgb'])
obj=[];pix=[]
for j,(a,b) in enumerate([(435,-.087),(523,-.089),(614,-.092),(706,-.097)]):
 for i,c in enumerate([64,176,284,393,502,610]):
  # vertical x=c+.069*y
  y=(a+b*c)/(1-b*.069);x=c+.069*y
  obj.append([(i-3)*.05,(2-j)*.05,0]);pix.append([x,y])
obj=np.array(obj,dtype=float);pix=np.array(pix,dtype=float)
_,rv,tv=cv2.solvePnP(obj,pix,K,None)
R=cv2.Rodrigues(rv)[0]; eye=-R.T@tv[:,0]; C=R.T
# invert pixel ray onto plane

def plane(p,z=0):
 ray=C@np.linalg.inv(K)@np.array([*p,1]);return eye+(z-eye[2])/ray[2]*ray
origin=plane((1070,625));eye_rel=eye-origin
print('eye relative',eye_rel,'R camera to world',C,'origin',origin)
print('reproj error',np.linalg.norm(cv2.projectPoints(obj,rv,tv,K,None)[0][:,0]-pix,axis=1).mean())
positions={}
for name,p,z in [('housing',(1070,625),.012),('rear_cover',(846,347),.006),('flap',(801,642),.006),('bowl',(1070,105),.04),('wipe',(1233,310),.004),('screwdriver',(1315,435),.008),('tester',(1370,327),.008),('packet',(1478,30),.025),('spare_tool',(1625,125),.008),('swab',(1220,527),.014)]:
 positions[name]=(plane(p,z)-origin).tolist();print(name,positions[name])
q=cv2.Rodrigues(C)[0]
from scipy.spatial.transform import Rotation
out={'eye':(eye_rel+[0,0,.75]).tolist(),'rotation':Rotation.from_matrix(C).as_quat().tolist(),'positions':positions,'origin':origin.tolist(),'plane_R':C.tolist()}
json.dump(out,open('assets/calibration.json','w'),indent=2)
