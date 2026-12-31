import numpy as np,json
P=np.load('stroke_pts.npy'); t,x,y,v=P.T
best=max(((np.histogram(t-(1280-x)/s,bins=np.arange(-20,420,.5))[0].astype(float)**2).sum(),s) for s in np.arange(40,52,.1)); sp=best[1]; print('speed px/frame',sp)
u=t-(1280-x)/sp
R=[]; lab=-np.ones(len(P),int); un=np.ones(len(P),bool)
# seeds: at right edge, cluster (u,y)
seeds=[]
for x0 in (1230,):
    m=np.abs(x-x0)<6; U=u[m]; Y=y[m]; used=np.zeros(m.sum(),bool)
    while (~used).sum()>20:
        i=np.nonzero(~used)[0][0]; c=(np.abs(Y-Y[i])<4)&(np.abs(U-U[i])<13)&~used; used|=c
        if c.sum()>40: seeds.append((float(np.median(U[c])),float(np.median(Y[c])),int(c.sum())))
seeds.sort(); print(seeds)
S=[]
for uc,yc,_ in seeds:
    xs=np.arange(1276,-1,-4); ys=np.full(len(xs),np.nan); cur=yc; sl=0; miss=0; mem=np.abs(u-uc)<5.2
    px,py=x[mem],y[mem]
    for i,xx in enumerate(xs):
        k=np.abs(px-xx)<=2; d=py[k]-(cur+sl); q=np.abs(d)<2.0+.25*miss
        if q.sum()>=4: ny=np.median(py[k][q]); sl=.8*sl+.2*(ny-cur) if miss==0 else sl; cur=ny; ys[i]=ny; miss=0
        else: cur+=sl; miss+=1
    ok=~np.isnan(ys); S.append((uc,xs,ys,ok.mean()))
    g=np.nonzero(~ok)[0]; runs=np.split(g,np.nonzero(np.diff(g)>1)[0]+1) if len(g) else []
    print(round(uc,1),'cover %.2f'%ok.mean(),'gaps',[(int(xs[r[-1]]),int(xs[r[0]])) for r in runs if len(r)>4])
# intensity profile over u
pr=[]
for uc,xs,ys,_ in S:
    yy=np.interp(x,xs[::-1],np.nan_to_num(ys,nan=-99)[::-1]); k=(np.abs(u-uc)<8)&(np.abs(y-yy)<1.5); pr.append(np.stack([u[k]-uc,v[k]],1))
pr=np.concatenate(pr); print('profile',[(b,int(np.median(pr[np.abs(pr[:,0]-b)<.3,1]))) for b in np.arange(-5.5,6,.5) if (np.abs(pr[:,0]-b)<.3).sum()>30])
json.dump({'speed':float(sp),'strokes':[{'u':uc,'y':[None if np.isnan(q) else round(float(q),2) for q in ys]} for uc,xs,ys,_ in S]},open('strokes.json','w'))
