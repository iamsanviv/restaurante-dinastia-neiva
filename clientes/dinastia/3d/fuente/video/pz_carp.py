from sam import *
SAMS=dict(t1=(152,(152,945,224,995),[(188,970)]),t2=(152,(275,901,343,952),[(310,925)]),t3=(152,(376,992,449,1049),[(400,1020),(430,1020)]),t4=(152,(601,927,667,980),[(632,950)]),
 t5=(152,(267,782,327,826),[(297,805)]),t6=(152,(501,818,560,854),[(530,840)]),t7=(152,(75,840,139,884),[(108,868)]),t8=(152,(375,855,436,897),[(405,880)]))
RG=dict(r1=(152,(385,850,490,1015),[(383,868),(402,880),(425,905),(440,885),(450,870),(478,870),(492,885),(482,905),(455,895),(440,930),(432,985),(420,1012),(405,1008),(398,960),(385,905)]),
 r2=(152,(355,795,495,905),[(352,810),(400,803),(445,850),(480,845),(494,880),(490,905),(470,885),(436,880),(420,850),(385,838),(372,840)]),
 r3=(152,(505,690,590,822),[(515,790),(533,768),(532,735),(540,690),(560,690),(562,750),(582,790),(575,798),(545,822),(530,822)]),
 r4=(152,(134,815,190,892),[(147,816),(156,822),(170,850),(190,875),(178,892),(150,890),(136,862)]))
def verde(im,box,pl,lim=168,cor=.665):
    b,g,r=cv2.split(cv2.GaussianBlur(im.astype(np.float32),(0,0),.5));m=np.clip(128+np.minimum((g/(r+4)-cor)*1300,(lim-r)*7),0,255).astype(np.uint8)
    q=np.zeros_like(m);cv2.fillPoly(q,[np.array(pl,np.int32)],255);q=cv2.dilate(q,np.ones((5,5)));return cv2.min(m,q)
def masks():
    im=cv2.imread('f0152.jpg');M={n:(a[0],sam(*a)) for n,a in SAMS.items()}
    for n,(f,b,p) in RG.items():
        m=verde(im,b,p);k,l,s,_=cv2.connectedComponentsWithStats((m>127).astype(np.uint8));m[~np.isin(l,[i for i in range(1,k) if s[i,4]>40])]=0;M[n]=(f,m)
    return M
if __name__=='__main__':
    im=cv2.imread('f0152.jpg');from arma import limpia
    hoja([(n,im,limpia(m,SAMS[n][1]) if n in SAMS else m) for n,(f,m) in masks().items()],'hc.jpg',260,6)
    cv2.imwrite('hc2.jpg',cv2.resize(im[730:1060],None,fx=2.6,fy=2.6,interpolation=cv2.INTER_CUBIC))
