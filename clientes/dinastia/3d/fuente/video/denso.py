from reg2 import *
import onnxruntime as ort
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt
so=ort.SessionOptions();so.intra_op_num_threads=4;_s=None
def das(f):
    import os
    fn=f'mk/das{f}.npy'
    if os.path.exists(fn):return np.load(fn)
    global _s
    if _s is None:_s=ort.InferenceSession('../mod/das.onnx',so)
    im=cv2.cvtColor(cv2.imread(f'f{f:04d}.jpg'),cv2.COLOR_BGR2RGB);x=cv2.resize(im,(518,924),interpolation=cv2.INTER_AREA).astype(np.float32)/255;x=(x-[.485,.456,.406])/[.229,.224,.225]
    d=_s.run(None,{_s.get_inputs()[0].name:x.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze();d=cv2.resize(d,(720,1280),interpolation=cv2.INTER_CUBIC);np.save(fn,d);return d
def puntos(e,f,floor=None):
    """(uv, 1/profundidad) de los puntos SfM que esta toma vio"""
    im=e.im[f];p=[(q.xy,e.m.points3D[q.point3D_id]) for q in im.points2D if q.has_point3D()];uv=np.array([a for a,b in p]);X=np.array([b.xyz for a,b in p]);er=np.array([b.error for a,b in p]);q=(X-e.c)@e.A.T/e.R
    T=im.cam_from_world().matrix();z=(X@T[2,:3]+T[2,3])/e.R;k=(er<1.2)&(q[:,1]>-1.6)&(q[:,1]<.6);return uv[k],1/z[k],q[k]
def denso(e,f,piso=()):
    """Profundidad densa: red (forma fina) corregida para pasar por los puntos medidos. Devuelve XYZ por píxel."""
    d=das(f);uv,iz,_=puntos(e,f);s=lambda u:cv2.remap(d.astype(np.float32),u[:,0].astype(np.float32)[None],u[:,1].astype(np.float32)[None],1)[0]
    if len(piso): # píxeles que son fondo del plato (altura conocida)
        o,dr=e.ray(f,np.array(piso,float));t=(-1.33-o[1])/dr[:,1];T=e.im[f].cam_from_world().matrix();Xw=e.c+((o+dr*t[:,None])*e.R)@e.A;iz2=e.R/(Xw@T[2,:3]+T[2,3]);uv=np.r_[uv,np.array(piso,float).repeat(3,0)+np.random.default_rng(0).normal(0,3,(3*len(piso),2))];iz=np.r_[iz,iz2.repeat(3)]
    x=s(uv);A=np.c_[x,np.ones(len(x))];w=np.ones(len(x))
    for _ in range(20):c=np.linalg.lstsq(A*w[:,None],iz*w,rcond=None)[0];r=iz-A@c;w=1/np.sqrt(1+(r/(1.5*np.median(abs(r))+1e-9))**2)
    k=abs(r)<4*np.median(abs(r));rng=np.random.default_rng(0);i=np.where(k)[0];ho=rng.random(len(i))<.15;tr,te=i[~ho],i[ho];tr=rng.permutation(tr)[:900]
    B=RBFInterpolator(uv[tr]/200,r[tr],kernel='thin_plate_spline',smoothing=.02*len(tr)/100,neighbors=60);gy,gx=np.mgrid[0:1280:16,0:720:16];C=cv2.resize(B(np.c_[gx.ravel(),gy.ravel()]/200).reshape(gx.shape).astype(np.float32),(720,1280),interpolation=cv2.INTER_CUBIC)
    I=d*c[0]+c[1]+C;pr=cv2.remap(I.astype(np.float32),uv[te,0].astype(np.float32)[None],uv[te,1].astype(np.float32)[None],1)[0];err=abs(1/pr-1/iz[te])
    T=e.im[f].cam_from_world().matrix();gy,gx=np.mgrid[0:1280,0:720];o,dr=e.ray(f,np.c_[gx.ravel(),gy.ravel()]);dz=((dr*e.R)@e.A)@T[2,:3]/e.R;t=(1/I.ravel())/dz
    X=(o+dr*t[:,None]).reshape(1280,720,3);print(f,'pts',len(uv),'pend',c.round(4),'error prof. mediana',np.median(err).round(3),'p90',np.percentile(err,90).round(3),flush=True);return X
if __name__=='__main__':
    import concurrent.futures as cf
    e,_=entr();o=[]
    for f in(572,484,519,604):
        X=denso(e,f);y=np.clip((X[...,1]+1.5)/1.8,0,1);o.append(np.hstack([cv2.resize(cv2.imread(f'f0{f}.jpg'),(360,640)),cv2.applyColorMap(cv2.resize((y*255).astype(np.uint8),(360,640)),cv2.COLORMAP_TURBO)]))
    cv2.imwrite('den.jpg',np.vstack([np.hstack(o[:2]),np.hstack(o[2:])]))
