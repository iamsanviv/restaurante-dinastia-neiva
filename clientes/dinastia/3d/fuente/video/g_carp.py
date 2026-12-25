from fit2 import *
from arma import *
import pz_carp as pz
OUT=str(pathlib.Path(__file__).resolve().parents[2]/'carpaccio');pathlib.Path(OUT).mkdir(parents=True,exist_ok=True)
e,_=carp();Y=-.045;N=1280;LD=.94;FR=sorted(e.im);G={i:cv2.imread(f'f{i:04d}.jpg') for i in FR}
M={n:(f,limpia(m,pz.SAMS[n][1]) if n in pz.SAMS else m) for n,(f,m) in pz.masks().items()}
A=Atlas();pzs=[]
# tomates cherry: medios elipsoides en su sitio (centro en el plano de la carne, radio del ancho en la foto)
TO=dict(t1=(-.445,.55),t2=(-.135,.31),t4=(.715,.42),t5=(-.215,-.60),t6=(.50,-.42),t8=(.125,-.06))
R0=dict(t1=.092,t2=.10,t4=.098,t5=.092,t6=.085,t8=.10)
def elip(n,k=1.,nt=48,nq=24):
    t=(np.arange(nt)+.5)/nt*2*np.pi;q=(np.arange(nq)+.5)/nq*np.pi*(.5 if k>1 else .43);Q,Tt=np.meshgrid(q,t,indexing='ij');c=TO[n];r=R0[n]*k
    return np.stack([c[0]+np.sin(Q)*np.cos(Tt)*r,Y-.01+np.cos(Q)*r*1.02,c[1]+np.sin(Q)*np.sin(Tt)*r],-1)
for n in TO:
    best=None
    for f in FR:
        p=e.proj(f,elip(n));a=p.reshape(-1,2).min(0);b=p.reshape(-1,2).max(0)
        if a.min()<4 or b[0]>715 or b[1]>1275 or (f>170 and b[1]>1000 and a[1]<1080 and b[0]>140 and a[0]<580):continue
        w=b[0]-a[0]
        if best is None or w>best[0]*1.02:best=(w,f)
    w,f=best;P=elip(n,.84,160,72)+[0,.012,0];v=e.A@(e.im[f].projection_center()-e.c)/e.R;c=np.array([TO[n][0],0,TO[n][1]]);h=np.array([v[0]-c[0],0,v[2]-c[2]]);h/=np.linalg.norm(h)
    s=(P-c)@h;P2=P-np.minimum(0,2*s)[...,None]*h  # atrás = espejo de adelante
    uv=e.proj(f,P2).astype(np.float32);t=cv2.remap(G[f],uv[...,0],uv[...,1],cv2.INTER_CUBIC);t=cv2.bilateralFilter(t,5,25,3)
    i=A.add(t,np.full(t.shape[:2],255,np.uint8),np.zeros(t.shape[:2],np.uint8));r=R0[n];print(n,f,round(w))
    pzs.append(dict(tipo='domo',textura='piezas.webp',mascara='piezas-forma.png',caja=i,centro=[TO[n][0],Y-.01,TO[n][1]],radio=[r,round(r*1.02,4),r],hasta=.5,aspero=.22))
im=G[152]
pzs+=pieza(A,e,152,encoge(M['t3'][1],1),im,z=.78,tilt=-8,g=.34,rel=.05,tapa=M['r1'][1],asp=.25)
pzs+=pieza(A,e,152,encoge(M['t7'][1],1),im,z=-.18,tilt=42,g=.26,rel=.08,asp=.3)
RO=dict(r1=dict(z=.74,tilt=4),r2=dict(z=-.02,tilt=30),r3=dict(z=-.44,tilt=0),r4=dict(z=-.14,tilt=48))
ro={}
for n,k in RO.items():ro[n]=pieza(A,e,152,M[n][1],im,g=.03,malla=120,cruz=[1.57],gan=(.9,1.1,.9),asp=.8,mueve=(0,.01,0),**k);pzs+=ro[n]
# mosaico cenital
g=(np.arange(N)+.5)/N*2-1;X,Z=np.meshgrid(g*LD,g*LD);R=np.hypot(X,Z);W3=np.stack([X,np.full_like(X,Y),Z],-1);ac=np.zeros((N,N,3));aw=np.full((N,N),1e-9);ref=None
low=None;S=[]
for f in [152,160,166]+[f for f in FR if f>170]:
    uv=e.proj(f,W3).astype(np.float32);oc=np.zeros((1280,720),np.uint8)
    for n in TO:cv2.fillConvexPoly(oc,cv2.convexHull(e.proj(f,elip(n,1.1)).reshape(-1,1,2).astype(np.int32)),255)
    for q in [pzs[len(TO)],pzs[len(TO)+1]]:
        o,x,y=[np.array(q[k]) for k in('o','ex','ey')];cv2.fillConvexPoly(oc,cv2.convexHull(e.proj(f,[o+a*x*.52+b*y*.52 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]).reshape(-1,1,2).astype(np.int32)),255)
    for n in ro:  # romero: su silueta proyectada en cada toma
        q=ro[n][0];b=A.it[q['caja']][1];hh,ww=b.shape;o,x,y=[np.array(q[k]) for k in('o','ex','ey')]
        src=np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]);dst=e.proj(f,[o-x/2+y/2,o+x/2+y/2,o+x/2-y/2,o-x/2-y/2]).astype(np.float32)
        oc=np.maximum(oc,cv2.dilate(cv2.warpPerspective(b,cv2.getPerspectiveTransform(src,dst),(720,1280)),np.ones((25,25) if f>170 else (19,19))))
    if f>170:oc[1005:1078,140:580]=255
    im=G[f];t=cv2.remap(im,uv[...,0],uv[...,1],cv2.INTER_CUBIC).astype(np.float32);bad=cv2.remap(oc,uv[...,0],uv[...,1],cv2.INTER_LINEAR,borderValue=255)
    ins=((uv[...,0]>6)&(uv[...,0]<714)&(uv[...,1]>6)&(uv[...,1]<1274)&(bad<40)).astype(np.uint8);d=cv2.distanceTransform(ins,cv2.DIST_L2,5);w=np.clip(d/40,0,1)
    gy=cv2.cvtColor(t,cv2.COLOR_BGR2GRAY);sh=cv2.GaussianBlur(cv2.Laplacian(gy,cv2.CV_32F)**2,(0,0),14)**.5
    if ref is None:ref=(t.copy(),w>0)
    k=(w>0)&ref[1]&(R<.8);ga=np.median(ref[0][k],0)/np.median(t[k],0) if k.sum()>1000 else np.ones(3)
    S.append((f,t*ga,w,sh))
mx=np.max([s[3]*(s[2]>0) for s in S],0)
for f,t,w,sh in S:
    ww=w*np.clip(sh/(mx+1e-6),0,1)**8+w*1e-4;ac+=t*ww[...,None];aw+=ww
im=np.clip(ac/aw[...,None],0,255).astype(np.uint8);hole=(aw<1e-6).astype(np.uint8);print('sin cubrir %',round(100*hole[R<.9].mean(),1))
hs=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),3),cv2.COLOR_BGR2HSV);buena=((hs[...,1]>75)&(hole==0)&(R<.90)).astype(np.uint8);buena=cv2.morphologyEx(buena,cv2.MORPH_CLOSE,np.ones((21,21)));buena[hole>0]=0
h2=cv2.dilate(hole,np.ones((5,5)));h2[R>.92]=0;im[(hole>0)&(R>=.92)]=(200,215,222);buena[h2>0]=0;im=tapahuecos(im,h2.copy(),buena)
bl=cv2.GaussianBlur(im,(0,0),1.6);im=cv2.addWeighted(im,1.35,bl,-.35,0)
# comida = no blanco: da el borde irregular y el grosor de las láminas
hs=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),2),cv2.COLOR_BGR2HSV);co=((hs[...,1]>75)).astype(np.uint8);co=cv2.morphologyEx(cv2.morphologyEx(co,cv2.MORPH_CLOSE,np.ones((25,25) if f>170 else (19,19))),cv2.MORPH_OPEN,np.ones((15,15)));co[R>.93]=0
kk,l,s,_=cv2.connectedComponentsWithStats(co);co=(l==1+s[1:,4].argmax()).astype(np.uint8);co=cv2.GaussianBlur(co*255.,(0,0),2)
cv2.imwrite('dbg_carp.jpg',np.hstack([cv2.resize(q,(800,800)) for q in(im,(im*(co[...,None]/255)).astype(np.uint8))]))
al=np.clip(co*1.0,0,255).astype(np.uint8);cv2.imwrite(OUT+'/carne.webp',np.dstack([im,al]),[cv2.IMWRITE_WEBP_QUALITY,82])
ly=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),3);ly=(ly-cv2.GaussianBlur(ly,(0,0),40))/120
H=np.clip(.55*cv2.GaussianBlur(co/255.,(0,0),7)**1.5+.35*np.clip(ly,-.4,.6)+.1,0,1);cv2.imwrite(OUT+'/carne-alto.png',cv2.resize((H*255).astype(np.uint8),(448,448),interpolation=cv2.INTER_AREA))
B='#cdc6bc'
pl=dict(tipo='torno',perfil=[[0,-.066,B],[.87,-.066,B],[.92,-.058,B],[.955,-.03,B],[.972,-.004,B],[.985,.003,B],[1.0,.0,B],[1.006,-.02,B],[1.003,-.1,B],[.985,-.15,B],[.95,-.178,B],[.88,-.185,B],[0,-.185,B]],color=B,aspero=.38,reflejo=.25)
guarda(OUT,A,[pl,dict(tipo='relieve',textura='carne.webp',relieve='carne-alto.png',centro=[0,0],radio=[LD,LD],base=-.072,alto=.05)]+pzs,dict(nombre='Carpaccio de lomo de res',camara=dict(elevacion=32),vista=dict(encuadre=1.16,altura=.0),sombra=1.2,luz=dict(ambiente=.84,sol=.42),version=1))
