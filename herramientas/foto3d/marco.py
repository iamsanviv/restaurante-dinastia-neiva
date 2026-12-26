# pasa la malla al marco del plato: z arriba, centro en 0, radio 1
import numpy as np,pycolmap,trimesh,sys
from scipy.optimize import least_squares
r=pycolmap.Reconstruction('bur/und/sparse');C=np.array([i.projection_center() for i in r.images.values()]);D=np.array([i.cam_from_world().matrix()[2,:3] for i in r.images.values()])
A=sum(np.eye(3)-np.outer(d,d) for d in D);o=np.linalg.solve(A,sum((np.eye(3)-np.outer(d,d))@c for c,d in zip(C,D)))
n=np.linalg.svd(C-C.mean(0))[2][2];n=n if n@(C.mean(0)-o)>0 else -n
x=C[0]-o;x-=x@n*n;x/=np.linalg.norm(x);M=np.stack([x,np.cross(n,x),n])
m=trimesh.load('bur/und/u1.glb',force='mesh',process=False);V=(m.vertices-o)@M.T
if '--raw' in sys.argv: print(o,V.min(0),V.max(0))
az=np.degrees(np.unwrap([np.arctan2(*((c-o)@M.T)[1::-1]) for c in sorted(C.tolist(),key=lambda c:0)] ));cc=(C-o)@M.T;print('elev',np.degrees(np.arctan2(cc[:,2],np.hypot(cc[:,0],cc[:,1]))).round().tolist()[:4],'az',np.degrees(np.arctan2(cc[:,1],cc[:,0])).round().tolist())
uv=m.visual.uv;np.savez('bur/m.npz',V=V,F=m.faces,uv=uv,C=cc,o=o,M=M);print(V.shape,uv.shape,cc.mean(0),V.min(0),V.max(0))
