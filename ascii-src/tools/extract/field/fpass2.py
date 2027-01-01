# second look: daisies hidden in clumps. everything already known is masked out
import numpy as np,sys,time,pickle; sys.path.insert(0,'work'); from ffit import *
def alpha(W,x,y,r,v,own=False):
    if not own: cover(W,x,y,r,v); return
    c,s,a=RT[v]; X0,X1,Y0,Y1=max(0,int(x-r*1.1)),min(1280,int(x+r*1.1)+2),max(0,int(y-r*a*1.1)),min(720,int(y+r*a*1.1)+2)
    if X1<=X0 or Y1<=Y0: return
    yy,xx=np.mgrid[Y0:Y1,X0:X1]; dx=(xx-x)/r; dy=(yy-y)/(r*a); ux=c*dx+s*dy; uy=-s*dx+c*dy; i=np.clip(((uy+1.25)/h-.5).round().astype(int),0,N-1); j=np.clip(((ux+1.25)/h-.5).round().astype(int),0,N-1); W[Y0:Y1,X0:X1]*=1-np.clip(A0[i,j]*1.5,0,1)
def mask(near,x,y,r,v):
    W=np.zeros((720,1280),np.float32); L=[n for n in near if abs(n[1]-x)<n[3]+r*1.3 and abs(n[2]-y)<n[3]+r*1.3]
    for n in L:
        if n[2]<=y+1: cover(W,n[1],n[2],n[3],int(n[4]))
    alpha(W,x,y,r,v,True)
    for n in L:
        if n[2]>y+1: cover(W,n[1],n[2],n[3],int(n[4]))
    return W
def frame2(im,near):
    im=im.astype(np.float32); yel=np.clip(np.minimum(im[...,0],im[...,1])-im[...,2]-4,0,None)*(im[...,0]>60); yel[:388]=0; W0=np.zeros((720,1280),np.float32)
    for n in near: cover(W0,n[1],n[2],n[3]*1.05,int(n[4]))
    yel=yel*(W0<.4); c=[]
    for sg in (4.5,3,2,1.4,1.):
        Q=nd.gaussian_filter(yel,sg); mx=nd.maximum_filter(Q,size=int(sg*3)|1); ys,xs=np.where((Q==mx)&(Q>5)); ex=(ys-YH)*.13*.26/sg; k=(ex>.45)&(ex<2.8)&(W0[ys,xs]<.4); c+=[(y,x) for y,x in zip(ys[k],xs[k])]
    F=[]
    for y,x in c:
        if not any(abs(y-b[0])+abs(x-b[1])<2.5 for b in F): F.append((y,x))
    out=[]; F.sort(reverse=True); new=[]
    for rnd in range(2):
        new2=[]
        for i,(y,x) in enumerate(F):
            w=y-YH; ot=list(near)+[n for j,n in enumerate(new) if j!=i and n is not None] if rnd else list(near)+[n for n in new2 if n is not None]
            if rnd and new[i] is None: new2.append(None); continue
            o=[]
            for v in range(5):
                M=mask(ot,x,y,w*.13,v); o+=[(look(im,M,float(x),float(y),w*q,v,16)[0],q,v,M) for q in (.095,.12,.15,.185)]
            o.sort(key=lambda z:-z[0]); b=None
            for cc,q,v,M in o[:3]:
                z=refine(im,M,float(x),float(y),w*q,v,7)
                if z: z=refine(im,mask(ot,z[3],z[4],z[5],v),z[3],z[4],z[5],v,4)
                if z and (b is None or z[0]>b[0]): b=z+(v,)
            ok=b and b[0]>(.45 if rnd==0 else .58) and b[1]>.2 and .07<b[5]/max(4,b[4]-YH)<.23 and b[2][1].mean()>32 and np.hypot(b[3]-x,b[4]-y)<.6*b[5]+1
            new2.append([0,b[3],b[4],b[5],b[6],b[0],b[1],*(b[2][0]+b[2][1]),*(b[2][0]+b[2][2]),*b[2][0]] if ok else None)
        new=new2
    return [n for n in new if n is not None]
def seg2(a):
    f,near=a; v=np.load('work/field_v.npy',mmap_mode='r'); R=frame2(np.array(v[f]),near); 
    for r in R: r[0]=f
    return R
def one_near(a): return a
if __name__=='__main__':
    t0=time.time(); src,dst=sys.argv[1:3]; K=pickle.load(open(src,'rb')); near={}
    for a,k,va in K:
        for q in a: 
            z=np.array(q); z[4]=va; z[3]=1/np.polyval(k,q[0]) if 0 else q[3]; near.setdefault(int(q[0]),[]).append(z)
    from itertools import chain
    with ProcessPoolExecutor(30) as ex: R=np.array(list(chain.from_iterable(ex.map(seg2,[(f,near.get(f,[])) for f in range(600)],chunksize=3))),np.float32)
    np.save('work/ffit_b.npy',R); print('new finds',R.shape,'per frame',len(R)/600,'corr',np.percentile(R[:,5],[10,50,90]).round(2),'r',np.percentile(R[:,3],[5,50,95]).round(1),'t',round(time.time()-t0))
