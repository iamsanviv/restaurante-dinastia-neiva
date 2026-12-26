import numpy as np,cv2,trimesh
from scipy.ndimage import gaussian_filter,gaussian_filter1d,median_filter
e=np.load('bur/e.npz');V=e['V'].copy();F=e['F'];z=np.load('bur/m.npz')
c0=np.array([(390/800-.5)*4.4,(.5-395/800)*4.4]);R0=1.33;Rt=np.eye(3);t=np.r_[c0,0]
V-=t
for it in range(4):
    r=np.hypot(V[:,0],V[:,1])/R0;th=np.arctan2(V[:,1],V[:,0]);A=[];
    for a in np.linspace(-np.pi,np.pi,72,endpoint=False):
        k=(np.abs((th-a+np.pi)%(2*np.pi)-np.pi)<.05)&(r>.72)&(r<.9)&(np.abs(V[:,2]+.1)<.45)
        if k.sum()>20:A.append([*np.median(V[k,:2],0),np.percentile(V[k,2],55)])
    A=np.array(A);w=np.ones(len(A))
    for _ in range(12):
        G=np.c_[A[:,:2],np.ones(len(A))];co=np.linalg.lstsq(G*w[:,None],A[:,2]*w,rcond=None)[0];w=1/(1+((A[:,2]-G@co)/.03)**2)
    n=np.r_[-co[:2],1];n/=np.linalg.norm(n);x=np.cross([0,1,0],n);x/=np.linalg.norm(x);Q=np.stack([x,np.cross(n,x),n]);V=(V-[0,0,co[2]])@Q.T;Rt=Q@Rt;t=t+0
print('incl',co.round(3))
# marco nuevo respecto al mundo: V = (X-o2)@M2.T ; se despeja por minimos cuadrados
W=e['V'];s=np.random.default_rng(0).choice(len(W),2000);H=np.linalg.lstsq(np.c_[W[s],np.ones(2000)],V[s],rcond=None)[0]
M2=H[:3].T@z['M'];o2=z['o']-(H[3]@M2);np.savez('bur/m2.npz',M=M2,o=o2)
nr,nt=70,240;r=np.hypot(V[:,0],V[:,1]);th=np.arctan2(V[:,1],V[:,0])%(2*np.pi)
rb=np.linspace(0,1.5,nr+1);pr=np.array([np.percentile(V[(r>=a)&(r<b)&(np.abs(V[:,2])<.5),2],30) for a,b in zip(rb,rb[1:])]);print('perfil',pr.round(2).tolist())
np.savez('bur/p.npz',V=V,F=F,pr=pr,rb=rb)
s=800;L=1.6;k=(np.abs(V[:,:2])<L).all(1)&(np.abs(V[:,2])<.8);P=V[k];u=((P[:,:2]+L)/(2*L)*s).astype(int);H=np.full((s,s),-9.);np.maximum.at(H,(s-1-u[:,1],u[:,0]),P[:,2]);a=np.where(H<-8,-.4,H)
im=cv2.applyColorMap((np.clip((a+.35)/.8,0,1)*255).astype(np.uint8),cv2.COLORMAP_TURBO)
for q in(1.,1.2,1.4):cv2.circle(im,(400,400),int(q/(2*L)*s),(255,255,255),1)
cv2.imwrite('alt.png',im)
