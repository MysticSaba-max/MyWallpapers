# pixel-cell scenes: one colour per cell and frame.  aurora/field: 640x360 smooth backdrop + letters on top
import numpy as np,sys,time
from concurrent.futures import ProcessPoolExecutor
from core import *
from blocks import cov1d,dotmask,blur
from recon import GEO,paint
SC={'christmas-eve-wide-720p':(240,135,'block',600),'solitude-wide-720p':(384,216,'block',600),'seaside-wide-720p':(640,360,'block',630),'waterfall-wide-720p':(640,360,'block',690),'lakeside-wide-720p':(240,135,'dot',630),'sunset-wide-720p':(256,144,'dot',600),'aurora-720p':(640,360,'two',600),'field-720p':(640,360,'two',600)}
W,H=1280,720
OV=" .,:;'\"*+-~=oO0@#%&xv|/\\_^\u00b7\u00b0"
def seg(a):
    n,s,e=a; c,r,kind,_=SC[n]; V=grab(D+f'apercus-720p/{n}.mp4',W,H,ss=max(0,s/30-.005) if s else None,n=e-s); N=e-s; out=np.zeros((N,r,c,3),np.uint8)
    if c==640 and kind=='block': return n,s,np.round(V.reshape(N,r,2,c,2,3).astype(np.float32).mean((2,4))).astype(np.uint8),None,None
    if kind in('block','dot'):
        Ax,Ay=cov1d(W,c),cov1d(H,r)
        if kind=='block':
            wx=np.where(Ax>.99,1,0)+1e-3*Ax; wy=np.where(Ay>.99,1,0)+1e-3*Ay; wx/=wx.sum(0); wy/=wy.sum(0)
            for i in range(N): out[i]=np.clip(np.round(np.einsum('yr,yxq,xc->rcq',wy,V[i].astype(np.float32),wx,optimize=True)),0,255)
        else:
            rad=.49 if 'lake' in n else .45; M=dotmask(W,H,c,r,rad)[...,None]; den=np.einsum('yr,yxq,xc->rcq',Ay,M*M,Ax,optimize=True); bk=.15
            for i in range(N):
                im=V[i].astype(np.float32); C=np.einsum('yr,yxq,xc->rcq',Ay,im*M,Ax,optimize=True)/den
                C=C/(1+bk*.8); out[i]=np.clip(np.round(C),0,255)   # glow (k=.15) is added live
        return n,s,out,None,None
    g=Geo(W,H,*GEO[n]); al=np.array([ch in OV for ch in CH]); Cn=g.rows*g.cols; G=np.zeros((N,Cn),np.uint8); K=np.zeros((N,Cn,3),np.uint8); rr=np.arange(Cn); prev=None; LW=np.array([.299,.587,.114],np.float32)
    yy,xx=np.mgrid[0:g.ph,0:g.pw]; B=np.stack([np.ones(g.ph*g.pw),(xx-xx.mean()).ravel(),(yy-yy.mean()).ravel()],1).astype(np.float32); Q=np.linalg.qr(B)[0]; Pj=np.eye(len(Q),dtype=np.float32)-(Q@Q.T).astype(np.float32)
    for i in range(N):
        im=V[i].astype(np.float32); v=g.cells(im); d=np.einsum('pq,cqk->cpk',Pj,v,optimize=True); en=(d*d).sum((1,2)); q=np.zeros((Cn,len(CH)),np.float32); s_=np.zeros((Cn,3),np.float32); nn={}
        for k,sel in g.sel.items():
            if not len(sel): continue
            Tn=g.T[k]@Pj; n_=np.sqrt((Tn*Tn).sum(1))+1e-6; Th=Tn/n_[:,None]; Th[(n_<.08)|~al]=0; nn[k]=(Th,n_); p=np.maximum(np.einsum('cpk,gp->cgk',d[sel],Th,optimize=True),0); q[sel]=(p*p).sum(2)
        b=q.argmax(1)
        if prev is not None: b=np.where(q[rr,prev]>.88*q[rr,b],prev,b)
        prev=b
        for k,sel in g.sel.items():
            if len(sel): Th,n_=nn[k]; s_[sel]=np.maximum(np.einsum('cpk,cp->ck',d[sel],Th[b[sel]]),0)/n_[b[sel]][:,None]
        ok=(q[rr,b]>.55*en)&((s_@LW)>7); s_=np.minimum(s_,235)*ok[:,None]; G[i]=np.where(ok,b,0); K[i]=np.round(s_)
        L=paint(g,b,s_,np.zeros_like(s_)); out[i]=np.clip(np.round((im-L).reshape(r,2,c,2,3).mean((1,3))),0,255)
    return n,s,out,G.reshape(N,g.rows,g.cols),K.reshape(N,g.rows,g.cols,3)
if __name__=='__main__':
    t0=time.time(); todo=sys.argv[1:] or list(SC); J=[(n,s,min(SC[n][3],s+25)) for n in todo for s in range(0,SC[n][3],25)]; R={}
    with ProcessPoolExecutor(26) as ex:
        for n,s,o,G,K in ex.map(seg,J): R.setdefault(n,{})[s]=(o,G,K)
    for n in todo:
        ks=sorted(R[n]); np.save(f'out/{n}_px.npy',np.concatenate([R[n][k][0] for k in ks]))
        if R[n][0][1] is not None: G=np.concatenate([R[n][k][1] for k in ks]); np.save(f'out/{n}_g.npy',G); np.save(f'out/{n}_c.npy',np.concatenate([R[n][k][2] for k in ks])); print(n,'filled %.3f change %.3f'%((G>0).mean(),(G[1:]!=G[:-1]).mean()),''.join(CH[i] for i in np.argsort(-np.bincount(G.ravel(),minlength=len(CH)))[:28]))
        print(n,'ok',flush=True)
    print('t',round(time.time()-t0))
