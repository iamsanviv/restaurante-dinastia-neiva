import sys,numpy as np,trimesh
sal=sys.argv[1];q=np.load(sal+'.npz');V2,F2,uv,vn=q['V'],q['F'],q['uv'],q['n']
from PIL import Image
u=uv.copy();u[:,1]=1-u[:,1];g=trimesh.Trimesh(V2[:,[0,2,1]]*[1,1,-1],F2,vertex_normals=vn[:,[0,2,1]]*[1,1,-1],process=False,visual=trimesh.visual.TextureVisuals(uv=u,material=trimesh.visual.material.PBRMaterial(baseColorTexture=Image.open(sal+'.jpg'),metallicFactor=0,roughnessFactor=1)));g.export(sal+'.glb')
