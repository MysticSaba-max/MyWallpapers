# follow each daisy further at both ends, even when a blade of grass crosses it
import numpy as np,sys,time,pickle; sys.path.insert(0,'work'); from ffit import *; from fpass2 import mask
def pred(L,F):
    a=np.array(L); d=a[:,0]-F; w=np.exp(-abs(d)/7)*np.maximum(a[:,5]-.3,.05); A=np.stack([np.ones_like(d),d],1); H=(A*w[:,None]).T@A+np.diag([1e-9,1e-6]); return np.linalg.solve(H,(A*w[:,None]).T@a[:,1:3])[0]
def ext(a):
    (t,k,va),near=a; v=np.load('work/field_v.npy',mmap_mode='r'); rows=[list(q) for q in t]; add=0
    for dr in (1,-1):
        rows.sort(key=lambda q:q[0]*dr); F=int(rows[-1][0]); bad=0; pend=[]
        while 0<=F+dr<600 and bad<12:
            F+=dr; r=1/max(1e-3,np.polyval(k,F)); x,y=pred(rows[-14:],F)
            if not 5.2<r<78 or x<-r*.9 or x>1280+r*.9 or y>720+r*.8 or y<385: break
            im=np.array(v[F,max(0,int(y-2.6*r)-8):int(y+2.6*r)+8]).astype(np.float32); oy=max(0,int(y-2.6*r)-8); full=np.zeros((720,1280,3),np.float32); full[oy:oy+len(im)]=im
            W=mask([n for n in near.get(F,()) if np.hypot(n[1]-x,n[2]-y)>.3*r],x,y,r,va); best=None
            for ox,oy2 in ((0,0),(.3,0),(-.3,0),(0,.25),(0,-.25)):
                z=refine(full,W,x+ox*r,y+oy2*r,r,va,7,(r*.96,r*1.04))
                if best is None or z[0]>best[0]: best=z
                if best[0]>.75: break
            cc,vis,co,X,Y,r2=best; ok=cc>.42 and vis>.15 and np.hypot(X-x,Y-y)<.3*r+1 and (co[1]).mean()>22
            row=[F,X if ok else x,Y if ok else y,r,va,cc if ok else .3,vis,*(co[0]+co[1]),*(co[0]+co[2]),*co[0]]
            if ok: rows+=pend; pend=[]; rows.append(row); add+=1; bad=0
            else:
                bad+=1
                if vis<.15: bad-=.5
                row[7:]=rows[-1][7:]; pend.append(row)
    rows.sort(key=lambda q:q[0]); return (np.array(rows,np.float32),k,va),add
if __name__=='__main__':
    t0=time.time(); O=pickle.load(open(sys.argv[1],'rb')); near={}
    for a,k,va in O:
        for q in a: z=np.array(q); z[4]=va; near.setdefault(int(q[0]),[]).append(z)
    base=int(sys.argv[2]) if len(sys.argv)>2 else 0; J=[]
    for o in O[base:]: f0,f1=int(o[0][0,0]),int(o[0][-1,0]); J.append((o,{f:near.get(f,[]) for f in list(range(max(0,f0-150),f0))+list(range(f1,min(600,f1+150)))}))
    with ProcessPoolExecutor(30) as ex: R=list(ex.map(ext,J))
    print('added places',sum(r[1] for r in R),'t',round(time.time()-t0)); K=list(O[:base]); idx={}
    for a,k,va in K:
        for q in a: idx.setdefault(int(q[0]),[]).append(q)
    n=0
    for r in sorted(R,key=lambda r:-len(r[0][0])):
        o=r[0]
        if base:
            a=np.array([q for q in o[0] if not any(np.hypot(p[1]-q[1],p[2]-q[2])<.3*q[3] for p in idx.get(int(q[0]),()))])
            if len(a)<8: continue
            # keep the longest piece that is really new
            g=np.split(a,np.where(np.diff(a[:,0])>12)[0]+1); a=max(g,key=len)
            if len(a)<8: continue
            o=(a,o[1],o[2])
            for q in a: idx.setdefault(int(q[0]),[]).append(q)
        K.append(o); n+=1
    print('new kept',n); pickle.dump(K,open('work/flowers0.pkl' if not base else sys.argv[3],'wb'))
