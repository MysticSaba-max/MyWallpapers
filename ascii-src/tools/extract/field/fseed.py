# pale spots still left in the cleaned video: try a daisy on each, then follow it both ways
import numpy as np,sys,time,pickle; sys.path.insert(0,'work'); from ffit import *; from fpass2 import mask; from fext import ext
def seeds(a):
    F,near=a; nf=np.load('work/field_nf.npy',mmap_mode='r')[F].astype(np.float32); im=np.load('work/field_v.npy',mmap_mode='r')[F].astype(np.float32); b=nf.min(2); b=np.maximum(nf[...,2]*.8,b); m=nd.gaussian_filter(b-nd.median_filter(b[::4,::4],9).repeat(4,0).repeat(4,1),1.); m[:415]=0; L,n=nd.label(m>32); out=[]
    if not n: return out
    ar=nd.sum(L>0,L,range(1,n+1)); cm=nd.center_of_mass(L>0,L,range(1,n+1))
    for A,(y,x) in zip(ar,cm):
        w=y-YH
        if A<.004*w*w or A<14: continue
        best=None; tr=[]
        for q in (.1,.13,.165):
            r=w*q
            for v in range(5):
                for dx,dy in ((0,0),(.45,0),(-.45,0),(0,.35),(0,-.35)): tr.append((look(im,None,x+dx*r,y+dy*r,r,v,16)[0],x+dx*r,y+dy*r,r,v))
        tr.sort(reverse=True)
        for c0,X,Y,r,v in tr[:4]:
            W=mask([p for p in near if np.hypot(p[1]-X,p[2]-Y)>.45*r],X,Y,r,v); z=refine(im,W,X,Y,r,v,8,(.075*w,.21*w))
            if z and z[1]>.2 and z[2][1].mean()>24 and (best is None or z[0]>best[0]): best=z+(v,)
        if best is None or best[0]<.52: continue
        cc,vis,co,X,Y,r,v=best
        if any(np.hypot(p[1]-X,p[2]-Y)<.3*r for p in near): continue
        out.append([F,X,Y,r,v,cc,vis,*(co[0]+co[1]),*(co[0]+co[2]),*co[0]])
    return out
def go(a): return ext(a)
if __name__=='__main__':
    t0=time.time(); O=pickle.load(open(sys.argv[1],'rb')); near={}
    for a,k,va in O:
        for q in a: z=np.array(q); z[4]=va; near.setdefault(int(q[0]),[]).append(z)
    fr=list(range(4,600,9))
    with ProcessPoolExecutor(30) as ex:
        S=[s for r in ex.map(seeds,[(f,near.get(f,[])) for f in fr]) for s in r]; print('seeds',len(S),'t',round(time.time()-t0),flush=True); S.sort(key=lambda s:-s[5]*s[6]*s[3]**.3); J=[]
        for s in S:
            ka=s[3]/max(4,s[2]-YH); sl=-2.3e-5/ka; k=np.array([sl,1/s[3]-sl*s[0]]); F=int(s[0]); J.append((([s],k,int(s[4])),{f:near.get(f,[]) for f in range(max(0,F-130),min(600,F+130))}))
        R=[r[0] for r in ex.map(go,J,chunksize=1)]
    idx={i:list(v) for i,v in near.items()}; K=list(O); add=0
    for a,k,va in sorted(R,key=lambda r:-(r[0][:,5]>.5).sum()):
        a=np.array([q for q in a if not any(np.hypot(p[1]-q[1],p[2]-q[2])<.35*q[3] for p in idx.get(int(q[0]),()))])
        if len(a)<8: continue
        a=max(np.split(a,np.where(np.diff(a[:,0])>8)[0]+1),key=len); g=a[:,5]>.5
        if len(a)<8 or g.sum()<7 or g.mean()<.5 or np.median(a[g,5])<.57: continue
        K.append((a,k,va)); add+=1
        for q in a: idx.setdefault(int(q[0]),[]).append(q)
    print('added',add,'places',sum(len(a[0]) for a in K[len(O):]),'t',round(time.time()-t0)); pickle.dump(K,open(sys.argv[2],'wb'))
