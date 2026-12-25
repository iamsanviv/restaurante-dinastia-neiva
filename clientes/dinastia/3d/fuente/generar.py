# Genera las texturas, mapas y plato.json del plato 3D a partir de foto.jpg (una sola foto en ángulo).
# pip install opencv-python-headless scipy numpy   ·   python3 generar.py [carpeta para ver los recortes]
# Para otro plato: cambia la foto, los contornos (P), la cámara (CX, CY, R, elevación) y el borde (rim),
# todo en píxeles de la foto. "radio borde" debe imprimir valores cercanos a 1: si no, la cámara está mal.
import os,re,sys,json,tempfile
import cv2,numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt as edt
AQUI=os.path.dirname(os.path.abspath(__file__))+'/';OUT=AQUI+'../'
TMP=(sys.argv[1].rstrip('/') if len(sys.argv)>1 else tempfile.mkdtemp())+'/'

# ===== 1. Recortes =====
im=cv2.imread(AQUI+'foto.jpg');K=3
b=cv2.resize(im,None,fx=K,fy=K,interpolation=cv2.INTER_LANCZOS4)
P={
'pan1':[(36,190),(60,180),(95,158),(115,142),(143,142),(147,190),(156,232),(140,245),(112,272),(98,274),(80,250),(50,215)],
'pan2':[(0,370),(50,360),(100,360),(140,370),(178,392),(180,424),(100,427),(0,427)],
'pan3':[(300,255),(320,232),(345,225),(383,200),(383,292),(365,303),(330,300)],
'romero':[(112,140),(120,125),(155,120),(190,137),(214,170),(226,235),(200,240),(192,205),(172,185),(150,152),(148,182),(140,170),(114,168)],
'burrata':[(107,325),(108,310),(113,290),(125,268),(140,257),(160,251),(185,247),(205,244),(225,247),(245,252),(270,262),(290,280),(297,300),(298,320),(293,333),(280,343),(260,351),(235,355),(212,357),(190,358),(165,355),(140,349),(120,342),(110,335)],
'comida':[(10,330),(25,300),(40,275),(60,268),(100,275),(150,240),(200,226),(260,230),(290,258),(320,280),(345,305),(364,320),(360,350),(330,385),(290,405),(240,418),(170,422),(150,370),(50,360),(30,345)],
}
out=b.copy();col=dict(pan1=(0,255,255),pan2=(255,255,0),pan3=(255,0,255),romero=(0,255,0),burrata=(255,0,0),comida=(0,0,255))
hsv=cv2.cvtColor(b,cv2.COLOR_BGR2HSV);B,G,R=[b[...,i].astype(int) for i in range(3)]
for n,p in P.items():
    m=np.zeros(b.shape[:2],np.uint8);cv2.fillPoly(m,[np.array(p)*K],255)
    if n in('pan1','pan3','pan2','comida'):
        warm=((R-B)>28)
        if n=='comida': warm|=(hsv[...,1]<60)&(R>170)&(cv2.erode(m,np.ones((61,61)))>0)
        gc=np.full(m.shape,cv2.GC_BGD,np.uint8);gc[m>0]=np.where(warm[m>0],cv2.GC_PR_FGD,cv2.GC_PR_BGD)
        cv2.grabCut(b,gc,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
        k=((gc==1)|(gc==3)).astype(np.uint8)*255
        k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(21,21)));k&=m
    elif n=='romero':
        k=(((G-B)>14)&(b.sum(2)<430)&((G-R)>-22)).astype(np.uint8)*255&m
        k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    else: k=m
    c,h=cv2.findContours(k,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE);k[:]=0
    c=sorted(c,key=cv2.contourArea)[::-1];cv2.drawContours(k,c[:1],-1,255,-1)
    k=cv2.GaussianBlur(k,(7,7),0)
    cv2.imwrite(TMP+f'm-{n}.png',k)
    c,_=cv2.findContours((k>127).astype(np.uint8),0,2);cv2.drawContours(out,c,-1,col[n],2)
cv2.imwrite(TMP+'foto3x.png',b);cv2.imwrite(TMP+'masks.png',out[330:1600])

# ===== 2. Texturas y relieves =====
K=3;R=290.;CX,CY=203.,338.;E=np.radians(38.);sE,cE=np.sin(E),np.cos(E)
b=b.astype(np.float32);H,W=b.shape[:2]
M={n:cv2.imread(TMP+f'm-{n}.png',0)/255. for n in('pan1','pan2','pan3','romero','burrata','comida')}
proj=lambda x,y,z:(CX+R*x,CY+R*(z*sE-y*cE))
def samp(a,px,py,o=1,cv=0):
    c=[py*K+1,px*K+1]
    if a.ndim==2:return map_coordinates(a,c,order=o,mode='constant',cval=cv)
    return np.stack([map_coordinates(a[...,i],c,order=o,mode='nearest') for i in range(a.shape[2])],-1)
dil=lambda m,r:(edt(m<.5)<r*K).astype(np.float32)
def low(img,w,q):
    f=4;sm=lambda a:cv2.resize(a,None,fx=1/f,fy=1/f,interpolation=cv2.INTER_AREA)
    i=sm(np.float32(img*w[...,None]));k=sm(np.float32(w))
    i=cv2.GaussianBlur(i,(0,0),q/f);k=cv2.GaussianBlur(k,(0,0),q/f)
    up=lambda a:cv2.resize(a,(img.shape[1],img.shape[0]),interpolation=cv2.INTER_CUBIC)
    return up(i),up(k)
def fill(img,ok,det=None):
    ok=ok.astype(np.float32);acc=np.full_like(img,np.float32(img[ok>0].mean(0)))
    for q in(200,100,50,25,12):
        i,k=low(img,ok,q);c=np.clip(k/.25,0,1)[...,None];acc=acc*(1-c)+c*i/np.maximum(k,1e-3)[...,None]
    if det is not None:acc=acc+det
    a=np.clip((edt(ok>0)-2)/14,0,1)[...,None]
    return img*a+acc*(1-a)
# ---------- plato ----------
rim=[(200,144),(250,148),(300,152),(345,170),(383,186),(383,468),(350,482),(300,498),(250,504),(200,505),(150,503),(100,494),(50,477),(20,462),(0,447),(0,203),(25,186),(55,174),(85,160)]
PERF=[[0,0],[.5,.004],[.56,.018],[.62,.034],[.9,.066],[1,.078]]
h=lambda r:np.interp(r,[p[0] for p in PERF],[p[1] for p in PERF])
th=[];rr=[]
for px,py in rim:
    x=(px-CX)/R;z=((py-CY)/R+.078*cE)/sE;th.append(np.arctan2(z,x));rr.append(np.hypot(x,z))
o=np.argsort(th);th=np.array(th)[o];rr=np.array(rr)[o];print('radio borde',np.round(rr,3))
T=np.arange(180)/180*2*np.pi-np.pi
mean=rr.mean();RT=np.interp(T,np.r_[th-2*np.pi,th,th+2*np.pi],np.r_[rr,rr,rr])
RT=gaussian_filter(RT,3,mode='wrap')
gap=np.min([np.abs((T-t+np.pi)%(2*np.pi)-np.pi) for t in th],0)
RT=RT+np.where(gap>.15,.012*np.cos(T*11),0)*np.clip((gap-.15)/.2,0,1)
N=1024;g=(np.arange(N)+.5)/N*2-1;L=1.0
X,Z=np.meshgrid(g,g)            # normalizado: r=1 es el borde ondulado
r=np.hypot(X,Z);t=np.arctan2(Z,X);rt=np.interp(t,np.r_[T,np.pi],np.r_[RT,RT[0]])
px,py=proj(X*rt,h(np.minimum(r,1)),Z*rt)
bad=np.maximum.reduce([dil(M['pan1'],7),dil(M['pan2'],7),dil(M['pan3'],7),dil(M['romero'],3),dil(M['comida'],9),dil(M['burrata'],3)])
bad[int(395*K):int(452*K),:185*K]=1 # sombra del pan
bad[:,:1*K]=1
ok=(samp(bad,px,py,1,1)<.1)&(px>1)&(px<381)&(r<.905)
img=samp(b,px,py)
i,k=low(img,ok.astype(np.float32),10);hp=(img-i/np.maximum(k,.05)[...,None])*(edt(ok)>12)[...,None]
det=np.zeros_like(img);wt=np.zeros(ok.shape,np.float32);src=np.clip((edt(ok&(r<.9))-12)/30,0,1).astype(np.float32)
for a in(0.6,-0.6,1.2,-1.2,1.9,-1.9,2.6,-2.6,3.14):
    m=cv2.getRotationMatrix2D((N/2-.5,N/2-.5),np.degrees(a),1)
    kk=cv2.warpAffine(src,m,(N,N))*(1-wt);det+=cv2.warpAffine(hp.astype(np.float32),m,(N,N))*kk[...,None];wt+=kk
P=fill(img.astype(np.float32),ok,det)
# perlas del borde donde la foto no las muestra
ov=P.copy()
for j in range(40):
    a=j/40*2*np.pi;c=(int((np.cos(a)*.945+1)/2*N),int((np.sin(a)*.945+1)/2*N))
    base=P[c[1],c[0]];cv2.circle(ov,c,8,tuple(map(float,base*.62)),-1,cv2.LINE_AA);cv2.circle(ov,(c[0]-2,c[1]-3),4,tuple(map(float,np.minimum(base*1.15,250))),-1,cv2.LINE_AA)
P=cv2.GaussianBlur(ov,(0,0),1.2)*(r>.9)[...,None]+P*(r<=.9)[...,None]
cv2.imwrite(OUT+'plato.webp',np.clip(P,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,88])
# ---------- comida ----------
FC=(-.04,-.03);FR=(.60,.54);N=1024
g=(np.arange(N)+.5)/N*2-1;X,Z=np.meshgrid(g,g);r=np.hypot(X,Z)
dome=lambda r:.022+.085*np.sqrt(np.clip(1-(r/.98)**2,0,1))
x=FC[0]+X*FR[0];z=FC[1]+Z*FR[1];px,py=proj(x,dome(r),z)
occ=np.maximum.reduce([dil(M['burrata'],2),dil(M['pan1'],2),dil(M['pan2'],1),dil(M['pan3'],2),dil(M['romero'],2)])
hid=samp(occ,px,py)>.1
al=samp(M['comida'],px,py)
img=samp(b,px,py);ok=(al>.6)&~hid&(r<.97)
oth=img[::-1,::-1];ook=ok[::-1,::-1].astype(float);ook=(edt(ook)>8)*1.
oth2=img[:,::-1];k2=(edt(ok[:,::-1])>8)&(ook==0);oth=np.where(k2[...,None],oth2,oth);ook=np.maximum(ook,k2)
F=np.where((ok|(ook==0))[...,None],img,oth);ok2=ok|(ook>0)
sm=gaussian_filter((edt(ok)>5)*1.,2)*ok
base=fill(oth.astype(np.float32),ook>0);F=np.where(ok[...,None],img,base)
F=img*sm[...,None]+base*(1-sm[...,None])
# bajo y detrás de la burrata: más pasta, tomada del anillo visible
tt=np.arctan2(Z,X)+.75;r2=.64+.26*np.abs(((r/.31)%2)-1);u=(np.cos(tt)*r2+1)/2*N-.5;w=(np.sin(tt)*r2+1)/2*N-.5
Q=np.stack([map_coordinates(F[...,i],[w,u],order=1,mode='nearest') for i in range(3)],-1)
kq=gaussian_filter(np.clip((edt(~ok2)-3)/10,0,1)*(r<.8),3)[...,None];F=F*(1-kq)+Q*kq
A=np.where(hid,(r<.95)*1.,al*(r<.985));A=gaussian_filter(A,1.5)
lum=cv2.cvtColor(np.clip(F,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
det=np.clip((gaussian_filter(lum,3)-gaussian_filter(lum,22))/110+.5,0,1)
Hh=(dome(r)-.022)/.085*.75+det*.25*(np.clip((1-r)*6,0,1));Hh=gaussian_filter(Hh,2)
A2=gaussian_filter((edt(A>.5))/80.,1).clip(0,1)
hb=samp(dil(M['burrata'],2),px,py);Hh=Hh*(1-.45*gaussian_filter(np.clip((edt(hb>.5)-14)/40,0,1),4))
cv2.imwrite(OUT+'comida.webp',np.dstack([np.clip(F,0,255),A*255]).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,88])
cv2.imwrite(OUT+'comida-r.png',cv2.resize((Hh*A2**.6*255).clip(0,255).astype(np.uint8),(256,256),interpolation=cv2.INTER_AREA))
# ---------- burrata ----------
BC=(.0,.155,.003);BR=(.332,.165,.24)
U,V=1024,512
az=(np.arange(U)+.5)/U*2*np.pi;po=(np.arange(V)+.5)/V*(np.pi*.62)
AZ,PO=np.meshgrid(az,po);n=np.stack([np.sin(PO)*np.cos(AZ),np.cos(PO),np.sin(PO)*np.sin(AZ)],-1)
BRa=np.array(BR);v=np.array([0,sE,cE])
vs=v/1.0/BRa;vs/=np.linalg.norm(vs) # dirección de vista en el espacio de la esfera
vb=v/BRa;vb/=np.linalg.norm(vb)
d=n@vb;axis=vb
n2=np.where((d<.12)[...,None],n-2*(d-.12)[...,None]*axis,n);n2/=np.linalg.norm(n2,axis=-1,keepdims=True)
p=n2*BRa*.955+np.array(BC);px,py=proj(p[...,0],p[...,1],p[...,2])
m=cv2.erode((M['burrata']>.5).astype(np.uint8),np.ones((9,9)));cxp,cyp=202.,304.
ins=samp(m.astype(np.float32),px,py,0)
for _ in range(25):
    k=ins<.5;px=np.where(k,px+(cxp-px)*.03,px);py=np.where(k,py+(cyp-py)*.03,py);ins=samp(m.astype(np.float32),px,py,0)
q=samp(b,px,py);cv2.imwrite(OUT+'burrata.webp',np.clip(q,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90])
pes=((q[...,1]-q[...,0])>45)&(q[...,1]<215);pes=gaussian_filter(pes*1.,(5,7))
kn=np.exp(-(((px-197)/15)**2+((py-291)/15)**2)**2)*(d>.12)
l=q.mean(2);dt=np.clip((gaussian_filter(l,3)-gaussian_filter(l,14))/220,-.2,.2)*pes*np.clip(PO/.6,0,1)
cv2.imwrite(OUT+'burrata-r.png',cv2.resize(((pes*.45+kn*.55+dt).clip(0,1)*255).astype(np.uint8),(256,128),interpolation=cv2.INTER_AREA))
# ---------- láminas (volumen.js) ----------
cara={'pan1':None,'pan2':[(0,366),(50,350),(110,355),(145,370),(178,391),(172,396),(100,398),(0,399)],'pan3':[(303,252),(345,225),(383,196),(383,266),(362,282),(335,297),(318,290)],'romero':None}
pie=[]
for nme,pol in cara.items():
    m=M[nme]
    f=m if pol is None else m*(cv2.fillPoly(np.zeros(m.shape,np.uint8),[np.array(pol)*K],1))
    ys,xs=np.where(m>.5);pad=12
    x0,x1,y0,y1=xs.min()-pad,xs.max()+pad,ys.min()-pad,ys.max()+pad
    def crop(a,v=0):
        c=cv2.copyMakeBorder(a,60,60,60,60,cv2.BORDER_CONSTANT,value=v);return c[y0+60:y1+60,x0+60:x1+60]
    mm=crop(m.astype(np.float32));ff=crop(f.astype(np.float32));t3=crop(b)
    er=mm>.9 if nme=='romero' else edt(mm>.5)>5
    if nme=='romero':
        c=crop(b);er=(mm>.5)&(c[...,1]-c[...,0]>26)
    if nme=='pan1': er&=crop(dil(M['romero'],3))<.5
    idx=edt(~er,return_distances=False,return_indices=True);t3=t3[idx[0],idx[1]]
    cv2.imwrite(OUT+nme+'.webp',t3.clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90])
    s=500/ff.shape[0] if nme!='romero' else 1.4
    fm=cv2.resize((ff*255).astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    cv2.imwrite(OUT+nme+'-m.png',fm)
    pie.append(dict(nombre=nme,recorte=[x0/K,y0/K,(x1-x0)/K,(y1-y0)/K]))
cz=b[int(401*K):int(418*K),8*K:166*K];cv2.imwrite(OUT+'corteza.webp',cv2.resize(cz,(512,64),interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90])
json.dump(dict(T=[round(float(q),4) for q in RT],pie=[{**p,'recorte':[round(float(c),2) for c in p['recorte']]} for p in pie]),open(TMP+'geo.json','w'))
sheet=[cv2.resize(cv2.imread(OUT+f),(700,700 if 'burr' not in f else 350)) for f in('plato.webp','comida.webp','comida-r.png')]
cv2.imwrite(TMP+'hoja.png',np.vstack([np.hstack(sheet),np.hstack([cv2.resize(cv2.imread(OUT+f),(700,350)) for f in('burrata.webp','burrata-r.png','pan2.webp')])]))

# ===== 3. plato.json =====
g=json.load(open(TMP+'geo.json'));r={p['nombre']:p['recorte'] for p in g['pie']}
L=lambda n,punto,normal,grosor,**k:dict(tipo='lamina',textura=n+'.webp',mascara=n+'-m.png',recorte=r[n],punto=punto,normal=normal,grosor=grosor,**k)
c=dict(nombre='Spaguetti a la napolitana con burrata',version=1,foto='Foto de la carta 2026 (página 7)',
camara=dict(cx=203,cy=338,radio=290,elevacion=38),luz=dict(ambiente=.72,sol=.4),
piezas=[dict(tipo='plato',textura='plato.webp',color='#7f9a92',espesor=.035,perfil=[[0,0],[.5,.004],[.56,.018],[.62,.034],[.9,.066],[1,.078]],borde=g['T']),
dict(tipo='relieve',textura='comida.webp',relieve='comida-r.png',centro=[-.04,-.03],radio=[.6,.54],base=.022,alto=.105),
dict(tipo='domo',textura='burrata.webp',relieve='burrata-r.png',relieveAlto=.13,centro=[0,.155,.003],radio=[.332,.165,.24]),
L('pan1',[-.33,.07,-.315],[.25,.92,.3],.075,costado='corteza.webp'),
L('pan2',[-.4,.165,.2],[.02,1,.1],.12,costado='corteza.webp'),
L('pan3',[.45,.14,-.25],[-.2,1,.12],.09,costado='corteza.webp'),
L('romero',[0,.155,-.36],[0,.25,1],.018,cuerpo=.02,malla=150)])
s=json.dumps(c,ensure_ascii=False,indent=2)
s=re.sub(r'\[[^\[\]{}]*\]',lambda m:re.sub(r'\s+',' ',m.group(0)),s)
open(OUT+'plato.json','w').write(s+'\n')
