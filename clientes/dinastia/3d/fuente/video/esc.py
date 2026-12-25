import pycolmap,numpy as np,cv2
class Esc:
    def __init__(s,n,front,flip=False):
        s.n=n;m=s.m=pycolmap.Reconstruction(f'j/{n}/0');s.im={i.name[2:6+1].replace('.','').replace('f0','') if 0 else int(i.name.split('/f')[1][:4]):i for i in m.images.values() if i.has_pose}
        P=s.P=np.array([p.xyz for p in m.points3D.values() if p.error<1.5 and p.track.length()>=3])
        rng=np.random.default_rng(1);C=np.array([i.projection_center() for i in s.im.values()]);sc=np.median(np.linalg.norm(P-C[0],axis=1))
        best=0
        for _ in range(3000):
            a,b,c=P[rng.choice(len(P),3,False)];nn=np.cross(b-a,c-a);l=np.linalg.norm(nn)
            if l<1e-9:continue
            nn/=l;k=(abs((P-a)@nn)<sc*.004).sum()
            if k>best:best=k;pl=(a,nn)
        a,nn=pl;q=P[abs((P-a)@nn)<sc*.004];c=q.mean(0);nn=np.linalg.svd(q-c)[2][2]
        if (C.mean(0)-c)@nn<0:nn=-nn
        s.set(c,nn,front);s.inl=best/len(P)
    def set(s,c,n,front,R=1.,center=None):
        v=s.im[front].projection_center()-c;z=v-(v@n)*n;z/=np.linalg.norm(z);x=np.cross(n,z)
        s.A=np.stack([x,n,z]);s.c=c;s.R=R
    def recenter(s,x,z,R,y=0):
        s.c=s.c+s.A.T@np.array([x,y,z])*s.R;s.R=s.R*R
    def proj(s,i,X): # X mundo plato (...,3)
        X=np.asarray(X,float);sh=X.shape[:-1];W=s.c+(X.reshape(-1,3)*s.R)@s.A
        im=s.im[i];T=im.cam_from_world().matrix();p=W@T[:,:3].T+T[:,3];cam=s.m.cameras[im.camera_id];f,cx,cy,k=cam.params
        u=p[:,:2]/p[:,2:];r=(u**2).sum(1,keepdims=True);u=u*(1+k*r);return (u*f+[cx,cy]).reshape(*sh,2)
    def ray(s,i,uv):
        im=s.im[i];cam=s.m.cameras[im.camera_id];f,cx,cy,k=cam.params;u=(np.atleast_2d(uv).astype(float)-[cx,cy])/f
        w=u.copy()
        for _ in range(5):w=u/(1+k*(w**2).sum(1,keepdims=True))
        d=np.c_[w,np.ones(len(w))]@im.cam_from_world().matrix()[:,:3]
        o=(im.projection_center()-s.c)/s.R;return s.A@o,(d@s.A.T)/s.R
    def plane(s,i,uv,y=0):
        o,d=s.ray(i,uv);t=(y-o[1])/d[:,1];return o+d*t[:,None]
    def top(s,i,N=900,L=1.2,y=0,img=None):
        g=(np.arange(N)+.5)/N*2*L-L;X,Z=np.meshgrid(g,g);p=s.proj(i,np.stack([X,np.full_like(X,y) if np.isscalar(y) else y,Z],-1)).astype(np.float32)
        return cv2.remap(cv2.imread(f'f{i:04d}.jpg') if img is None else img,p[...,0],p[...,1],cv2.INTER_LANCZOS4,borderValue=0)
    def elev(s,i):
        v=s.A@(s.im[i].projection_center()-s.c);return np.degrees(np.arctan2(v[1],np.hypot(v[0],v[2]))),np.degrees(np.arctan2(v[0],v[2]))
