import numpy as np
from concurrent.futures import ProcessPoolExecutor
from core import *
W,H=1280,720
def job(s):
    a0=max(0,s-14); n=min(420,s+30+15)-a0; g=grab(D+'4k/samurai-3840x2160.mp4',W,H,ss=max(0,a0/30-.005) if a0 else None,n=n,vf='scale=1280:720:flags=area').min(3); out=[]
    for t in range(s,min(420,s+30)):
        i=t-a0; lo=np.maximum(g[max(0,i-14)],g[min(len(g)-1,i+14)]).astype(int); d=np.clip(g[i].astype(int)-lo-22,0,255).astype(np.float32)
        r=np.maximum(np.minimum(d-np.roll(d,5,0),d-np.roll(d,-5,0)),0); w=np.maximum(np.maximum(r,np.roll(r,1,0)),np.roll(r,-1,0))>12
        c=np.pad(np.cumsum(w,1),((0,0),(1,0))); X=np.arange(W); a_=np.clip(X-12,0,W); b_=np.clip(X+13,0,W); k=(c[:,b_]-c[:,a_])>=.8*(b_-a_)
        m=(r>12)&k&(r>=np.roll(r,1,0))&(r>np.roll(r,-1,0)); m[:2]=m[-2:]=False; ys,xs=np.nonzero(m)
        S=np.stack([d[ys-1,xs],d[ys,xs],d[ys+1,xs]],1); yy=ys+(S@np.array([-1,0,1]))/S.sum(1)
        out.append(np.stack([np.full(len(xs),t),xs,yy,g[i][ys,xs]],1))
    return np.concatenate(out)
if __name__=='__main__':
    with ProcessPoolExecutor(14) as ex: P=np.concatenate(list(ex.map(job,range(0,420,30))))
    np.save('stroke_pts.npy',P.astype(np.float32)); print(len(P))
