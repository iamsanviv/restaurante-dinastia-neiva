from esc import *
from scipy.optimize import least_squares
from fit import R720,R890
def circ(e,obs,cen,f_scale=2.,E0s=(15,25,35,45)):
    """obs {frame:[px]}; cen=(frame,(u,v)) pixel aproximado del centro. Minimiza error de reproyección (px)."""
    fr,uv=cen;T=e.im[fr].cam_from_world().matrix()[:,:3];o,d=e.ray(fr,uv);oW=e.c+(o*e.R)@e.A;dW=((d*e.R)@e.A)[0]
    dep=np.median((e.P-oW)@T[2]);c0=oW+dW*dep
    def geo(p):
        a,b=p[0],p[1];nc=np.array([np.sin(b),-np.cos(a)*np.cos(b),-np.sin(a)*np.cos(b)]);n=T.T@nc
        return c0+(T.T@p[2:5])*dep,n,np.exp(p[5])*dep
    def res(p):
        c,n,R=geo(p);out=[]
        for i,uvs in obs.items():
            uvs=np.array(uvs,float);o,d=e.ray(i,uvs);oo=e.c+(o*e.R)@e.A;dd=(d*e.R)@e.A
            t=((c-oo)@n)/(dd@n);q=oo+dd*t[:,None]-c;q=c+q/np.linalg.norm(q,axis=1)[:,None]*R
            pr=e.proj(i,((q-e.c)@e.A.T)/e.R);out.append((pr-uvs).ravel())
        return np.nan_to_num(np.concatenate(out),nan=1e3)
    best=None
    for E in E0s:
        r=least_squares(res,[np.radians(E),0,0,0,0,np.log(.17)],loss='soft_l1',f_scale=f_scale,max_nfev=200)
        if best is None or r.cost<best.cost:best=r
    rr=res(best.x).reshape(-1,2);c,n,R=geo(best.x);return c,n,R,np.hypot(*rr.T),dep
def paella():
    e=Esc('pael',720);c,n,R,rr,_=circ(e,{720:R720,890:R890},(720,(372,885)));e.set(c,n,720);e.R=R;return e,rr
RC=[(0,920),(20,945),(50,975),(100,1006),(150,1025),(200,1037),(300,1047),(400,1050),(500,1043),(600,1020),(650,1000),(700,965),(719,940),(300,754),(200,765),(400,757),(500,768),(100,800),(600,802)]
def carp():
    e=Esc('carp',152);c,n,R,rr,_=circ(e,{152:RC},(152,(360,890)));e.set(c,n,152);e.R=R;return e,rr
SR=[(0,342),(50,340),(100,343),(150,354),(200,378),(230,405),(247,435),(249,455),(240,478),(215,505),(180,530),(140,546),(100,556),(50,559)]
def entr():
    e=Esc('entr',572);c,n,R,rr,_=circ(e,{572:SR},(572,(70,450)));e.set(c,n,572);e.R=R;return e,rr
if __name__=='__main__':
    for nm,f,fs in(('carp',carp,(152,197,239)),('pael',paella,(720,754,890)),('entr',entr,(572,519,484,604))):
        e0=Esc(nm,fs[0]);e,rr=f();Q=(e.P-e.c)@e.A.T/e.R
        print(nm,'err px med/max',rr.mean().round(2),rr.max().round(2),'elev/az',{i:tuple(map(int,np.round(e.elev(i)))) for i in fs},'ángulo con plano SfM',np.degrees(np.arccos(min(1,abs(e0.A[1]@e.A[1])))).round(1),'y pct',np.round(np.percentile(Q[:,1],[2,10,50,90,98]),3))
        L={'carp':1.15,'pael':1.3,'entr':4.5}[nm];cv2.imwrite(f't2_{nm}.jpg',np.hstack([e.top(i,600,L,0) for i in fs]))
