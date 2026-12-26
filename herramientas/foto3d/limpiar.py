import numpy as np,trimesh,cv2,sys
z=np.load('bur/m.npz');o,M=z['o'],z['M']
m=trimesh.load('bur/und/me.ply',process=False);V=(m.vertices-o)@M.T;P=V
print('malla',V.shape,m.faces.shape,V.min(0).round(2),V.max(0).round(2))
k=(np.abs(V[:,:2])<2.2).all(1)&(V[:,2]<.7)&(V[:,2]>-.8);P=V[k];s=800;L=2.2
u=((P[:,:2]+L)/(2*L)*s).astype(int);H=np.full((s,s),-9.);np.maximum.at(H,(s-1-u[:,1],u[:,0]),P[:,2])
a=np.where(H<-8,-.8,H);cv2.imwrite('alt.png',cv2.applyColorMap((np.clip((a+.8)/1.4,0,1)*255).astype(np.uint8),cv2.COLORMAP_TURBO));np.savez('bur/e.npz',V=V,F=m.faces)
