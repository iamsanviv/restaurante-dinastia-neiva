from reg2 import *
from arma import *
import pz_entr as pz
from denso import denso
from sup import X0,X1,Z0,Z1,PX
OUT=str(pathlib.Path(__file__).resolve().parents[2]/'entrana');pathlib.Path(OUT).mkdir(parents=True,exist_ok=True)
e,ex,_,_=cams();K=.165;D0=np.array([1.9,-1.,.35]);fin=lambda p:(np.asarray(p,float)-D0)*K;M=Mixto(e,{890:ex[890]})
r4=lambda v:[round(float(q),4) for q in v]
# ---------- superficie de carne, camarones y papas
z=np.load('sup.npz');FS=(484,519,572);HS=np.stack([z[f'H{f}'] for f in FS]);CS=np.stack([z[f'C{f}'] for f in FS]);n,HH,W=HS.shape
g=np.meshgrid(X0+(np.arange(W)+.5)*PX,Z0+(np.arange(HH)+.5)*PX);X,Z=g
ok=~np.isnan(HS);PO=[(-.75,.75),(.25,.45),(.95,-.35),(1.45,-.75),(1.75,-1.3),(2.35,-1.45),(2.7,-1.35),(2.75,-1.75),(3.2,-2.3),(3.85,-2.7),(4.1,-3.05),(4.6,-3.0),(4.95,-2.0),(5.15,-.9),(4.75,.1),(4.6,.6),(4.95,.9),(5.0,2.6),(4.3,3.2),(3.7,3.3),(3.1,2.95),(2.62,2.75),(2.3,2.15),(1.95,1.75),(1.75,2.1),(1.3,2.15),(1.05,2.2),(.5,1.95),(.25,2.05),(0,2.35),(-.35,2.0),(-.85,1.5)]
pm=np.zeros((HH,W),np.uint8);cv2.fillPoly(pm,[np.array([((a-X0)/PX,(b-Z0)/PX) for a,b in PO],np.int32)],255)
sal=np.hypot(X,Z)<1.16;ok&=~sal[None]
for i in range(n):ok[i]=cv2.morphologyEx(ok[i].astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))>0
def dist(m):return cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)
wd=np.stack([dist(cv2.morphologyEx(ok[i].astype(np.uint8),cv2.MORPH_CLOSE,np.ones((31,31)))) for i in range(n)])*np.array([1.,1.,.8])[:,None,None]
g0=[np.ones(3)]*n;rf=CS[2]
for i in(0,1):
    k=ok[i]&ok[2]&(pm>0);g0[i]=np.median(rf[k],0)/np.median(CS[i][k],0)
print('ganancia',np.round(g0,2).tolist())
w=np.clip(wd/90,0,1)**2*ok+1e-9*ok;top=np.nanmax(np.where(ok,HS,-9),0);w*=(np.where(ok,HS,-9)>top-.22);sw=w.sum(0);v=sw>0
H=np.where(v,(np.nan_to_num(HS)*w).sum(0)/np.maximum(sw,1e-12),np.nan)
wc=np.clip(wd/40,0,1)*ok*(np.where(ok,HS,-9)>top-.22);b=wc.argmax(0);bl=np.stack([cv2.GaussianBlur(((b==i)&v).astype(np.float32),(0,0),5) for i in range(n)])*ok+1e-6*ok;C=sum(CS[i]*g0[i]*bl[i][...,None] for i in range(n))/np.maximum(bl.sum(0),1e-9)[...,None]
C=np.clip(C,0,255).astype(np.uint8);fl=-1.34;hole=(~v)&(cv2.dilate(pm,np.ones((25,25)))>0);print('huecos %',round(100*hole[pm>0].mean(),1))
R_=np.random.default_rng(4);ns=lambda q:(lambda t:t/t.std())(cv2.GaussianBlur(R_.normal(size=(HH,W)).astype(np.float32),(0,0),q))
PB=[(-.8,.95),(.2,.55),(.95,-.15),(1.45,-.55),(1.75,-1.05),(2.3,-1.2),(2.7,-1.2),(2.8,-1.75),(3.2,-2.2),(3.75,-2.3),(4.05,-2.38),(4.4,-2.3),(4.75,-1.8),(4.9,-1.0),(4.5,-.1),(4.0,.5),(3.3,.75),(2.7,1.05),(2.2,1.45),(1.9,1.75),(1.4,2.0),(.9,2.05),(.4,1.85),(.1,2.2),(-.35,1.95),(-.85,1.55)]
pb=np.zeros((HH,W),np.uint8);cv2.fillPoly(pb,[np.array([((a-X0)/PX,(b-Z0)/PX) for a,b in PB],np.int32)],255)
sd=cv2.GaussianBlur(cv2.distanceTransform(pb,cv2.DIST_L2,5)-cv2.distanceTransform(255-pb,cv2.DIST_L2,5),(0,0),6)*PX+.035*ns(9)+.012*ns(3)
i5=cv2.imread('f0572.jpg');r_=lambda x0,y0,x1,y1,k:(cv2.resize(i5[y0:y1,x0:x1],None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC),None)
def tex(cajas,k,seed,P,sel=None):
    q=[]
    for bx in cajas:
        t,_=r_(*bx,k);h=cv2.cvtColor(cv2.GaussianBlur(t,(0,0),3),cv2.COLOR_BGR2HSV);q.append((t,np.ones(t.shape[:2],bool) if sel is None else sel(h)))
    return arroz(q,max(HH,W),seed=seed,P=P,ov=P//3)[:HH,:W]
crema=tex([(520,370,610,480),(170,650,300,690),(330,745,440,810),(0,690,60,740)],1.25,3,46,lambda h:(h[...,2]>150)&(h[...,1]<90));carne=tex([(20,790,240,850),(130,755,205,800)],1.25,5,46,lambda h:h[...,2]<150)
bordec=np.clip((sd-.20+.07*ns(26)+.03*ns(6))/.05,0,1);T_=np.clip(crema*np.array([1.12,1.08,1.05]),0,255)*bordec[...,None]+carne*np.array([.78,.70,.66])*(1-bordec[...,None])
baja=(v&(np.nan_to_num(H,nan=9)<-.88)&(np.nan_to_num(H,nan=-9)>-1.22)).astype(np.uint8);baja=cv2.erode(cv2.morphologyEx(baja,cv2.MORPH_OPEN,np.ones((9,9))),np.ones((9,9)));baja[(X>2.2)&(Z>1.0)]=0;wr=cv2.GaussianBlur(baja.astype(np.float32),(0,0),6)[...,None];C2=T_*(1-wr)+C*wr
# charcos de salsa sobre el plato, junto a la carne
ch=np.max([1-np.hypot(X-a,Z-b)/r for a,b,r in((1.45,1.85,.30),(.95,1.98,.24),(1.95,1.62,.26),(1.35,-.62,.26))],0)+.10*ns(20);char=np.clip(ch/.05,0,1)*(sd<0);C2=np.where(char[...,None]>.5,crema*1.06,C2);C2=np.clip(C2,0,255).astype(np.uint8)
lo=np.clip(sd/.16,0,1);Hf=fl+(.30*np.sqrt(lo*(2-lo))+.03*ns(18)*lo+.035*bordec)*(sd>0)+.045*np.sqrt(np.clip(ch*4,0,1))*(char>0);Hf=np.maximum(Hf,fl)
al=(np.clip(np.maximum(np.clip(sd/.012+.5,0,1),char),0,1)*255).astype(np.uint8)
cv2.imwrite('dbg_entr.jpg',cv2.resize(np.hstack([C,(C2*(al[...,None]/255.)).astype(np.uint8),cv2.applyColorMap(np.clip((Hf+1.45)/1.45*255,0,255).astype(np.uint8),cv2.COLORMAP_TURBO)]),None,fx=.6,fy=.6))
cv2.imwrite(OUT+'/comida.webp',np.dstack([C2,al]),[cv2.IMWRITE_WEBP_QUALITY,82]);B0,AL=-1.36,1.26
q=np.clip((Hf-B0)/AL,0,1)*255;R=np.dstack([np.zeros_like(q),cv2.GaussianBlur(al,(0,0),2).astype(np.float32),q]);cv2.imwrite(OUT+'/comida-alto.png',cv2.resize(R,(448,int(448*HH/W)),interpolation=cv2.INTER_AREA).astype(np.uint8))
a,c=fin([X0,B0,Z0]),fin([X1,B0,Z1]);sup=dict(tipo='superficie',textura='comida.webp',relieve='comida-alto.png',caja=r4([a[0],a[2],c[0],c[2]]),base=round(a[1],4),alto=round(AL*K,4),malla=230)
# ---------- platón: contorno medido en dos tomas, simétrico
yr=-.7;pr=np.vstack([M.plane(572,[(0,302),(100,285),(200,282),(300,290),(400,293),(500,294),(600,303),(700,322)],yr),M.plane(572,[(0,1035),(100,1070),(200,1120),(300,1170),(400,1205),(500,1222),(600,1222),(700,1215)],yr),M.plane(890,[(50,1040),(100,1015),(170,1012),(270,1012),(330,1028),(400,1080),(440,1120),(462,1150),(472,1200),(480,1240)],yr)])
pf=fin(pr);q=np.abs(pf[:,[0,2]]);print('contorno',pf[:,[0,2]].round(2).tolist())
def mod(p,t):
    A_,B_,n_=p;return (np.abs(np.cos(t)/A_)**n_+np.abs(np.sin(t)/B_)**n_)**(-1/n_)
th=np.arctan2(q[:,1],q[:,0]);rr=np.hypot(q[:,0],q[:,1]);so=least_squares(lambda p:mod(p,th)-rr,[1.,.55,2.5],loss='soft_l1',f_scale=.03,bounds=([.8,.4,2.35],[1.15,.75,3.5])).x;print('ovalado',so.round(3),'desvío',np.abs(mod(so,th)-rr).mean().round(3))
t=-np.pi+np.arange(180)/180*2*np.pi;lob=1+.012*np.cos(8*t)+.006*np.cos(16*t);bo=mod(so,t)*lob
yf=lambda y:round((y-D0[1])*K,4);BL='#cdc5bd';V='#5d0f22'
pe=[[0,-1.35],[.60,-1.35],[.82,-1.345],[.845,-1.32],[.865,-1.22],[.875,-1.20],[.893,-1.12],[.902,-1.08],[.918,-.98],[.926,-.95],[.94,-.84],[.95,-.76]]
plat=dict(tipo='torno',parejo=.72,borde=[round(float(x),4) for x in bo],perfil=[[r,yf(y),BL] for r,y in pe]+[[.951,yf(-.755),V],[.985,yf(-.70),V],[.995,yf(-.71),V],[.9955,yf(-.72),BL],[1.0,yf(-.78),BL],[.985,yf(-1.0),BL],[.93,yf(-1.25),BL],[.80,yf(-1.5),BL],[.66,yf(-1.6),BL],[0,yf(-1.6),BL]],color=BL,aspero=.28,reflejo=.35)
s0=fin([0,0,0]);W_='#d8d2cb';Y='#cda24c'
sals=dict(tipo='torno',centro=r4(s0),perfil=[[0,-.030,Y],[.148,-.030,Y],[.150,-.028,W_],[.156,-.006,W_],[.160,.0,W_],[.166,.001,W_],[.169,-.004,W_],[.168,-.04,W_],[.158,-.10,W_],[.140,-.15,W_],[.118,-.19,W_],[.108,-.215,W_],[0,-.215,W_]],color=W_,aspero=.22,reflejo=.4)
# ---------- logo del plato, enderezado desde la toma
u0,u1,w0,w1=1.2,2.75,1.95,2.95;N1=420;N2=int(N1*(w1-w0)/(u1-u0));gx,gz=np.meshgrid(np.linspace(u0,u1,N1),np.linspace(w0,w1,N2));p=e.proj(572,np.stack([gx,np.full_like(gx,-1.31),gz],-1)).astype(np.float32);tx=cv2.remap(cv2.imread('f0572.jpg'),p[...,0],p[...,1],cv2.INTER_CUBIC).astype(np.float32)
sa=tx.mean(2);sa=cv2.GaussianBlur(cv2.dilate(sa,np.ones((25,25))),(0,0),9)-sa;am=np.clip((sa-22)/30,0,1)*(tx[...,2]-tx[...,1]>14);k_,l_,s_,_c=cv2.connectedComponentsWithStats((am>.4).astype(np.uint8));ke=np.isin(l_,[i for i in range(1,k_) if 30<s_[i,4]<4000 and N2*.05<_c[i][1]<N2*.88 and N1*.05<_c[i][0]<N1*.95 and s_[i,2]<N1*.3]);am*=cv2.dilate(ke.astype(np.uint8),np.ones((5,5)))
yy_,xx_=np.mgrid[0:N2,0:N1];am*=(yy_<112+.243*xx_)
cv2.imwrite(OUT+'/logo.webp',np.dstack([np.full_like(am,40),np.full_like(am,18),np.full_like(am,110),am*255]).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,90]);cv2.imwrite('dbg_logo.jpg',np.hstack([tx.astype(np.uint8),(255*(1-am))[...,None].repeat(3,2).astype(np.uint8)]))
oc=fin([(u0+u1)/2,-1.335,(w0+w1)/2]);logo=dict(tipo='calco',textura='logo.webp',o=r4(oc),ex=r4([(u1-u0)*K,0,0]),ey=r4([0,0,-(w1-w0)*K]))
# ---------- piezas sueltas (la toma del cliente da la cara que las otras no ven)
A=Atlas();pzs=[];im=cv2.imread('f0440.jpg');MK={n:(f,limpia(m,pz.SAMS[n][1]) if n in pz.SAMS else m) for n,(f,m) in pz.masks().items()}
def suelta(n,c,az,tilt=0,g=.36,rel=.1,k=1.,gira=0,asp=.6,ppu=115.,gan=None):
    m=encoge(MK[n][1],1);ys,xs=np.where(m>127);x0,x1,y0,y1=xs.min()-3,xs.max()+4,ys.min()-3,ys.max()+4;mm=m[y0:y1,x0:x1];c0=rellena(im[y0:y1,x0:x1],mm);dd=hondura(im[y0:y1,x0:x1],mm)
    if gan:c0=np.clip(c0*np.array(gan),0,255).astype(np.uint8)
    a,t_,b_=np.radians([az,tilt,gira]);N_=np.array([np.sin(a)*np.cos(t_),np.sin(t_),np.cos(a)*np.cos(t_)]);x=np.array([np.cos(a),0,-np.sin(a)]);y=np.cross(N_,x);x,y=rot(x,N_,b_),rot(y,N_,b_);h,w_=mm.shape;L=h/ppu*K*k;i=A.add(c0,mm,dd);f_=min(1,w_/h)
    pzs.append(dict(tipo='recorte',textura='piezas.webp',mascara='piezas-forma.png',caja=i,o=r4(fin(c)),ex=r4(x*w_/ppu*K*k),ey=r4(y*L),n=r4(N_*L),cuerpo=round(g*f_,4),realce=round(rel*f_,4),malla=44,aspero=asp,pared=.12))
import pz_entr2 as p2
XD={};GF={484:g0[0]*.86,519:g0[1]*.9,572:np.ones(3)*.97}
def medida(n,f,m,g=.24,rel=.14,sube=0,tapa=None,hunde=.5):
    """La posición, el tamaño y la inclinación salen de la profundidad medida dentro de la silueta."""
    if f not in XD:XD[f]=denso(e,f)
    q=XD[f][cv2.erode(m,np.ones((9,9)))>127];q=q[(q[:,1]>-1.5)&(q[:,1]<.3)];c=np.median(q,0);q=q[np.linalg.norm(q-c,axis=1)<1.2];c=q.mean(0);nn=np.linalg.svd(q[::max(1,len(q)//1500)]-c,full_matrices=False)[2][2]
    vc=e.A@(e.im[f].projection_center()-e.c)/e.R-c;vc/=np.linalg.norm(vc);nn*=np.sign(nn@vc);
    if nn@vc<.80:nn=nn+vc*1.2;nn/=np.linalg.norm(nn)
    t_=np.degrees(np.arcsin(nn[1]));a_=np.degrees(np.arctan2(nn[0],nn[2]));im_=cv2.imread(f'f{f:04d}.jpg');b_,o,x,y,N_=coloca(e,f,m,p=c,tilt=t_,az=a_);x0,y0,x1,y1=b_;mm=m[y0:y1,x0:x1];c0=rellena(im_[y0:y1,x0:x1],mm,None if tapa is None else tapa[y0:y1,x0:x1]);dd=hondura(im_[y0:y1,x0:x1],mm);c0=np.clip(c0*GF[f],0,255).astype(np.uint8)
    k=min(1,190/max(mm.shape));c0,mm,dd=[cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) for q in(c0,mm,dd)];L=np.linalg.norm(y);w_=min(1,np.linalg.norm(x)/L);o=o-N_*L*w_*(g*hunde+rel*.4)+np.array([0,sube,0]);i=A.add(c0,mm,dd)
    pzs.append(dict(tipo='recorte',textura='piezas.webp',mascara='piezas-forma.png',caja=i,o=r4(fin(o)),ex=r4(x*K),ey=r4(y*K),n=r4(N_*L*K),cuerpo=round(g*w_,4),realce=round(rel*w_,4),malla=60,aspero=.42 if n[0]!='p' else .6,pared=.2));print(n,'centro',c.round(2),'tam',round(np.linalg.norm(x),2),round(L,2),'incl',round(t_),'giro',round(a_))
for n,(f,m) in p2.masks().items():
    m=encoge(limpia(m,p2.SAMS[n][1]),1);medida(n,f,m,sube=dict(a=-.22,pb=-.34,pc=-.1).get(n,0),**(dict(g=.12,rel=.10) if n=='carne' else dict(g=.30,rel=.14) if n[0]=='p' else {}))
for a in[('p5',(4.35,-.95,2.75),35,5,.28,.1,1.15),('p3',(4.75,-.78,1.95),75,0,.28,.1,1.15),('p4',(5.35,-.98,2.2),75,10,.28,.1,1.15),('p6',(5.65,-1.05,1.45),88,12,.28,.1,1.2),('p2',(4.75,-.85,1.0),100,45,.28,.1,1.15),('p7',(5.6,-1.0,.65),100,10,.28,.1,1.15),
  ('p9',(5.1,-.55,1.35),110,55,.28,.1,1.1),('p2',(5.05,-.88,.2),125,40,.28,.1,1.1,10),('p8',(5.5,-.98,-.2),115,12,.28,.1,1.15),('p5',(4.55,-.52,1.5),40,50,.28,.1,1.05),('p3',(5.15,-.92,-.75),160,15,.28,.1,.85,70),('p6',(4.35,-1.0,2.2),30,20,.28,.1,1.1),('p1',(4.95,-.45,.75),90,40,.28,.1,1.05),
  ('c1',(2.95,-.80,-1.25),205,35,.24,.12,1.2),('c2',(3.7,-.76,-1.85),200,35,.24,.12,1.2),('c2',(4.3,-.78,-1.15),110,35,.24,.12,1.15,30),('c1',(2.05,-.82,-.55),215,35,.24,.12,1.0,-20),('c3',(3.3,-.72,-1.05),190,60,.24,.12,.95)]:suelta(*a)
mp=M.plane(890,[(138,1080)],-.85)[0];print('mejillón',mp.round(2));suelta('mj',(max(mp[0],-1.15),-.78,mp[2]),70,15,.22,.08,1.35,0,.3)
a0=e.plane(519,[(655,318)],-.42)[0];o_,d_=e.ray(519,[(560,20)]);a1=o_+d_[0]*((-.28-o_[1])/d_[0][1]);print('romero',a0.round(2),a1.round(2));m=MK['rom'][1]
b,o,x,y,N_=coloca(e,519,m,p=a0,tilt=np.degrees(np.arctan2(abs(a0[2]-a1[2]),a1[1]-a0[1])));x0,y0,x1,y1=b;c0=rellena(cv2.imread('f0519.jpg')[y0:y1,x0:x1],m[y0:y1,x0:x1]);c0=np.clip(c0*np.array([.8,1.12,.92]),0,255).astype(np.uint8);i=A.add(c0,m[y0:y1,x0:x1],np.zeros((y1-y0,x1-x0),np.uint8));L=np.linalg.norm(y)*K
base=dict(tipo='recorte',textura='piezas.webp',mascara='piezas-forma.png',caja=i,cuerpo=.014,malla=170,aspero=.8);oo=fin(o+np.array([0,.04,0]));ax=(a1-a0)/np.linalg.norm(a1-a0)
for tt in(0,1.05,2.1):pzs.append(dict(base,o=r4(oo),ex=r4(rot(x,ax,tt)*K),ey=r4(rot(y,ax,tt)*K),n=r4(rot(N_,ax,tt)*L)))
guarda(OUT,A,[plat,sals,logo,sup]+pzs,dict(nombre='Entraña de res en salsa de camarones',camara=dict(elevacion=38),vista=dict(encuadre=1.04,altura=.03,giro=0),sombra=1.25,luz=dict(ambiente=.78,sol=.45),version=1))
