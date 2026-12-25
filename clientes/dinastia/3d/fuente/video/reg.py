from fit2 import *
class Cam:
    """Cámara simple en el mundo del plato: X -> R X + t, focal f"""
    def __init__(s,p):s.R=cv2.Rodrigues(np.array(p[:3],float))[0];s.t=np.array(p[3:6],float);s.f=p[6]
    def proj(s,X):
        X=np.asarray(X,float);q=X.reshape(-1,3)@s.R.T+s.t;return (q[:,:2]/q[:,2:]*s.f+[360,640]).reshape(*X.shape[:-1],2)
    def ray(s,uv):
        d=np.c_[(np.atleast_2d(uv)-np.array([360,640]))/s.f,np.ones(len(np.atleast_2d(uv)))]@s.R;return -s.R.T@s.t,d
class Mixto:
    """esc de SfM + cámaras extra, con la misma interfaz"""
    def __init__(s,e,ex):s.e=e;s.ex=ex;s.k=1.;s.d=np.zeros(3)
    def _in(s,X):return np.asarray(X,float)/s.k+s.d      # mundo final -> mundo salsera
    def proj(s,f,X):X=s._in(X);return s.ex[f].proj(X) if f in s.ex else s.e.proj(f,X)
    def ray(s,f,uv):
        o,d=s.ex[f].ray(uv) if f in s.ex else s.e.ray(f,uv);return (o-s.d)*s.k,d*s.k
    def plane(s,f,uv,y=0):o,d=s.ray(f,uv);t=(y-o[1])/d[:,1];return o+d*t[:,None]
def pnp(cor,circ_px,az0,f0,fix=None,el0=28):
    X=np.array([c[0] for c in cor],float);U=np.array([c[1] for c in cor],float);W=np.array([c[2] for c in cor],float);cp=np.array(circ_px,float)
    def par(p):return Cam(p if len(p)==7 else np.r_[p,fix])
    def res(p):
        c=par(p);r=((c.proj(X)-U)*W[:,None]).ravel();o,d=c.ray(cp);t=-o[1]/d[:,1];q=o+d*t[:,None];q[:,1]=0;n=q/np.linalg.norm(q,axis=1)[:,None];r2=(c.proj(n)-cp).ravel();return np.nan_to_num(np.r_[r,r2],nan=1e3)
    best=None
    for el in(20,30,40):
        for da in(-25,0,25):
            a,E=np.radians(az0+da),np.radians(el);v=np.array([np.sin(a)*np.cos(E),np.sin(E),np.cos(a)*np.cos(E)]);z=-v;x=np.cross(z,[0,1,0]);x/=np.linalg.norm(x);y=np.cross(z,x);R=np.stack([x,y,z])
            D=f0*2.0/max(60,np.ptp(cp[:,0]) if fix is None else 145);c0=np.array([2.5,-.8,0]);t=-R@(c0+v*D);p=np.r_[cv2.Rodrigues(R)[0].ravel(),t]
            if fix is None:p=np.r_[p,f0]
            r=least_squares(res,p,loss='soft_l1',f_scale=4.,x_scale=np.r_[[.05]*3,[.3]*3,[100.]*(fix is None)],max_nfev=300)
            if best is None or r.cost<best.cost:best=r
    c=par(best.x);return c,np.abs(res(best.x)).round(1),best.cost
def sf(e,f,b):
    im=e.im[f];uv=np.array([p.xy for p in im.points2D if p.has_point3D()]);X=np.array([e.m.points3D[p.point3D_id].xyz for p in im.points2D if p.has_point3D()]);q=(X-e.c)@e.A.T/e.R
    k=(uv[:,0]>b[0])&(uv[:,0]<b[2])&(uv[:,1]>b[1])&(uv[:,1]<b[3]);return q[k]
if __name__=='__main__':
    e,_=entr()
    for n,f,b in(('papa amarilla519',519,(590,320,720,500)),('papa519 tajo',519,(550,560,700,760)),('punta carne572',572,(600,320,690,350)),('punta484',484,(290,120,400,180)),('cam alto572',572,(600,340,710,430)),('carne cerca572',572,(50,850,130,920)),('mejillon572',572,(0,500,20,640)),('papa cafe572',572,(600,700,719,870)),('cam naranja572',572,(355,450,480,490)),('romero484',484,(560,60,700,250))):
        q=sf(e,f,b);print(n,len(q),np.median(q,0).round(2) if len(q) else '',np.ptp(q,axis=0).round(2) if len(q) else '')
    print('vista por y',{y:e.plane(572,[(60,925),(640,318),(690,360),(700,440)],y).round(2).tolist() for y in(-1.2,-.9,-.6)})
