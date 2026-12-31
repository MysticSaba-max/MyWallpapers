# every daisy of a frame: which of the 5 drawings, where, how big. rows: f,x,y,r,variant,corr,visible,petal rgb,heart rgb
import numpy as np,sys
from scipy import ndimage as nd
from concurrent.futures import ProcessPoolExecutor
YH=356.; VAR=[(.665,0.),(.837,-12.9),(.585,6.5),(.92,8.4),(.503,12.8)]
C=np.load('work/daisy.npy').astype(np.float32); N=256; h=2.5/N; g=(np.arange(N)+.5)*h-1.25; gx,gy=np.meshgrid(g,g); RR=np.hypot(gx,gy)
def rot(S,a): x=np.cos(a)*gx-np.sin(a)*gy; y=np.sin(a)*gx+np.cos(a)*gy; return np.stack([nd.map_coordinates(S[...,k],[(y-g[0])/h,(x-g[0])/h],order=1,mode='nearest') for k in range(3)],-1)
Cs=np.mean([rot(C,2*np.pi*i/13) for i in range(13)],0); B0=np.median(Cs[RR>1.2],0); P0=np.clip((Cs[...,2]-B0[2])/(255-B0[2]),0,1)*(RR<1.12); H0=np.clip((Cs[...,0]-Cs[...,2])/175,0,1)*(RR<.36); A0=np.clip((Cs.mean(2)-B0.mean())/90,0,1)*(RR<1.1)
LEV=[5,7,10,14,20,30,46]; MP=[]
for r in LEV:
    s=np.sqrt(max(0,(.55/r)**2))/h; p,q,a=[nd.gaussian_filter(m,s) for m in (P0,H0,A0)]; py,px=np.gradient(p,h); qy,qx=np.gradient(q,h); MP.append((p,q,px,py,qx,qy,a))
def grid(n): t=(np.arange(n)+.5)/n*2.36-1.18; x,y=np.meshgrid(t,t); k=np.hypot(x,y)<1.17; x,y=x[k],y[k]; i=np.clip(((y+1.25)/h-.5).round().astype(int),0,N-1); j=np.clip(((x+1.25)/h-.5).round().astype(int),0,N-1); return x,y,[tuple(m[i,j].astype(np.float64) for m in L) for L in MP]
G={n:grid(n) for n in (16,26,40)}
def bil(im,x,y):
    x=np.clip(x,0,im.shape[1]-1.001); y=np.clip(y,0,im.shape[0]-1.001); i=y.astype(int); j=x.astype(int); a=(x-j)[:,None]; b=(y-i)[:,None]; return (im[i,j]*(1-a)+im[i,j+1]*a)*(1-b)+(im[i+1,j]*(1-a)+im[i+1,j+1]*a)*b
RT=[(np.cos(np.deg2rad(t)),np.sin(np.deg2rad(t)),a) for a,t in VAR]
def look(im,W,x,y,r,v,n,want=False):
    ux,uy,L=G[n]; p,q,px,py,qx,qy,al=L[min(len(LEV)-1,int(np.argmin(abs(np.log(np.array(LEV)/r)))))]; c,s,a=RT[v]; X=x+r*(c*ux-s*uy); Y=y+r*a*(s*ux+c*uy); S=bil(im,X,Y); w=((X>=0)&(Y>=0)&(X<=1279)&(Y<=719)).astype(np.float64)
    if W is not None: w*=1-W[np.clip(Y.round().astype(int),0,719),np.clip(X.round().astype(int),0,1279)]
    sw=w.sum()+1e-6; A=np.stack([np.ones_like(p),p,q],1); Aw=A*w[:,None]; co=np.linalg.solve(Aw.T@A+np.eye(3)*1e-3*sw/100,Aw.T@S); F=A@co; e=S-F; m=(S*w[:,None]).sum(0)/sw; tot=(((S-m)**2)*w[:,None]).sum()+1e-6; er=((e**2)*w[:,None]).sum(); cc=1-er/tot; vis=(w*al).sum()/(al.sum()+1e-6)
    if not want: return cc,vis,co
    gxk=np.outer(px,co[1])+np.outer(qx,co[2]); gyk=np.outer(py,co[1])+np.outer(qy,co[2])       # template slope per colour
    # du = R^-1 D^-1 dc / r + rho u
    J=np.stack([(gxk*c-gyk*s)/r,(gxk*s+gyk*c)/(r*a),gxk*ux[:,None]+gyk*uy[:,None]],-1).reshape(-1,3); d=(F-S).ravel(); ww=np.repeat(w,3); Hs=(J*ww[:,None]).T@J; Hs+=np.diag(np.diag(Hs)*.02+1e-3); return cc,vis,co,np.linalg.solve(Hs,(J*ww[:,None]).T@d)
def ng(r): return 16 if r<8 else 26 if r<17 else 40
def refine(im,W,x,y,r,v,its=8,lock=None):
    best=None
    for i in range(its):
        cc,vis,co,d=look(im,W,x,y,r,v,ng(r),True)
        if best is None or cc>best[0]: best=(cc,vis,co,x,y,r)
        k=r*.22; x+=float(np.clip(d[0],-k,k)); y+=float(np.clip(d[1],-k,k)); r*=float(np.exp(np.clip(d[2],-.12,.12)))
        if lock: r=float(np.clip(r,lock[0],lock[1]))
        if not (3<r<80): break
        if abs(d[0])<.01 and abs(d[1])<.01 and abs(d[2])<.001: break
    return best
def cover(W,x,y,r,v):
    c,s,a=RT[v]; X0,X1,Y0,Y1=max(0,int(x-r*1.1)),min(1280,int(x+r*1.1)+2),max(0,int(y-r*a*1.1)),min(720,int(y+r*a*1.1)+2)
    if X1<=X0 or Y1<=Y0: return
    yy,xx=np.mgrid[Y0:Y1,X0:X1]; dx=(xx-x)/r; dy=(yy-y)/(r*a); ux=c*dx+s*dy; uy=-s*dx+c*dy; i=np.clip(((uy+1.25)/h-.5).round().astype(int),0,N-1); j=np.clip(((ux+1.25)/h-.5).round().astype(int),0,N-1); W[Y0:Y1,X0:X1]=np.maximum(W[Y0:Y1,X0:X1],np.clip(A0[i,j]*1.5,0,1))
def frame(im):
    im=im.astype(np.float32); yel=np.clip(np.minimum(im[...,0],im[...,1])-im[...,2]-6,0,None)*(im[...,0]>70); yel[:384]=0; c=[]
    for sg in (5,3.4,2.3,1.6,1.1):
        Q=nd.gaussian_filter(yel,sg); mx=nd.maximum_filter(Q,size=int(sg*3)|1); ys,xs=np.where((Q==mx)&(Q>7)); ex=(ys-YH)*.13*.26/sg; k=(ex>.45)&(ex<2.6); c+=[(y,x) for y,x in zip(ys[k],xs[k])]
    F=[]
    for y,x in c:
        w=y-YH; o=[(look(im,None,float(x),float(y),w*q,v,16)[0],q,v) for q in (.095,.12,.15,.185) for v in range(5)]; o.sort(reverse=True); b=None
        for cc,q,v in o[:3]:
            z=refine(im,None,float(x),float(y),w*q,v,7)
            if z and (b is None or z[0]>b[0]): b=z+(v,)
        if b and b[0]>.35 and .07<b[5]/max(4,b[4]-YH)<.24: F.append(b)
    F.sort(key=lambda b:-b[4]); keep=[]; W=np.zeros((720,1280),np.float32)
    for b in F:   # near to far; what is hidden by a nearer daisy does not count
        if any(np.hypot((b[3]-k[3])/k[5],(b[4]-k[4])/(k[5]*VAR[k[6]][0]))<.33 for k in keep): 
            j=[i for i,k in enumerate(keep) if np.hypot((b[3]-k[3])/k[5],(b[4]-k[4])/(k[5]*VAR[k[6]][0]))<.33][0]
            continue
        z=[refine(im,W,b[3],b[4],b[5],v,6)+(v,) for v in ({b[6]} if b[0]>.93 else range(5))]; z=max(z,key=lambda q:q[0]); co=z[2]
        if z[0]<.6 or z[1]<.15 or co[1].mean()<35: continue
        keep.append(z); cover(W,z[3],z[4],z[5],z[6])
    return keep
def seg(a):
    s,e=a; v=np.load('work/field_v.npy',mmap_mode='r'); R=[]
    for f in range(s,e):
        for cc,vis,co,x,y,r,va in frame(np.array(v[f])): R.append([f,x,y,r,va,cc,vis,*(co[0]+co[1]),*(co[0]+co[2]),*co[0]])
    return R
if __name__=='__main__':
    import time; t=time.time(); st=int(sys.argv[1]) if len(sys.argv)>1 else 1; fr=list(range(0,600,st)); from itertools import chain
    with ProcessPoolExecutor(28) as ex: R=np.array(list(chain.from_iterable(ex.map(seg,[(f,f+1) for f in fr],chunksize=4))),np.float32)
    np.save('work/ffit%s.npy'%('' if st==1 else st),R); print(R.shape,'per frame',len(R)/len(fr),'t',round(time.time()-t)); q=R[:,5]; print('corr',np.percentile(q,[5,25,50,75]).round(3),'variants',np.bincount(R[:,4].astype(int)),'r/w',np.percentile(R[:,3]/(R[:,2]-YH),[1,10,50,90,99]).round(3))
    from PIL import Image,ImageDraw
    v=np.load('work/field_v.npy',mmap_mode='r'); f=150; im=Image.fromarray(np.array(v[f])[380:]).resize((2560,1360),3); d=ImageDraw.Draw(im); col=['red','yellow','cyan','magenta','orange']
    for q in R[R[:,0]==f]: X,Y=(q[1]+.5)*2,(q[2]+.5-380)*4*.5*2*.5*2; a=VAR[int(q[4])][0]; X,Y=(q[1]+.5)*2,(q[2]+.5-380)*4; d.ellipse([X-q[3]*2,Y-q[3]*a*4,X+q[3]*2,Y+q[3]*a*4],outline=col[int(q[4])],width=2)
    im.resize((1920,1020)).save('t/fit.png')
