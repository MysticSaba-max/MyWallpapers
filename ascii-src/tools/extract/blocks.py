import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
def cov1d(n,cols):  # pixel x cell overlap matrix
    s=n/cols; A=np.zeros((n,cols),np.float32)
    for i in range(n):
        for c in range(int(i/s),min(cols,int((i+1-1e-6)/s)+1)): A[i,c]=max(0,min(i+1,(c+1)*s)-max(i,c*s))
    return A
def dotmask(W,H,cols,rows,r,ss=8):
    y=((np.arange(H*ss)+.5)/ss*rows/H)%1-.5; x=((np.arange(W*ss)+.5)/ss*cols/W)%1-.5
    # separable grouping
    m=np.zeros((H,W),np.float32)
    for a in range(ss):
        yy=y[a::ss][:,None]
        for b in range(ss): m+=((yy**2+x[b::ss][None]**2)<r*r)
    return m/(ss*ss)
def blur(a,s):
    k=np.exp(-.5*(np.arange(-int(3*s)-1,int(3*s)+2)/s)**2); k/=k.sum()
    for ax in (0,1): a=np.apply_along_axis(lambda v:np.convolve(np.pad(v,len(k)//2,'edge'),k,'valid'),ax,a)
    return a
def psnr(a,b): return round(float(10*np.log10(255**2/np.mean((a-np.clip(b,0,255))**2))),2)
def job(a):
    n,c,r,kind=a; im=np.asarray(Image.open(f'../look/{n}.png').convert('RGB')).astype(np.float32); H,W=im.shape[:2]
    Ax,Ay=cov1d(W,c),cov1d(H,r); up=lambda C:np.einsum('yr,rcq,xc->yxq',Ay,C,Ax,optimize=True)
    wx=np.where(Ax>.99,1,0)+1e-3*Ax; wy=np.where(Ay>.99,1,0)+1e-3*Ay
    dn=lambda I:np.einsum('yr,yxq,xc->rcq',wy/wy.sum(0),I,wx/wx.sum(0),optimize=True)
    if kind=='block':
        C=dn(im); o=up(C); res=[('block',psnr(im,o))]
        C2=C.copy()
        for _ in range(3): C2+=dn(im-up(C2))
        res.append(('block-it',psnr(im,up(C2)))); o=up(C2)
    else:
        res=[];best=(0,)
        for rad in (.45,.47,.49,.5,.52):
            M=dotmask(W,H,c,r,rad)[...,None]
            num=np.einsum('yr,yxq,xc->rcq',Ay,im*M,Ax,optimize=True); den=np.einsum('yr,yxq,xc->rcq',Ay,M*M,Ax,optimize=True); C=num/den
            for bgk in (0,.05,.1,.15):
                bg=blur(up(C),W/c*1.0)*bgk; num=np.einsum('yr,yxq,xc->rcq',Ay,(im-bg)*M,Ax,optimize=True); C3=num/den; o=up(C3)*M+bg; p=psnr(im,o)
                if p>best[0]: best=(p,rad,bgk); O=o
        res=[best]; o=O
    Image.fromarray(np.clip(o,0,255).astype(np.uint8)).save(f'../look/r_{n}.png'); return n,res
if __name__=='__main__':
    J=[('christmas-eve-wide-720p',240,135,'block'),('solitude-wide-720p',384,216,'block'),('seaside-wide-720p',640,360,'block'),('waterfall-wide-720p',640,360,'block'),('lakeside-wide-720p',240,135,'dot'),('sunset-wide-720p',256,144,'dot')]
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(job,J): print(*r)
