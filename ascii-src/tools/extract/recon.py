import numpy as np,sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from core import *
GEO={'christmas-tree-720p':(6,28/3,1.0714,.6786,-2,-4),'betta-fish-720p':(6,28/3,1.0357,.6786,-2,-4),'jellyfish-720p':(6,28/3,1.0357,.6786,-2,-4),
'aurora-720p':(6,28/3,1.1071,.6429,-2,-4),'field-720p':(6,28/3,1.1071,.6429,-2,-4),'betrayal-720p':(1280/335,720/132,1.083,.69,0,0),
'malenia-720p':(4,720/126,1.083,.667,0,0),'samurai-720p':(16/3,8,1.083,.667,0,0),'tall-near':(12,18,1.05,.667,0,0),'tall-far':(12,18,1.04,.667,0,0),'wide-near':(8,13,1.1,.7,0,0),'wide-far':(8,13,1.12,.7,0,0)}
def paint(geo,idx,s,b):
    H,W=geo.H,geo.W; out=np.zeros((H*W,3),np.float32); cnt=np.zeros(H*W,np.float32)
    for k,sel in geo.sel.items():
        if not len(sel): continue
        c=b[sel][:,None]+geo.T[k][idx[sel]][:,:,None]*s[sel][:,None]
        I=geo.iyx[sel].ravel()
        for q in range(3): out[:,q]+=np.bincount(I,c[...,q].ravel(),H*W)
        cnt+=np.bincount(I,minlength=H*W)
    return (out/np.maximum(cnt,1)[:,None]).reshape(H,W,3)
def psnr(a,b): return 10*np.log10(255**2/np.mean((a.astype(np.float32)-b)**2))
def job(n):
    im=np.asarray(Image.open(f'../look/{n}.png').convert('RGB')).astype(np.float32); H,W=im.shape[:2]; g=Geo(W,H,*GEO[n]); i,s,b,r,e=match(g,im)
    o=np.clip(paint(g,i,s,b),0,255); u,c=np.unique(i[s.max(1)>12],return_counts=True); q=np.argsort(-c)
    Image.fromarray(o.astype(np.uint8)).save(f'../look/r_{n}.png')
    return n,psnr(im,o),g.cols,g.rows,''.join(CH[u[j]] for j in q[:70])
if __name__=='__main__':
    with ProcessPoolExecutor(12) as ex:
        for r in ex.map(job,GEO): print('%-22s PSNR %.2f  %dx%d  %s'%r)
