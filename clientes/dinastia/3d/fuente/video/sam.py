import cv2,numpy as np,onnxruntime as o,hashlib,pathlib
so=o.SessionOptions();so.intra_op_num_threads=1
_e=_d=None;pathlib.Path('mk').mkdir(exist_ok=True)
def sam(f,box,pos=(),neg=(),pick=None,pad=.35):
    global _e,_d
    key=hashlib.md5(repr((f,box,pos,neg,pick,pad)).encode()).hexdigest()[:12];fn=f'mk/{key}.png'
    im=cv2.imread(f'f{f:04d}.jpg') if isinstance(f,int) else cv2.imread(f)
    if pathlib.Path(fn).exists():return cv2.imread(fn,0)
    if _e is None:_e=o.InferenceSession('../mod/enc.onnx',so);_d=o.InferenceSession('../mod/dec.onnx',so)
    H,W=im.shape[:2];x0,y0,x1,y1=box;s=max(x1-x0,y1-y0)*(1+2*pad);cx,cy=(x0+x1)/2,(y0+y1)/2
    X0,Y0=int(max(0,cx-s/2)),int(max(0,cy-s/2));X1,Y1=int(min(W,cx+s/2)),int(min(H,cy+s/2))
    c=cv2.cvtColor(im[Y0:Y1,X0:X1],cv2.COLOR_BGR2RGB);h,w=c.shape[:2];k=1024/max(h,w);nh,nw=round(h*k),round(w*k)
    c=cv2.resize(c,(nw,nh),interpolation=cv2.INTER_CUBIC).astype(np.float32);c=(c-[123.675,116.28,103.53])/[58.395,57.12,57.375]
    p=np.zeros((1024,1024,3),np.float32);p[:nh,:nw]=c;a,b=_e.run(None,{'pixel_values':p.transpose(2,0,1)[None]})
    P=[((x-X0)*k,(y-Y0)*k) for x,y in [(x0,y0),(x1,y1),*pos,*neg]];L=[2,3]+[1]*len(pos)+[0]*len(neg)
    s,m=_d.run(None,{'input_points':np.array(P,np.float32)[None,None],'input_labels':np.array(L,np.int64)[None,None],'image_embeddings':a,'image_positional_embeddings':b})
    j=int(s[0,0].argmax()) if pick is None else pick
    m=cv2.resize(m[0,0,j],(1024,1024),interpolation=cv2.INTER_CUBIC)[:nh,:nw];m=cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA)
    out=np.zeros((H,W),np.uint8);out[Y0:Y1,X0:X1]=np.clip(128+m*40,0,255);cv2.imwrite(fn,out);return out
def poly(shape,pts,blur=1.2):
    m=np.zeros(shape,np.uint8);cv2.fillPoly(m,[np.array(pts,np.int32)],255);return cv2.GaussianBlur(m,(0,0),blur)
def hoja(items,fn,T=230,cols=8):
    out=[]
    for n,im,m in items:
        ys,xs=np.where(m>127)
        if len(xs)==0:t=np.zeros((T,T,3),np.uint8)
        else:
            c=im[ys.min():ys.max()+1,xs.min():xs.max()+1].astype(float);a=m[ys.min():ys.max()+1,xs.min():xs.max()+1,None]/255.
            c=(c*a+np.array([230,60,200])*(1-a)).astype(np.uint8);k=T/max(c.shape[:2]);c=cv2.resize(c,None,fx=k,fy=k)[:T,:T];t=np.zeros((T,T,3),np.uint8);t[:c.shape[0],:c.shape[1]]=c
        cv2.putText(t,n,(3,T-6),0,.5,(255,255,255),2);out.append(t)
    while len(out)%cols:out.append(np.zeros((T,T,3),np.uint8))
    cv2.imwrite(fn,np.vstack([np.hstack(out[i:i+cols]) for i in range(0,len(out),cols)]))
