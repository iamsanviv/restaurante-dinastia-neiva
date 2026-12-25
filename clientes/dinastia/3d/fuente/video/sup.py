from denso import *
X0,X1,Z0,Z1,PX=-1.3,5.7,-3.5,3.4,.0078
W=int((X1-X0)/PX);HH=int((Z1-Z0)/PX)
def splat(e,f,cap=()):
    X=denso(e,f);im=cv2.imread(f'f{f:04d}.jpg').astype(np.float32);g=np.zeros((1280,720))
    for ax in(0,1):
        d=np.linalg.norm(np.diff(X,axis=ax),axis=-1);s=[slice(None)]*2;s[ax]=slice(1,None);t=[slice(None)]*2;t[ax]=slice(None,-1);g[tuple(s)]=np.maximum(g[tuple(s)],d);g[tuple(t)]=np.maximum(g[tuple(t)],d)
    ok=(g<.07);ok[:6]=ok[-6:]=0;ok[:,:6]=ok[:,-6:]=0
    for a,b,c,d in cap:ok[b:d,a:c]=0
    b,gr,r=cv2.split(im);ver=cv2.dilate(((gr-r>-14)&(gr-b>14)&(r<190)).astype(np.uint8),np.ones((7,7)))
    if f in(484,519):ver[330:]=0;ver[:,:480]=0;ok&=ver==0
    k=3;big=lambda a:cv2.resize(a.astype(np.float32),None,fx=k,fy=k,interpolation=cv2.INTER_LINEAR);Xb=big(X);ib=np.dstack([big(im[...,i]) for i in range(3)]);ob=big(ok*1.)>.95
    P=Xb[ob];C=ib[ob];u=((P[:,0]-X0)/PX).astype(int);v=((P[:,2]-Z0)/PX).astype(int);q=(u>=0)&(u<W)&(v>=0)&(v<HH)&(P[:,1]>-1.6)&(P[:,1]<.45);P,C,u,v=P[q],C[q],u[q],v[q]
    o=np.argsort(P[:,1],kind='stable');H=np.full((HH,W),np.nan);H[v[o],u[o]]=P[o,1];c=np.zeros((HH,W,3),np.float32);c[v[o],u[o]]=C[o];return H,c
if __name__=='__main__':
    e,_=entr();D={}
    for f,cap in((572,[(270,1025,450,1075)]),(484,[]),(519,[(330,1020,390,1075)])):D[f]=splat(e,f,cap)
    np.savez('sup.npz',**{f'H{f}':D[f][0] for f in D},**{f'C{f}':D[f][1] for f in D})
    o=[]
    for f in D:
        H,c=D[f];o.append(np.hstack([c.astype(np.uint8),cv2.applyColorMap((np.nan_to_num(np.clip((H+1.5)/1.7,0,1))*255).astype(np.uint8),cv2.COLORMAP_TURBO)]))
    a,b=D[572][0],D[484][0];k=~np.isnan(a)&~np.isnan(b);print('572 vs 484',k.sum(),np.nanmedian(abs(a-b)[k]).round(3),np.median((a-b)[k]).round(3));b=D[519][0];a=D[484][0];k=~np.isnan(a)&~np.isnan(b);print('484 vs 519',np.median(abs(a-b)[k]).round(3),np.median((a-b)[k]).round(3))
    cv2.imwrite('sup.jpg',cv2.resize(np.vstack(o),None,fx=.62,fy=.62,interpolation=cv2.INTER_AREA))
