import numpy as np
from concurrent.futures import ProcessPoolExecutor
from core import *
from recon import GEO,paint,psnr
def gblur(a,s):
    from numpy.fft import rfft2,irfft2,fftfreq,rfftfreq
    H,W=a.shape[:2]; p=int(3*s)+2; a=np.pad(a,((p,p),(p,p),(0,0)),'constant'); h,w=a.shape[:2]
    K=np.exp(-2*np.pi**2*s*s*(fftfreq(h)[:,None]**2+rfftfreq(w)[None]**2)); o=np.stack([irfft2(rfft2(a[...,c])*K,(h,w)) for c in range(a.shape[2])],-1); return o[p:p+H,p:p+W].astype(np.float32)
def src(n):
    if n.startswith(('tall','wide')) : return D+f'banniere/{n}.mp4',(1080,1080) if n[0]=='t' else (2160,728),None,1
    b=n[:-5]
    if b in('malenia','samurai'): return D+f'4k/{b}-3840x2160.mp4',(1920,1080),'scale=1920:1080:flags=area',1.5
    return D+f'apercus-720p/{n}.mp4',(1280,720),None,1
def geo(n):
    f,(W,H),vf,k=src(n); cw,ch,fs,ba,ox,oy=GEO[n]; return Geo(W,H,cw*k,ch*k,fs,ba,ox*k,oy*k)
def job(n):
    f,(W,H),vf,k=src(n); a=grab(f,W,H,n=110,vf=vf,ss=5); r=a.max(3).astype(np.float32); T=len(r); rat=[]
    for t in range(2,T-8,2):
        c=r[t]; m=(c>90)&(r[t+1]<c*.8)&(r[t-1]<c*1.05)
        for j in range(2,7): m&=(r[t+j]<=r[t+j-1]+4)
        ys,xs=np.nonzero(m); s=slice(None,None,max(1,len(ys)//150)); rat.append(r[t-1:t+7,ys[s],xs[s]].T)
    q=np.concatenate(rat); tr=np.round(np.median(q/q[:,1:2],0),3).tolist()
    im=a[60].astype(np.float32); base=np.median(im.reshape(-1,3),0); g=geo(n); i,s,b,_,e=match(g,im-base); ok=s.max(1)>10; s=s*ok[:,None]; L=paint(g,i,s,np.zeros_like(s))
    R=im-base-L; best=[]
    B=[(sg,gblur(L,sg*g.ch)) for sg in (.25,.35,.5,.7,1,1.4,2,3)]
    for i1 in range(len(B)):
        for i2 in range(i1+1,len(B)):
            X=np.stack([B[i1][1].ravel(),B[i2][1].ravel()],1); G=X.T@X; c=np.linalg.solve(G+np.eye(2)*1e-3,X.T@R.ravel())
            if c.min()<0: 
                c=np.maximum(X.T@R.ravel()/np.diag(G),0); c[np.argmin(c)]=0
            best.append((round(float(((R-X.dot(c).reshape(R.shape))**2).mean()),2),B[i1][0],B[i2][0],np.round(c,3).tolist()))
    best.sort(key=lambda x:x[0]); o=L+base; 
    return n,len(q),tr,'base',base.tolist(),'noglow',round(float((R**2).mean()),2),'psnr0',round(float(psnr(im,np.clip(o,0,255))),2),best[:3],'psnr1',round(float(10*np.log10(255**2/best[0][0])),2)
if __name__=='__main__':
    with ProcessPoolExecutor(10) as ex:
        for r in ex.map(job,[x for x in GEO if x not in('aurora-720p','field-720p')]): print(*r)
