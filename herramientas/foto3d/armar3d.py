import numpy as np,trimesh,cv2
from scipy.ndimage import gaussian_filter,distance_transform_edt,median_filter
p=np.load('bur/p.npz');V,F,pr,rb=p['V'],p['F'],p['pr'],p['rb'];NT,NR=360,80
z=np.load('bur/m2.npz');np.savez('bur/m.npz',o=z['o'],M=z['M'])
r=np.hypot(V[:,0],V[:,1]);th=np.arctan2(V[:,1],V[:,0])%(2*np.pi);rc=(rb[1:]+rb[:-1])/2
base=np.interp(r,rc[24:51],pr[24:51]) # plato visible
ti=(th/(2*np.pi)*NT).astype(int)%NT
Rm=np.full(NT,np.nan)
for i in range(NT):
    k=(np.abs((ti-i+NT//2)%NT-NT//2)<=1)&(np.abs(V[:,2]-base)<.07)&(r<1.42)
    if k.sum()>15:Rm[i]=np.percentile(r[k],98)
Rm[~(np.abs(Rm-np.nanmedian(Rm))<.07)]=np.nan;x=np.arange(NT);ok=~np.isnan(Rm);Rm=np.interp(x,x[ok],Rm[ok],period=NT);f=np.fft.rfft(Rm);f[26:]=0;f[6:26]*=.35;Rm=np.fft.irfft(f,NT)*.992
print('radio',Rm.min().round(3),Rm.max().round(3),'medido',ok.mean().round(2))
# altura del plato en polares
H=np.full((NR,NT//4),np.nan);ri=(r/1.4*NR).astype(int);tj=ti//4;pl=np.abs(V[:,2]-base)<.035
for a in range(NR):
    for b in range(NT//4):
        k=pl&(ri==a)&(tj==b)
        if k.sum()>4:H[a,b]=np.median(V[k,2])
Rg=(np.arange(NR)+.5)/NR*1.4;B0=np.interp(Rg,rc[24:51],pr[24:51]);D=np.where(np.isnan(H),0,H-B0[:,None]);w=(~np.isnan(H)).astype(float)
G=lambda a:gaussian_filter(a,(2.5,3),mode=('nearest','wrap'));D=G(D)/(G(w)+.05);HH=B0[:,None]+D
from scipy.interpolate import RegularGridInterpolator
I=RegularGridInterpolator((Rg,np.arange(-1,NT//4+1)*4.+2),np.c_[HH[:,-1:],HH,HH[:,:1]],bounds_error=False,fill_value=None)
alt=lambda r,t:I(np.c_[np.clip(r,Rg[0],1.36),(t%(2*np.pi))/(2*np.pi)*NT])
# plato: cara de arriba, labio y reverso
s=np.r_[np.linspace(0,1,70)];ta=np.arange(NT)/NT*2*np.pi;A=[];
for q in s: rr=q*Rm;A.append(np.c_[rr*np.cos(ta),rr*np.sin(ta),alt(rr,ta)])
top=A[-1]
for q,dz in((1.006,-.012),(1.0,-.03),(.93,-.055),(.75,-.1),(.5,-.15),(.46,-.19),(.42,-.19),(0,-.18)):
    rr=q*Rm;zz=(alt(np.full(NT,q)*Rm,ta) if q>.45 else np.full(NT,B0[24:50].min()))*(1 if q>.6 else 1)+dz;A.append(np.c_[rr*np.cos(ta),rr*np.sin(ta),zz])
PV=np.concatenate(A);n=len(A);i,j=np.meshgrid(np.arange(n-1),np.arange(NT),indexing='ij');a=i*NT+j;b=i*NT+(j+1)%NT;PF=np.concatenate([np.stack([a,a+NT,b+NT],-1).reshape(-1,3),np.stack([a,b+NT,b],-1).reshape(-1,3)])
# comida
hv=V[:,2]-alt(r,th);food=(hv>.022)&(r<1.36)&(V[:,2]<.75);food|=(r<.62)&(hv>-.02)&(V[:,2]<.75)
from scipy.spatial import cKDTree
q=np.load('bur/m_viejo.npz');T=cv2.imread('bur/und/u1_0.png');h0,w0=T.shape[:2];u=q['uv'];cv=T[np.clip(((1-u[:,1])*h0).astype(int),0,h0-1),np.clip((u[:,0]*w0).astype(int),0,w0-1)].astype(float)
Vw=(q['V']@q['M']+q['o']-z['o'])@z['M'].T;d,ix=cKDTree(Vw).query(V,k=5);cb=np.median(cv[ix],1);B,Gg,Rr=cb.T
calido=(Rr>B+18)&(Gg>.5*Rr)&(d[:,0]<.05)
RT=np.interp(th,ta,Rm,period=2*np.pi)
frio=~((Rr>B+18)&(Gg>.42*Rr)&(d[:,0]<.05));rojo=(Gg<.5*Rr)&(Rr>B+18)
food&=~((r>.62)&frio&(hv<.09));food&=~((r>.9*RT)&(frio|rojo));food&=r<RT*.97
import scipy.sparse as sp
E_=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);Ad=sp.coo_matrix((np.ones(len(E_)),(E_[:,0],E_[:,1])),shape=(len(V),)*2).tocsr();Ad=((Ad+Ad.T)>0).astype(np.float32);gr=np.asarray(Ad.sum(1)).ravel()+1e-6
lim=(r<RT*.97)&(hv>.012)&(V[:,2]<.75)
for _ in range(8):food=((Ad@food.astype(np.float32))/gr>.5)&lim|(food&(r<.62))
fk=food[F].all(1);m=trimesh.Trimesh(V,F[fk],process=False);cc=trimesh.graph.connected_components(m.face_adjacency,nodes=np.arange(len(m.faces)),min_len=400)
print('piezas',[(len(c),m.triangles_center[c].mean(0).round(2).tolist(),m.triangles_center[c].ptp(0).max().round(2) if hasattr(np.ndarray,'ptp') else np.ptp(m.triangles_center[c],0).max().round(2)) for c in sorted(cc,key=len,reverse=True)[:14]])
cc=[c for c in cc if np.hypot(*m.triangles_center[c].mean(0)[:2])<1.2];ff=m.faces[np.concatenate(cc)];FV=V.copy()
ed=trimesh.Trimesh(V,ff,process=False);bo=ed.edges_sorted[trimesh.grouping.group_rows(ed.edges_sorted,require_count=1)];bv=np.unique(bo);bv=bv[(V[bv,2]-alt(r[bv],th[bv])<.045)&(r[bv]<RT[bv])];FV[bv,2]=np.minimum(FV[bv,2],alt(r[bv],th[bv])-.012)
X=np.concatenate([PV,FV]);Y=np.concatenate([PF,ff+len(PV)]);M=trimesh.Trimesh(X,Y,process=False);M.remove_unreferenced_vertices();np.savez('bur/lim.npz',Rm=Rm,Rg=Rg,HH=HH,V=M.vertices,F=M.faces);print('caras plato',len(PF),'comida',len(ff))
