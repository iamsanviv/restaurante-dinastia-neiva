# uso: hornear.py <entrada.npz V F en marco plato> <salida> <caras> <lado>
import numpy as np,xatlas,cv2,pycolmap,trimesh,fast_simplification,sys,time
from trimesh.ray.ray_pyembree import RayMeshIntersector
ent,sal,nf,N=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);t0=time.time()
z=np.load('bur/m.npz');o,M=z['o'],z['M'];e=np.load(ent);V,F=e['V'].astype(np.float32),e['F'].astype(np.uint32)
if len(F)>nf:V,F=fast_simplification.simplify(V,F,target_reduction=1-nf/len(F))
vm,F2,uv=xatlas.parametrize(V.astype(np.float32),F.astype(np.uint32));V2=V[vm];print('uv',V2.shape,F2.shape,round(time.time()-t0),flush=True)
m=trimesh.Trimesh(V,F,process=False);vn=m.vertex_normals[vm]
# atlas: posición y normal por texel
import numba as nb
@nb.njit(cache=True)
def ras(uv,F,A,N):
    k=A.shape[1];O=np.zeros((N,N,k),np.float32);K=np.zeros((N,N),np.uint8)
    for f in F:
        a,b,c=uv[f[0]]*N,uv[f[1]]*N,uv[f[2]]*N;d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(d)<1e-12:continue
        for y in range(max(0,int(min(a[1],b[1],c[1])-1)),min(N,int(max(a[1],b[1],c[1])+2))):
            for x in range(max(0,int(min(a[0],b[0],c[0])-1)),min(N,int(max(a[0],b[0],c[0])+2))):
                px=x+.5;py=y+.5;v=((px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1]))/d;w=((b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]))/d;u=1-v-w;g=-.02
                if u<g or v<g or w<g:continue
                K[y,x]=1
                for j in range(k):O[y,x,j]=u*A[f[0],j]+v*A[f[1],j]+w*A[f[2],j]
    return O,K
O,K=ras(uv.astype(np.float64),F2.astype(np.int64),np.hstack([V2,vn]).astype(np.float64),N);q=K>0;P=O[q][:,:3];n=O[q][:,3:];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
r=pycolmap.Reconstruction('bur/und/sparse');ri=RayMeshIntersector(m);Im=sorted([i for i in r.images.values() if i.has_pose],key=lambda i:i.name)[::2 if len(sys.argv)>5 else 1]
W=np.zeros((len(Im),len(P)),np.float32);Co=np.zeros((len(Im),len(P),3),np.uint8);Pw=P@M+o
for j,i in enumerate(Im):
    c=r.cameras[i.camera_id];T=i.cam_from_world().matrix();X=Pw@T[:,:3].T+T[:,3];x=X[:,0]/X[:,2]*c.focal_length_x+c.principal_point_x;y=X[:,1]/X[:,2]*c.focal_length_y+c.principal_point_y
    d=(i.projection_center()-o)@M.T-P;d/=np.linalg.norm(d,axis=1)[:,None];co=(d*n).sum(1);ok=np.flatnonzero((co>.12)&(x>4)&(y>4)&(x<c.width-5)&(y<c.height-5))
    h=ri.intersects_any(P[ok]+n[ok]*.006+d[ok]*.006,d[ok]);ok=ok[~h]
    im=cv2.imread('bur/und/images/'+i.name);L=-(-len(ok)//1000)*1000;g=lambda a:np.resize(a[ok].astype(np.float32)-.5,L).reshape(-1,1000);Co[j,ok]=cv2.remap(im,g(x),g(y),cv2.INTER_LINEAR).reshape(-1,3)[:len(ok)];W[j,ok]=co[ok]
print('vistas',len(Im),'sin ver %.1f%%'%(100*(W.max(0)==0).mean()),round(time.time()-t0),flush=True)
# mediana ponderada de luminancia para quitar reflejos, luego promedio muy selectivo
lum=Co.astype(np.float32)@np.array([.11,.59,.3],np.float32);B=20;out=np.zeros((len(P),3),np.float32)
for a in range(0,len(P),200000):
    s=slice(a,a+200000);w=W[:,s];l=lum[:,s];od=np.argsort(np.where(w>0,l,1e9),0);cw=np.cumsum(np.take_along_axis(w,od,0),0);k=(cw>=cw[-1]*.42).argmax(0);md=np.take_along_axis(l,od,0)[k,np.arange(l.shape[1])]
    g=(w/(w.max(0)+1e-9))**14*np.exp(-((l-md)/14)**2)*(w>0)+1e-9*w;out[s]=(Co[:,s]*g[...,None]).sum(0)/(g.sum(0)[:,None]+1e-20)
# plato: fuera el fondo que se cuela en el borde
from scipy.interpolate import RegularGridInterpolator as RI
NT=len(e['Rm']);HH=e['HH'];nt=HH.shape[1];rr=np.hypot(P[:,0],P[:,1]);tt=np.arctan2(P[:,1],P[:,0])%(2*np.pi)
I=RI((e['Rg'],(np.arange(-1,nt+1)+.5)*NT/nt),np.c_[HH[:,-1:],HH,HH[:,:1]],bounds_error=False,fill_value=None);hp=I(np.c_[np.clip(rr,.02,1.36),tt/(2*np.pi)*NT]);RT=np.interp(tt,np.arange(NT)/NT*2*np.pi,e['Rm'],period=2*np.pi)
pl=np.abs(P[:,2]-hp)<.015;bajo=P[:,2]<hp-.02;ver=W.max(0)>0;B_,G_,R_=out.T;teal=(G_>R_+6)&(B_>R_+2)&(G_>70)
an=pl&(rr>.6)&(rr<.9*RT)&teal&ver;cm=np.median(out[an],0);print('color plato',cm.round())
rn=rr/RT;PR,PT=300,1800;gi=np.clip((rn*PR).astype(int),0,PR-1);gj=(tt/(2*np.pi)*PT).astype(int)%PT
okk=pl&ver&(rn>.55)&(teal|((rn<.9)&(G_>R_-4)&(G_>90)))
S_=np.zeros((PR,PT,3));N_=np.zeros((PR,PT));np.add.at(S_,(gi[okk],gj[okk]),out[okk]);np.add.at(N_,(gi[okk],gj[okk]),1);g=(N_>0).astype(np.uint8)
g=cv2.morphologyEx(np.hstack([g]*3),cv2.MORPH_CLOSE,np.ones((5,7),np.uint8))[:,PT:2*PT];C_=S_/np.maximum(N_,1)[...,None];f8=np.clip(C_,0,255).astype(np.uint8);f8=cv2.inpaint(f8,((N_==0)&(g>0)).astype(np.uint8),3,cv2.INPAINT_TELEA)
bd=g[165:];g2=cv2.erode(np.hstack([g]*3),np.ones((5,9),np.uint8))[:,PT:2*PT]  # banda exterior
L_=cv2.GaussianBlur(np.hstack([f8*g[...,None]]*3).astype(np.float32),(0,0),45)[:,PT:2*PT]/(cv2.GaussianBlur(np.hstack([g]*3).astype(np.float32),(0,0),45)[:,PT:2*PT,None]+1e-3)
fill=f8.astype(np.float32).copy();fal=g2==0
for de in sorted([d for d in range(-PT//2,PT//2,37) if abs(d)>30],key=abs):
    src=np.roll(g2,de,1)>0;k=fal&src
    if k.any():fill[k]=np.clip(np.roll(f8,de,1).astype(np.float32)-np.roll(L_,de,1)*.8+np.where(g[...,None]>0,L_,np.roll(L_,de,1))*.8,0,255)[k];fal&=~k
print('borde copiado',(g2[165:]==0).mean().round(2),'sin fuente',fal[165:].mean().round(3))
al=cv2.GaussianBlur((np.hstack([g2]*3)==0).astype(np.float32),(0,0),3)[:,PT:2*PT]
mal=pl&(rn>.55)&~((np.abs(P[:,2]-hp)<.015)&(rn<.55));w_=np.where(okk,al[gi,gj],1.)[:,None];lej=((R_>B_+16)|(lum.max(0)*0+out.max(1)<95))&ver&(rn<.94)
mal&=~lej;out[mal]=(out*(1-w_)+cv2.remap(fill,(tt/(2*np.pi)*PT).astype(np.float32).reshape(-1,1)[:0],np.zeros((0,1),np.float32),1)[0] if False else out*(1-w_)+fill[gi,gj]*w_)[mal];W[0,mal]=1
b2=bajo&(rr>.45);out[b2]=cm*np.clip(.92-(hp[b2]-P[b2,2])*4,.3,.9)[:,None];W[0,b2]=1
A=np.zeros((N,N,3),np.uint8);A[q]=np.clip(out,0,255);ns=np.zeros((N,N),np.uint8);ns[q]=W.max(0)==0
fal=((K==0)|(ns>0)).astype(np.uint8);sm=cv2.resize(A,(N//4,N//4),interpolation=cv2.INTER_NEAREST);fs=cv2.resize(fal,(N//4,N//4),interpolation=cv2.INTER_NEAREST);sm=cv2.inpaint(sm,fs,4,cv2.INPAINT_TELEA);A[fal>0]=cv2.resize(sm,(N,N))[fal>0]
cv2.imwrite(sal+'.jpg',A,[1,90]);np.savez(sal+'.npz',V=V2,F=F2,uv=uv,n=vn)
