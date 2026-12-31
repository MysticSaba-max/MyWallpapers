# aurora / field: letters in every cell where one is visible + what is left as a soft backdrop
import sys,time; sys.path.insert(0,'work')
import numpy as np,core; from core import *; from recon import GEO,paint
from concurrent.futures import ProcessPoolExecutor
W,H=1280,720; NB=600; OUT='work/out/'
def sat_(cw,ch,fs,base,font='consola'):
    A=np.fromfile('work/tmpl.bin',np.uint8).reshape(len(CH),28,18).astype(np.float32)/255; A=np.repeat(np.repeat(A,8,1),8,2); o=np.zeros((len(CH),A.shape[1]+1,A.shape[2]+1),np.float32); o[:,1:,1:]=np.cumsum(np.cumsum(A,1,dtype=np.float64),2)/(S*S); return o
core.glyph_sat=sat_
AL=" .,:;'*+-~=oO0#%&xv|/\\_^\u00b7i1ltrjczuneaB8$Qs()[]{}<>!"
LW=np.array([.299,.587,.114],np.float32)
def seg(a):
    n,s,e=a; V=grab(D+f'apercus-720p/{n}.mp4',W,H,ss=max(0,s/30-.005) if s else None,n=e-s); N=len(V); g=Geo(W,H,*GEO[n]); al=np.array([c in AL for c in CH]); C=g.rows*g.cols; r=np.arange(C); G=np.zeros((N,C),np.uint8); K=np.zeros((N,C,3),np.uint8); out=np.zeros((N,720,1280,3),np.uint8); prev=None; on=np.zeros(C,bool)
    yy,xx=np.mgrid[0:g.ph,0:g.pw]; Q=np.linalg.qr(np.stack([np.ones(g.ph*g.pw),(xx-xx.mean()).ravel(),(yy-yy.mean()).ravel()],1).astype(np.float32))[0]; Pj=np.eye(len(Q),dtype=np.float32)-(Q@Q.T).astype(np.float32); T={}
    for k in g.sel: Tn=g.T[k]@Pj; n_=np.sqrt((Tn*Tn).sum(1))+1e-6; Th=Tn/n_[:,None]; Th[(n_<.08)|~al]=0; T[k]=(Th,n_)
    for i in range(N):
        im=V[i].astype(np.float32); d=np.einsum('pq,cqk->cpk',Pj,g.cells(im),optimize=True); dl=d@LW; en=(dl*dl).sum(1)+1e-3; q=np.zeros((C,len(CH)),np.float32)
        for k,sel in g.sel.items():
            if len(sel): q[sel]=np.maximum(dl[sel]@T[k][0].T,0)**2
        b=q.argmax(1)
        if prev is not None: b=np.where(on&(q[r,prev]>.72*q[r,b]),prev,b)
        prev=b; s_=np.zeros((C,3),np.float32)
        for k,sel in g.sel.items():
            if len(sel): Th,n_=T[k]; s_[sel]=np.einsum('cpk,cp->ck',d[sel],Th[b[sel]])/n_[b[sel]][:,None]
        l=s_@LW; ok=np.where(on,(q[r,b]>.38*en)&(l>6),(q[r,b]>.5*en)&(l>9)); on=ok
        u=1.4*(s_-l[:,None]); l=np.clip(l,0,235)[:,None]; f=np.minimum(1,l/np.maximum(-u.min(1,keepdims=True),1e-3)); u=u*f; f=np.minimum(1,(255-l)/np.maximum(u.max(1,keepdims=True),1e-3)); s_=np.clip(l+u*f,0,255)*ok[:,None]
        G[i]=np.where(ok,b,0); K[i]=np.round(s_); L=paint(g,b,s_,np.zeros_like(s_)); out[i]=np.clip(np.round(im-L),0,255)
    return n,s,out,G.reshape(N,g.rows,g.cols),K.reshape(N,g.rows,g.cols,3)
if __name__=='__main__':
    t0=time.time(); R={}; J=[(n,s,min(NB,s+20)) for n in sys.argv[1:] for s in range(0,NB,20)]
    with ProcessPoolExecutor(26) as ex:
        for n,s,o,G,K in ex.map(seg,J): R.setdefault(n,{})[s]=(o,G,K)
    for n in R:
        ks=sorted(R[n]); G=np.concatenate([R[n][k][1] for k in ks]); [np.save(f'{OUT}{n}_{t}.npy',np.concatenate([R[n][k][j] for k in ks])) for j,t in ((0,'px'),(1,'g'),(2,'c'))]
        print(n,G.shape,'letters in %.0f%% of cells, change %.3f'%((G>0).mean()*100,(G[1:]!=G[:-1]).mean()),''.join(CH[i] for i in np.argsort(-np.bincount(G.ravel(),minlength=len(CH)))[:40]))
    print('t',round(time.time()-t0))
