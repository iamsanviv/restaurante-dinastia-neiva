# malla + textura -> un solo HTML
import numpy as np,cv2,base64,sys
sal,nom,out=sys.argv[1:4];q=np.load(sal+'.npz');V,F,uv=q['V'],q['F'],q['uv'];k=1.45
p=np.round(np.clip(V[:,[0,2,1]]*[1,1,-1]/k,-1,1)*32767).astype('<i2');t=np.round(np.clip(uv*[1,1],0,1)*65535).astype('<u2');idx=F.astype('<u4') if len(V)>65535 else F.astype('<u2')
im=cv2.imencode('.webp',cv2.imread(sal+'.jpg'),[cv2.IMWRITE_WEBP_QUALITY,82])[1].tobytes();b=lambda a:base64.b64encode(a if isinstance(a,bytes) else a.tobytes()).decode()
h=open('visor.html').read().replace('/*THREE*/',open('v3/three.min.js').read()).replace('__P__',b(p)).replace('__T__',b(t)).replace('__I__',b(idx)).replace('__W__','data:image/webp;base64,'+b(im)).replace('__IDX__','Uint32Array' if idx.dtype.itemsize==4 else 'Uint16Array').replace('__NOM__',nom)
open(out,'w').write(h);print('html',len(h)//1024,'KB','textura',len(im)//1024,'KB','caras',len(F))
