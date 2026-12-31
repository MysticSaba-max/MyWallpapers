import numpy as np,json
J=json.load(open('strokes.json')); P=np.load('stroke_pts.npy'); t,x,y,v=P.T; sp=J['speed']; u=t-(1280-x)/sp
xs=np.arange(1276,-1,-4); LOOP={0:852,4:748,5:656,8:656,9:714}
_a,_b=J['strokes'][8]['y'],J['strokes'][9]['y']
for _q,_x in enumerate(xs):
    if _x<684: _a[_q],_b[_q]=_b[_q],_a[_q]   # the two lines cross there: the tracker had swapped them
# loop template traced from the 4K frame (720p px, relative to centre/base line)
A=np.array([(1400,297),(1300,303),(1200,308),(1120,306),(1050,298),(1000,290),(950,277),(900,261),(850,240),(812,218),(780,192),(752,162),(730,132),(712,106),(698,82),(689,58),(686,38),(691,20),(702,12),(713,20),(718,38),(715,58),(706,82),(692,106),(670,142),(640,175),(600,206),(552,236),(500,260),(450,277),(400,289),(330,297),(250,301),(150,300)],float)
A=np.stack([(A[:,0]-702)/6,(A[:,1]-303)/6],1)
from functools import reduce
def catm(P,n=6):
    o=[]
    for i in range(len(P)-1):
        p0,p1,p2,p3=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
        for q in np.arange(n)/n: o.append(.5*((2*p1)+(-p0+p2)*q+(2*p0-5*p1+4*p2-p3)*q*q+(-p0+3*p1-3*p2+p3)*q**3))
    return np.array(o+[P[-1]])
out=[]
for i,s in enumerate(J['strokes']):
    uc=s['u']; ys=np.array([np.nan if q is None else q for q in s['y']])
    # leftward gap: retrack from the left edge
    mem=np.abs(u-uc)<5.2; px,py=x[mem],y[mem]
    if np.isnan(ys[-10:]).all():
        k=px<12; h,e=np.histogram(py[k],bins=np.arange(0,722,3)); 
        # exclude tracks owned by others
        for j,s2 in enumerate(J['strokes']):
            if j!=i and abs(s2['u']-uc)<12 and s2['y'][-3] is not None: h[max(0,int(s2['y'][-3]/3)-2):int(s2['y'][-3]/3)+3]=0
        cur=e[h.argmax()]+1.5; sl=0; miss=0
        for q in range(len(xs)-1,-1,-1):
            if not np.isnan(ys[q]) : break
            k=np.abs(px-xs[q])<=2; d=np.abs(py[k]-(cur+sl))<2.2+.25*miss
            if d.sum()>=4: ny=np.median(py[k][d]); sl=.8*sl+.2*(ny-cur) if miss==0 else sl; cur=ny; ys[q]=ny; miss=0
            else: cur+=sl; miss+=1
    ok=~np.isnan(ys)
    if i in LOOP: ok&=np.abs(xs-LOOP[i])>52
    X=xs[ok].astype(float); Y=ys[ok]
    # drop outliers, smooth
    m=np.array([np.median(Y[max(0,k-7):k+8]) for k in range(len(Y))]); ke=np.abs(Y-m)<2.5; X,Y=X[ke],Y[ke]
    g=np.arange(1284,-8,-8.); sm=[]
    for gx in g:
        w=np.exp(-.5*((X-gx)/22)**2)+1e-9; near=w>1e-3
        if i in LOOP: w=np.where((X-LOOP[i])*(gx-LOOP[i])<0,1e-9,w)
        c=np.polyfit(X-gx,Y,2,w=np.sqrt(w)); sm.append(c[-1])
    V=np.stack([g,np.array(sm)],1)
    if i in LOOP:
        c=LOOP[i]; R=V[V[:,0]>c+60]; L=V[V[:,0]<c-60]; yr,yl=R[-1,1],L[0,1]; T=catm(A,4); T=T[(T[:,0]<58)&(T[:,0]>-58)]; k=(58-T[:,0])/116; T=np.stack([T[:,0]+c,T[:,1]+yr*(1-k)+yl*k],1); V=np.concatenate([R,T,L])
        xa=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(T,axis=0).T))]); ua=uc+(1280-(c+58))/sp+116/sp*xa/xa[-1]; U=np.concatenate([uc+(1280-R[:,0])/sp,ua,uc+(1280-L[:,0])/sp])
    else: U=uc+(1280-V[:,0])/sp
    out.append(np.round(np.stack([V[:,0]/1280,V[:,1]/720,U],1),5)); print(i,round(uc,1),'filled %.2f'%ok.mean(),'y',V[:,1].min().round(1),V[:,1].max().round(1))
json.dump([o.ravel().tolist() for o in out],open('strokes_final.json','w'))
M=np.zeros((420,90,240),bool)
for o in out:
    for t0 in range(420):
        k=np.abs(o[:,2]-t0)<7.5
        for a,b,_ in o[k]:
            cx=a*240; cy=b*90; M[t0,max(0,int(cy-.35)):int(cy+.35)+1,max(0,int(cx-1)):int(cx+1)+1]=True
M=M[:,:90,:240]; np.save('samurai_mask.npy',M.reshape(420,-1)); print('mask',M.mean())
from PIL import Image,ImageDraw
im=Image.open('../look/strokes.png').convert('RGB'); d=ImageDraw.Draw(im)
for o in out: d.line([(a*1280,b*720+14) for a,b,_ in o],fill=(255,255,255))
im.save('../look/strokes_fit.png')
