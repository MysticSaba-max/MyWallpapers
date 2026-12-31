import numpy as np,sys,os,time
from concurrent.futures import ProcessPoolExecutor
from core import *
from params import src,geo
NF={'christmas-tree-720p':608,'betta-fish-720p':420,'jellyfish-720p':420,'betrayal-720p':600,'malenia-720p':510,'samurai-720p':420,'tall-near':420,'tall-far':420,'wide-near':420,'wide-far':420}
BASE={'christmas-tree-720p':(1,4,12)}
FADE={'christmas-tree-720p':0}
LW=np.array([.299,.587,.114],np.float32)
def load(n,a,b):
    f,(W,H),vf,k=src(n)
    if n in('malenia-720p','samurai-720p'): W,H=1920,1080
    return grab(f,W,H,ss=max(0,a/30-.005) if a else None,n=b-a,vf=vf)
def scores(g,img,allow):
    v=g.cells(img); d=v-v.mean(1,keepdims=True); en=(d*d).sum((1,2)); q=np.zeros((len(v),len(CH)),np.float32); nn=np.zeros((len(v),len(CH)),np.float32); sl=np.zeros((len(v),len(CH)),np.float32)
    dl=d@LW
    for k,sel in g.sel.items():
        if not len(sel): continue
        T=g.T[k]; Tn=T-T.mean(1,keepdims=True); n_=np.sqrt((Tn*Tn).sum(1))+1e-6; Th=Tn/n_[:,None]; Th[(n_<.05)|~allow]=0
        p=np.maximum(np.einsum('cpk,gp->cgk',d[sel],Th,optimize=True),0); q[sel]=(p*p).sum(2); sl[sel]=(dl[sel]@Th.T)/n_
    return q,en,sl
FAM=' .,:;!|\\/-_+=<>[](){}*~\'"^`il1tfrjcvxzuneao08B#%&$Qs'
TREE=' .,:;\'"^*~-=+xvoO%&#W@0\\/|_\u00b7\u00b0'
def charset(n):
    s=TREE if n=='christmas-tree-720p' else FAM
    return n,np.array([c in s for c in CH]),0
    if n=='samurai-720p' or 1:
        g=geo(n); tot=np.zeros(len(CH)); F=NF[n]; fade=FADE.get(n,.5); base=np.array(BASE.get(n,(0,0,0)),np.float32)
        for t in np.linspace(5,F-3,7).astype(int):
            a=load(n,t-1,t+1).astype(np.float32)-base; R=a[1]-np.maximum(fade*a[0]-3*(fade>0),0); q,en,sl=scores(g,R,np.ones(len(CH),bool)); i=q.argmax(1); r=np.arange(len(i)); k=(q[r,i]>.82*en)&(sl[r,i]>25); tot+=np.bincount(i[k],minlength=len(CH))
        al=tot>=max(3,.0012*tot.sum()); return n,al,int(tot.sum())
def seg(a):
    n,s,e,al,mask=a; g=geo(n); fade=FADE.get(n,.5); base=np.array(BASE.get(n,(0,0,0)),np.float32); s0=max(0,s-1); V=load(n,s0,e); N=e-s; C=g.rows*g.cols
    G=np.zeros((N,C),np.uint8); K=np.zeros((N,C,3),np.uint8); prev=None; hi=n in('malenia-720p','samurai-720p'); r=np.arange(C)
    al2=al
    if n=='christmas-tree-720p':
        TX=np.array([c in 'MERYCHISTA' for c in CH]); al2=al|TX; rr=np.arange(C)//g.cols; noT=(rr!=69)[:,None]&(TX&~al)[None]
    for j in range(N):
        t=s+j; c=V[t-s0].astype(np.float32)-base; p=V[t-1-s0].astype(np.float32)-base if t>0 else c
        P=np.maximum(fade*p-3,0) if fade else np.zeros_like(c); R=c-P; q,en,sl=scores(g,R,al2)
        if n=='christmas-tree-720p': q[noT]*=0
        b=q.argmax(1)
        if prev is not None: k=q[r,prev]>.92*q[r,b]; b=np.where(k,prev,b)
        prev=b; ok=(q[r,b]>.22*en)&(sl[r,b]>3)
        # colour: regress V-P(1-a) on a, chroma from the cell mean
        cv=g.cells(c); pv=g.cells(P); S=np.zeros((C,3),np.float32)
        for key,sel in g.sel.items():
            if not len(sel): continue
            T=g.T[key][b[sel]]; Tn=T-T.mean(1,keepdims=True); X=cv[sel]-pv[sel]*(1-T)[:,:,None]; S[sel]=np.einsum('cpk,cp->ck',X,Tn)/((Tn*Tn).sum(1)[:,None]+1e-6)
        if hi: F=S
        else:
            m=np.maximum(np.maximum(g.cells(R),0).mean(1),.01); l=np.maximum(S@LW,0); F=m*(l/np.maximum(m@LW,.3))[:,None]
        ok&=(F.max(1)>4); 
        if mask is not None:
            mk=mask[j]; ok=ok&~mk
        G[j]=np.where(ok,b,0); K[j]=np.where(ok[:,None],np.clip(F,0,255),0)
        if mask is not None and j>0: G[j][mk]=G[j-1][mk]; K[j][mk]=K[j-1][mk]
    return n,s,G,K
if __name__=='__main__':
    todo=sys.argv[1:] or list(NF); t0=time.time()
    with ProcessPoolExecutor(26) as ex:
        AL={}
        for n,al,tot in ex.map(charset,todo): AL[n]=al; print(n,tot,''.join(CH[i] for i in np.nonzero(al)[0]),flush=True)
        jobs=[]
        for n in todo:
            M=np.load('samurai_mask.npy') if n=='samurai-720p' and os.path.exists('samurai_mask.npy') else None
            for s in range(0,NF[n],24): e=min(NF[n],s+24); jobs.append((n,s,e,AL[n],M[s:e] if M is not None else None))
        jobs.sort(key=lambda j:-geo(j[0]).cols); R={}
        for n,s,G,K in ex.map(seg,jobs): R.setdefault(n,{})[s]=(G,K)
    for n in todo:
        ks=sorted(R[n]); g=geo(n); G=np.concatenate([R[n][k][0] for k in ks]).reshape(-1,g.rows,g.cols); K=np.concatenate([R[n][k][1] for k in ks]).reshape(-1,g.rows,g.cols,3)
        np.save(f'out/{n}_g.npy',G); np.save(f'out/{n}_c.npy',K); print(n,G.shape,'filled %.3f'%(G>0).mean(),'glyph change %.4f'%(G[1:]!=G[:-1]).mean())
    print('t',round(time.time()-t0))
