# join the finds into flowers that live through time, then fill the holes and follow each one until it leaves
import numpy as np,sys,time,pickle; sys.path.insert(0,'work'); from ffit import *; from fpass2 import mask
TA=[a for a,_ in VAR]
def link(R,gap=14):
    T=[];act=[]
    for f in range(600):
        d=R[R[:,0]==f]; used=np.zeros(len(d),bool); na=[]
        P=[]
        for t in act:
            l=t[-1]; m=[q for q in t if q[0]>=l[0]-14]
            if len(m)>=5: a=np.array(m); vx,vy=[np.polyfit(a[:,0]-l[0],a[:,k],1) for k in (1,2)]; p=(np.polyval(vx,f-l[0]),np.polyval(vy,f-l[0]))
            else: p=(l[1],l[2]+.4*(f-l[0]))
            P.append(p)
        C=[]
        for i,t in enumerate(act):
            l=t[-1]
            for j in range(len(d)):
                e=np.hypot(d[j,1]-P[i][0],d[j,2]-P[i][1]); lim=min(6,1.2+.10*l[3]+.12*(f-l[0])); 
                if e<lim and abs(np.log(d[j,3]/l[3]))<.22: C.append((e+(0 if d[j,4]==l[4] else 1.),i,j))
        C.sort(); ui=set()
        for e,i,j in C:
            if i in ui or used[j]: continue
            act[i].append(d[j]); ui.add(i); used[j]=True
        for i,t in enumerate(act): (na if f-t[-1][0]<gap else T).append(t)
        act=na+[[d[j]] for j in range(len(d)) if not used[j]]
    return T+act
def follow(a):
    t,near=a; v=np.load('work/field_v.npy',mmap_mode='r'); t=np.array(t); w=np.zeros(5); np.add.at(w,t[:,4].astype(int),np.maximum(t[:,5]-.55,0)**2*t[:,3]); va=int(w.argmax()); g_=t[(t[:,4]==va)&(t[:,5]>.62)]
    if len(g_)<6: return None
    # 1/size is a straight line in time, and its slope is nearly known: the camera moves at one steady speed
    f,q,ww=g_[:,0],1/g_[:,3],g_[:,3]**2*(g_[:,5]-.5); kap=np.median(g_[:,3]/(g_[:,2]-YH)); b0=-2.3e-5/kap; fm=np.average(f,weights=ww)
    for _ in range(6):
        W0=ww.sum(); fm=(ww*f).sum()/W0; qm=(ww*q).sum()/W0; lam=((qm*.03)**2)/((abs(b0)*.3)**2)*W0/8; bb=((ww*(f-fm)*(q-qm)).sum()+lam*b0)/((ww*(f-fm)**2).sum()+lam); k=np.array([bb,qm-bb*fm]); e=abs(np.polyval(k,f)-q)*g_[:,3]; ww=g_[:,3]**2*(g_[:,5]-.5)/(1+(e/.04)**2)
    D={int(z[0]):z for z in g_ if abs(np.polyval(k,z[0])*z[3]-1)<.12}
    if len(D)<6: return None
    def one(F,x,y):
        r=1/max(1e-3,np.polyval(k,F)); 
        if not 4<r<75: return None
        im=np.array(v[F]).astype(np.float32); W=mask([n for n in near.get(F,()) if np.hypot(n[1]-x,(n[2]-y))>.3*r],x,y,r,va)
        z=refine(im,W,x,y,r,va,6,(r*.985,r*1.015)); cc,vis,co,X,Y,r2=z
        return [F,X,Y,r,va,cc,vis,*(co[0]+co[1]),*(co[0]+co[2]),*co[0]]
    out={}; fs=sorted(D); 
    for F in range(fs[0],fs[-1]+1):
        if F in D and D[F][5]>.8: x,y=D[F][1:3]
        else: i=np.searchsorted(fs,F); a0,b0=D[fs[max(0,i-1)]],D[fs[min(len(fs)-1,i)]]; u=0 if b0[0]==a0[0] else (F-a0[0])/(b0[0]-a0[0]); x,y=a0[1]*(1-u)+b0[1]*u,a0[2]*(1-u)+b0[2]*u
        z=one(F,x,y)
        if z and (np.hypot(z[1]-x,z[2]-y)<.35*z[3]+1): out[F]=z
    for dr in (1,-1):
        F=fs[-1] if dr>0 else fs[0]; bad=0; last=F
        while 0<=F+dr<600 and bad<16:
            F+=dr; ks=sorted(out,key=lambda q:abs(q-last))[:12]
            if len(ks)<4: break
            a=np.array([out[q] for q in ks]); px,py=[np.polyval(np.polyfit(a[:,0],a[:,j],1),F) for j in (1,2)]; r=1/max(1e-3,np.polyval(k,F))
            if not 4.5<r<75 or px<-r or px>1280+r or py>720+r: break
            z=one(F,px,py)
            if z and z[5]>.5 and z[6]>.12 and np.hypot(z[1]-px,z[2]-py)<.25*r+1 and np.mean(z[7:10])-np.mean(z[13:16])>25: out[F]=z; bad=0; last=F
            else: bad+=1
    return np.array([out[q] for q in sorted(out)],np.float32),k,va
if __name__=='__main__':
    t0=time.time(); K=pickle.load(open('work/flowers1.pkl','rb')); T=[]
    for a,k,va in K: q=np.array(a); q[:,4]=va; T.append(list(q))
    N_=[t for q in ('ffit','ffit_b') for t in link(np.load(f'work/{q}.npy')) if len(t)>=6]; print('known',len(T),'new',len(N_),flush=True); T0_=T; T=T+N_; near={}
    for t in T0_+[t for t in link(np.load('work/ffit_b.npy')) if len(t)>=8]:
        for q in t: near.setdefault(int(q[0]),[]).append(q)
    with ProcessPoolExecutor(30) as ex: O=[o for o in ex.map(follow,[(t,{int(q):near.get(int(q),[]) for q in range(max(0,int(t[0][0])-200),min(600,int(t[-1][0])+200))}) for t in sorted(T,key=lambda t:-len(t))]) if o is not None]
    pickle.dump(O,open('work/flowers0.pkl','wb')); print('flowers',len(O),'per frame',round(sum(len(o[0]) for o in O)/600,1),'t',round(time.time()-t0))
