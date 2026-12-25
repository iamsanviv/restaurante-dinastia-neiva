from fit2 import *
from arma import *
import pz_pael as pz
OUT=str(pathlib.Path(__file__).resolve().parents[2]/'paella');pathlib.Path(OUT).mkdir(parents=True,exist_ok=True)
e,_=paella();F={i:cv2.imread(f'f{i:04d}.jpg') for i in(720,754)}
M={n:(f,limpia(m,pz.SAMS[n][1] if n in pz.SAMS else None,huecos=1 if n=='mejF' else .02)) for n,(f,m) in pz.masks().items()}
def otras(f,ns):
    t=np.zeros((1280,720),np.uint8)
    for n in ns:t=np.maximum(t,M[n][1])
    return t
# color: el acercamiento está más claro que la toma abierta
rom=M['rom'][1];A=Atlas();pzs=[]
Z=dict(# z, inclinación, giro, media profundidad, realce
 pla1=(-.86,-14,0,.06,.0),pla2=(-.80,18,0,.07,.0),pla3=(-.84,-20,0,.05,.0),pla4=(-.95,-10,0,.07,0),pla5=(-.70,20,0,.12,0),
 lima1=(-.42,6,-25,.15,.08),lima2=(-.56,0,-10,.13,.06),mej1=(-.18,10,-30,.17,.06),mej2=(-.22,8,15,.2,.08),
 mejR1=(.20,8,-18,.3,.08),mejR2=(.20,8,22,.3,.08),mejB1=(-.46,0,0,.12,.04),
 cam1=(-.08,34,0,.13,.17),cam2=(-.04,12,10,.13,.15),cam3=(.24,38,0,.18,.15),cam4=(.24,26,-10,.2,.12),
 cam5=(.30,28,12,.18,.14),cam6=(.08,20,-30,.22,.1),cam9=(.80,35,0,.2,.1),pim=(.54,40,0,.2,.05),mejF=(.55,30,0,.17,.12))
T=dict(pla1=['rom'],pla2=['rom'],pla5=['rom','mej2'],lima1=['mej1'],pla3=['mejB1'],cam1=[],cam4=['rom'],pla4=[])
for n,(z,t,a,g,r) in Z.items():
    f,m=M[n];m=encoge(m,2 if n[:3]=='pla' or f==754 else 1);im=F[f];tp=otras(f,T[n]) if T.get(n) else None
    if n=='pla4':
        h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV);tp=np.maximum((((h[...,1]<120)&(h[...,2]>150))*255).astype(np.uint8),M['pla3'][1])
    pzs+=pieza(A,e,f,m,im,z=z,tilt=t,az=a,g=g,rel=r,tapa=tp,k=.75 if f==754 else 1.,malla=72 if f==754 else 52,asp=.35 if n[:3]=='mej' else .5,curva=.0,mueve=(0,0,0))
a0=e.plane(720,[(307,924)],-.07)[0];_o,_d=e.ray(720,[(194,618)]);a1=_o+_d[0]*((-.66-_o[2])/_d[0][2])
_l=F[720].astype(np.float32).mean(2,keepdims=True);RV=np.clip(_l*np.array([.56,.90,.78])+(F[720]-_l)*.12+np.array([2,6,5]),0,255).astype(np.uint8) # verde parejo: sin rastros del plátano
print('romero',a0.round(2),a1.round(2));pzs+=pieza(A,e,720,rom,RV,p=a0+[0,.03,0],tilt=np.degrees(np.arctan2(a0[2]-a1[2],a1[1]-a0[1])),g=.02,malla=170,cruz=[1.2,2.3],asp=.8,k=1.)
# lo que la foto tapa detrás: se completa con otro camarón y otro mejillón del mismo plato
def copia(q,a,p,k=1.):
    R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]);q=dict(q)
    for v in('ex','ey','n'):q[v]=[round(float(t)*k,4) for t in R@np.array(q[v])]
    q['o']=p;return q
idx={n:i for i,n in enumerate(Z)}
pzs+=[copia(pzs[idx['cam4']],2.6,[.42,-.02,-.42]),copia(pzs[idx['cam5']],3.5,[.02,-.03,-.62],.9),copia(pzs[idx['mejR2']],2.2,[.70,.04,-.28],.9),copia(pzs[idx['cam3']],-2.2,[-.66,-.05,.36],.9)]
# arroz visto desde arriba
N=1024;Y=-.12;LD=.885;tops={}
for f in(720,754):
    im=F[f];t=e.top(f,N,LD,Y);oc=np.zeros((1280,720),np.uint8)
    for n,(ff,m) in M.items():
        if ff==f:oc=np.maximum(oc,m)
        else:pass
    if f==720:
        for b in((312,895,440,1010),(268,750,482,925),(440,860,560,930)):cv2.rectangle(oc,b[:2],b[2:],255,-1)
    if f==720:
        q=np.linspace(0,2*np.pi,90);el=np.zeros_like(oc);cv2.fillPoly(el,[e.proj(720,np.stack([.95*np.cos(q),0*q,.95*np.sin(q)],-1)).astype(np.int32)],255);oc[el==0]=255
    tops[f]=(t,cv2.dilate(e.top(f,N,LD,Y,cv2.dilate(oc,np.ones((9,9)))),np.ones((3,3)))>60)
def fuente(f,cajas):
    im=cv2.imread(f'f{f:04d}.jpg');k=512/LD/np.linalg.norm(e.proj(f,[.3,Y,.2])-e.proj(f,[-.7,Y,.2]));h=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),4),cv2.COLOR_BGR2HSV)
    c=((h[...,0]<12)|(h[...,0]>174))&(h[...,1]>170)&(h[...,2]>95);c=cv2.erode(c.astype(np.uint8),np.ones((5,5)));out=[]
    for x0,y0,x1,y1 in cajas:
        q=lambda a,i:cv2.resize(a[y0:y1,x0:x1],None,fx=k,fy=k*1.35,interpolation=i);out.append((q(im,cv2.INTER_AREA),q(c,cv2.INTER_NEAREST)>0))
    return out
FU=fuente(754,[(540,560,720,960),(120,780,400,900),(0,860,220,960)])+fuente(766,[(300,500,720,1000)])+fuente(778,[(200,500,720,1000)])+fuente(790,[(200,500,720,1000)])
cv2.imwrite('dbg_fu.jpg',np.hstack([cv2.resize((a*(.25+.75*c[...,None])).astype(np.uint8),(300,500)) for a,c in FU]))
base=np.clip(arroz([FU[0],*FU[3:]],N)*np.array([1.1,1.32,1.12]),0,255).astype(np.uint8)
t2,o2=tops[720];g=((np.arange(N)+.5)/N*2-1);X,Zz=np.meshgrid(g,g);R=np.hypot(X,Zz)
h2=cv2.cvtColor(cv2.GaussianBlur(t2,(0,0),2),cv2.COLOR_BGR2HSV);w=((~o2)&(t2.sum(2)>90)&(R<.97)&(Zz>.12)).astype(np.float32)
w=cv2.GaussianBlur(cv2.erode(w,np.ones((9,9))),(0,0),7)[...,None];im=(base*(1-w)+t2*w).astype(np.uint8)
cv2.imwrite('dbg_arroz.jpg',np.hstack([cv2.resize(q,(600,600)) for q in(t2,(w[...,0]*255).astype(np.uint8)[...,None].repeat(3,2),base,im)]))
rg=np.random.default_rng(5);nz2=cv2.GaussianBlur(rg.normal(size=(N,N)).astype(np.float32),(0,0),9);nz2/=nz2.std();al=np.clip((.985-R+.008*nz2)/.01,0,1);cv2.imwrite(OUT+'/arroz.webp',np.dstack([im,(al*255).astype(np.uint8)]),[cv2.IMWRITE_WEBP_QUALITY,80])
l=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),2.5);l=(l-cv2.GaussianBlur(l,(0,0),30))/60
rng=np.random.default_rng(1);nz=cv2.GaussianBlur(rng.normal(size=(N,N)).astype(np.float32),(0,0),45);nz/=nz.std()
H=np.clip((.145*np.clip(1-(R*LD/.86)**2,0,1)**1.2+.010*nz*np.clip(1-R**6,0,1)+.022*np.clip(l,-.5,1)+.012)/.19,0,1);cv2.imwrite(OUT+'/arroz-alto.png',cv2.resize((H*255).astype(np.uint8),(448,448),interpolation=cv2.INTER_AREA))
arr=dict(tipo='relieve',textura='arroz.webp',relieve='arroz-alto.png',centro=[0,0],radio=[LD,LD],base=-.172,alto=.19)
O='#a07430';O2='#8a6226'
pan=dict(tipo='torno',perfil=[[0,-.165,O2],[.84,-.165,O2],[.875,-.15,O2],[.93,-.07,O],[.985,.0,O],[1.0,.004,'#d2a85a'],[1.012,-.004,'#d2a85a'],[1.0,-.02,O],[.945,-.09,O],[.885,-.172,O],[.85,-.188,O2],[0,-.188,O2]],color=O,metal=.75,aspero=.34,reflejo=1.0)
B='#d9cdc0';V='#7a1128'
pl=dict(tipo='torno',perfil=[[0,-.2,B],[.72,-.2,B],[.86,-.19,B],[1.055,-.158,B],[1.056,-.158,'#6b1f22'],[1.066,-.157,'#6b1f22'],[1.067,-.157,B],[1.115,-.15,B],[1.117,-.15,V],[1.15,-.146,V],[1.158,-.15,V],[1.156,-.157,B],[1.1,-.178,B],[.9,-.212,B],[.75,-.228,B],[0,-.228,B]],color=B,aspero=.3,reflejo=.3)
rem=.0
def asa(a,dy):
    a=np.radians(a);d=np.array([np.cos(a),0,np.sin(a)]);s=np.array([-np.sin(a),0,np.cos(a)]);q=[]
    for r,l,y in((.93,.24,-.085),(1.0,.24,-.07),(1.16,.215,dy*.35),(1.33,.15,dy*.8),(1.42,.0,dy),(1.33,-.15,dy*.8),(1.16,-.215,dy*.35),(1.0,-.24,-.07),(.93,-.24,-.085)):q.append([round(float(v),3) for v in d*r+s*l+np.array([0,y,0])])
    return dict(tipo='tubo',puntos=q,grosor=.017,color='#b98d45',metal=.8,aspero=.28,reflejo=1.1)
fijo=[pl,pan,asa(24,.1),asa(204,.12),arr]
guarda(OUT,A,fijo+pzs,dict(nombre='Paella mediterránea',camara=dict(elevacion=24),vista=dict(encuadre=1.52,altura=.17),sombra=1.6,luz=dict(ambiente=.8,sol=.45),version=1))
