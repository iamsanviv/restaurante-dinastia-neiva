import cv2,numpy as np,json,pathlib
def limpia(m,box=None,huecos=.02,marg=6):
    b=(m>127).astype(np.uint8)
    if box is not None:
        x0,y0,x1,y1=box;g=np.zeros_like(b);g[max(0,y0-marg):y1+marg,max(0,x0-marg):x1+marg]=1;b&=g
        k,l,s,_=cv2.connectedComponentsWithStats(b)
        if k>1:b=(l==1+s[1:,4].argmax()).astype(np.uint8)
        k,l,s,_=cv2.connectedComponentsWithStats(1-b)
        for i in range(1,k):
            if s[i,4]<huecos*b.sum() or huecos>=1 and l[0,0]!=i:b[l==i]=1
        b=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    return cv2.GaussianBlur(b*255,(0,0),1.)

class Atlas:
    """Empaca recortes (color + máscara + relieve) en estantes; devuelve la caja en px de cada uno."""
    def __init__(s,W=2048):s.W=W;s.it=[]
    def add(s,c,m,d):s.it.append((c,m,d));return len(s.it)-1
    def cierra(s,out,pre='piezas',q=84,g=6):
        o=sorted(range(len(s.it)),key=lambda i:-s.it[i][0].shape[0]);x=y=g;hh=0;box={}
        for i in o:
            h,w=s.it[i][0].shape[:2]
            if x+w+g>s.W:x=g;y+=hh+g;hh=0
            box[i]=(x,y,w,h);x+=w+g;hh=max(hh,h)
        H=y+hh+g;C=np.zeros((H,s.W,3),np.uint8);M=np.zeros((H,s.W,3),np.uint8)
        for i,(x,y,w,h) in box.items():
            c,m,d=s.it[i];b=g//2;C[y-b:y+h+b,x-b:x+w+b]=cv2.copyMakeBorder(c,b,b,b,b,cv2.BORDER_REPLICATE);M[y:y+h,x:x+w,2]=m;M[y:y+h,x:x+w,1]=d
        cv2.imwrite(f'{out}/{pre}.webp',C,[cv2.IMWRITE_WEBP_QUALITY,q]);cv2.imwrite(f'{out}/{pre}-forma.png',M,[cv2.IMWRITE_PNG_COMPRESSION,9]);return box,(s.W,H)
def rellena(c,m,tapa=None):
    """Color fuera de la máscara = el del borde más cercano; lo tapado por otra pieza se reconstruye."""
    c=c.copy()
    if tapa is not None and tapa.any():
        t=cv2.dilate((tapa>90).astype(np.uint8),np.ones((5,5)));c=cv2.inpaint(c,t,5,cv2.INPAINT_TELEA)
    i=cv2.erode((m>150).astype(np.uint8),np.ones((5,5)))
    if i.sum()<20:i=(m>127).astype(np.uint8)
    _,lab=cv2.distanceTransformWithLabels(1-i,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys,xs=np.where(i>0);idx=np.zeros(lab.max()+1,int);idx[lab[ys,xs]]=np.arange(len(ys))
    r=c[ys,xs][idx[lab]];return np.where(i[...,None]>0,c,r)
_D=None
def hondura(c,m):
    """Relieve del ingrediente (Depth-Anything V2 small, Apache-2.0), 0-255 dentro de la máscara."""
    global _D
    import onnxruntime as o
    if _D is None:_D=o.InferenceSession('../mod/das.onnx')
    x=cv2.cvtColor(cv2.resize(c,(392,392),interpolation=cv2.INTER_CUBIC),cv2.COLOR_BGR2RGB).astype(np.float32)/255;x=(x-[.485,.456,.406])/[.229,.224,.225]
    d=_D.run(None,{_D.get_inputs()[0].name:x.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze();d=cv2.resize(d,(c.shape[1],c.shape[0]))
    v=d[m>127];a,b=np.percentile(v,[4,97]);return (np.clip((d-a)/(b-a+1e-6),0,1)*255).astype(np.uint8)
def rot(v,a,t):
    a=a/np.linalg.norm(a);return v*np.cos(t)+np.cross(a,v)*np.sin(t)+a*(a@v)*(1-np.cos(t))
def encoge(m,n):
    return cv2.GaussianBlur(cv2.erode(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*n+1,2*n+1))),(0,0),.8)
def coloca(e,f,m,z=None,tilt=0,az=0,y=None,p=None,esc=1.):
    """Plano del ingrediente en el mundo del plato: devuelve caja en la foto, centro, ex, ey y normal."""
    ys,xs=np.where(m>127);x0,x1,y0,y1=max(0,xs.min()-3),min(m.shape[1],xs.max()+4),max(0,ys.min()-3),min(m.shape[0],ys.max()+4)
    o,d=e.ray(f,[(xs.mean(),ys.mean())]);d=d[0]
    c=np.array(p,float) if p is not None else o+d*((z-o[2])/d[2] if z is not None else (y-o[1])/d[1])
    t,a=np.radians(tilt),np.radians(az);N=np.array([np.sin(a)*np.cos(t),np.sin(t),np.cos(a)*np.cos(t)])
    g=np.array([(u,v) for u in np.linspace(x0,x1,5) for v in np.linspace(y0,y1,5)]);O,D=e.ray(f,g);T=((c-O)@N)/(D@N);X=O+D*T[:,None]
    A=np.c_[np.ones(25),(g[:,0]-x0)/(x1-x0)-.5,.5-(g[:,1]-y0)/(y1-y0)];s=np.linalg.lstsq(A,X,rcond=None)[0]
    return (x0,y0,x1,y1),s[0],s[1]*esc,s[2]*esc,N
def pieza(A,e,f,m,im,z=None,tilt=0,az=0,g=.3,rel=0.,tapa=None,malla=56,curva=0.,cruz=False,y=None,p=None,esc=1.,k=1.,gan=None,asp=.5,mueve=(0,0,0),vol=None):
    b,o,ex,ey,N=coloca(e,f,m,z,tilt,az,y,p,esc);x0,y0,x1,y1=b;o=o+np.array(mueve);mm=m[y0:y1,x0:x1];c=im[y0:y1,x0:x1]
    c=rellena(c,mm,None if tapa is None else tapa[y0:y1,x0:x1]);dd=hondura(im[y0:y1,x0:x1],mm) if rel else np.zeros_like(mm)
    if gan is not None:c=np.clip(c*np.array(gan),0,255).astype(np.uint8)
    if k!=1:c,mm,dd=[cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC) for q in(c,mm,dd)]
    h,w=mm.shape;L=np.linalg.norm(ey);cu=g*min(1,np.linalg.norm(ex)/L);i=A.add(c,mm,dd);r=lambda v:[round(float(q),4) for q in v]
    q=dict(tipo='recorte',textura='piezas.webp',mascara='piezas-forma.png',caja=i,o=r(o),ex=r(ex),ey=r(ey),n=r(N*L),cuerpo=round(cu,4),malla=malla,aspero=asp)
    if rel:q['realce']=round(rel*min(1,np.linalg.norm(ex)/L),4)
    if curva:q['curva']=curva
    out=[q]
    if cruz:
        ys,xs=np.where(mm>127);P=np.stack([(xs/w-.5),(.5-ys/h)],1);W=P[:,:1]*ex+P[:,1:]*ey;ax=np.linalg.svd((W-W.mean(0))[::7],full_matrices=False)[2][0]
        for t in cruz:out.append(dict(q,ex=r(rot(ex,ax,t)),ey=r(rot(ey,ax,t)),n=r(rot(N*L,ax,t))))
    return out
def corte(D):
    C=D.copy()
    for i in range(1,len(C)):
        C[i]+=np.minimum(np.minimum(np.r_[1e18,C[i-1,:-1]],np.r_[C[i-1,1:],1e18]),C[i-1])
    r=np.zeros(len(C),int);r[-1]=C[-1].argmin()
    for i in range(len(C)-2,-1,-1):
        a=max(0,r[i+1]-1);r[i]=a+C[i,a:r[i+1]+2].argmin()
    return r
def arroz(srcs,N,seed=3,P=72,ov=22,cand=60):
    """Síntesis por parches cosidos; srcs=[(foto,limpio)]. Cada parche entra girado/reflejado y no se repite cerca."""
    rng=np.random.default_rng(seed);B=[]
    for src,clean in srcs:
        for k in range(4):
            for fl in(0,1):
                q,c=np.rot90(src,k),np.rot90(clean,k)
                if fl:q,c=q[:,::-1],c[:,::-1]
                q=q.copy().astype(np.float32);I=cv2.integral(c.copy().astype(np.uint8)).astype(np.int64)
                if min(c.shape)<=P:continue
                n=(I[P:,P:]+I[:-P,:-P]-I[:-P,P:]-I[P:,:-P])/P/P;ys,xs=np.where(n>=.97)
                if len(ys):B.append((q,ys,xs))
    print('fuentes',len(B),sum(len(b[1]) for b in B));out=np.zeros((N+2*P,N+2*P,3),np.float32);s=P-ov
    for y in range(0,N+P,s):
        for x in range(0,N+P,s):
            C=[];w0=out[y:y+P,x:x+P].copy()
            for _ in range(cand):
                q,ys,xs=B[rng.integers(len(B))];j=rng.integers(len(ys));q=q[ys[j]:ys[j]+P,xs[j]:xs[j]+P];d=((w0-q)**2).sum(2);C.append(((d[:,:ov].sum() if x else 0)+(d[:ov].sum() if y else 0),q,d))
            C.sort(key=lambda t:t[0]);_,q,d=C[rng.integers(5)];M=np.ones((P,P),np.float32)
            if x:M*=np.arange(P)[None]>=corte(d[:,:ov])[:,None]
            if y:M*=np.arange(P)[:,None]>=corte(d[:ov].T)[None]
            M=cv2.GaussianBlur(M,(0,0),1.)[...,None];out[y:y+P,x:x+P]=w0*(1-M)+q*M
    return np.clip(out[:N,:N],0,255).astype(np.uint8)
def tapahuecos(im,hole,valid,m=22,k=.5):
    """Cada hueco se llena con la zona real de la misma textura cuyo contorno mejor coincide."""
    im=im.copy();n,l,s,_=cv2.connectedComponentsWithStats(hole.astype(np.uint8));H,W=hole.shape
    for i in sorted(range(1,n),key=lambda i:s[i,4]):
        x,y,w,h,ar=s[i];T=150
        for yy in range(y,y+h,T):
            for xx in range(x,x+w,T):
                x0,y0,x1,y1=max(0,xx-m),max(0,yy-m),min(W,min(xx+T,x+w)+m),min(H,min(yy+T,y+h)+m);ho=hole[y0:y1,x0:x1]>0
                if not ho.any():continue
                t=im[y0:y1,x0:x1];kn=((~ho)&(valid[y0:y1,x0:x1]>0)).astype(np.uint8)
                sm=lambda a,q=cv2.INTER_AREA:cv2.resize(a,(max(8,int(a.shape[1]*k)),max(8,int(a.shape[0]*k))),interpolation=q)
                I=sm(im);tt=sm(t);mm=sm(kn,cv2.INTER_NEAREST)
                if mm.sum()<30:continue
                r=cv2.matchTemplate(I.astype(np.float32),tt.astype(np.float32),cv2.TM_SQDIFF,mask=np.repeat(mm[...,None],3,2).astype(np.float32))
                bad=cv2.integral(sm(((hole>0)|(valid==0)).astype(np.uint8),cv2.INTER_NEAREST));a,b=tt.shape[:2];q=bad[a:,b:]+bad[:-a,:-b]-bad[:-a,b:]-bad[a:,:-b]
                r=r+q[:r.shape[0],:r.shape[1]]*1e7;v,u=np.unravel_index(r.argmin(),r.shape);u,v=int(u/k),int(v/k);u=min(u,W-(x1-x0));v=min(v,H-(y1-y0))
                src=im[v:v+y1-y0,u:u+x1-x0].astype(np.float32);al=cv2.GaussianBlur(cv2.dilate(ho.astype(np.float32),np.ones((9,9))),(0,0),4)[...,None]
                im[y0:y1,x0:x1]=np.clip(t*(1-al)+src*al,0,255).astype(np.uint8);hole[y0:y1,x0:x1]=0
    return im
def guarda(out,A,pz,cfg):
    box,(W,H)=A.cierra(out)
    for p in pz:
        if isinstance(p.get('caja'),int):p['caja']=list(map(int,box[p['caja']]))
    cfg['piezas']=pz;json.dump(cfg,open(f'{out}/plato.json','w'),ensure_ascii=False,separators=(',',':'));import os
    print('atlas',W,H,{f:os.path.getsize(f'{out}/{f}')//1024 for f in sorted(os.listdir(out)) if os.path.isfile(f'{out}/{f}')},'piezas',len(pz))
