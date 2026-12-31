import subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
D='C:/Users/Saba/Documents/GitHub/MyWallpapers/dwcminh/'
CH=''.join(chr(c) for c in range(32,127))+'\u00a8\u00b0\u00b7\u2022'
S=24 # fine samples per cell axis
def glyph_sat(cw,ch,fs,base,font='consola'):
    """summed-area tables of coverage on a fine lattice (one cell). fs,base in units of cell height"""
    H=int(round(ch*S)); W=int(round(cw*S)); f=ImageFont.truetype(f'C:/Windows/Fonts/{font}.ttf',fs*H)
    out=np.zeros((len(CH),H+1,W+1),np.float32)
    for i,c in enumerate(CH):
        im=Image.new('L',(W,H)); d=ImageDraw.Draw(im); w=d.textlength(c,font=f); d.text((W/2-w/2,base*H),c,font=f,fill=255,anchor='ls')
        out[i,1:,1:]=np.cumsum(np.cumsum(np.asarray(im,np.float32)/255,0),1)/(S*S)
    return out
def box(sat,cw,ch,x0,y0,pw,ph):
    """coverage of ph x pw unit pixels whose top-left is (x0,y0) relative to cell origin, in video px"""
    n,H,W=sat.shape; H-=1;W-=1
    xs=np.clip((x0+np.arange(pw+1))/cw*W,0,W); ys=np.clip((y0+np.arange(ph+1))/ch*H,0,H)
    xi=np.minimum(xs.astype(int),W-1); yi=np.minimum(ys.astype(int),H-1); xf=(xs-xi).astype(np.float32); yf=(ys-yi).astype(np.float32)
    a=sat[:,yi]*(1-yf)[None,:,None]+sat[:,yi+1]*yf[None,:,None]
    a=a[:,:,xi]*(1-xf)+a[:,:,xi+1]*xf
    return np.diff(np.diff(a,axis=1),axis=2)
def grab(f,w,h,ss=None,n=None,vf=None,t0=None):
    c=['ffmpeg','-v','error']+(['-ss',str(ss)] if ss else [])+['-i',f]+(['-vf',vf] if vf else [])+(['-frames:v',str(n)] if n else [])+['-f','rawvideo','-pix_fmt','rgb24','-']
    p=subprocess.run(c,capture_output=True,stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(p,np.uint8).reshape(-1,h,w,3)
class Geo:
    def __init__(s,W,H,cw,ch,fs,base,ox=0,oy=0,font='consola'):
        s.W,s.H,s.cw,s.ch=W,H,cw,ch
        s.cols=int(np.ceil((W-ox)/cw-1e-3)); s.rows=int(np.ceil((H-oy)/ch-1e-3)); s.pw=int(np.ceil(cw-1e-6)); s.ph=int(np.ceil(ch-1e-6))
        X=ox+np.arange(s.cols)*cw; Y=oy+np.arange(s.rows)*ch
        s.px=np.round(X-1e-6).astype(int); s.py=np.round(Y-1e-6).astype(int)
        fx=np.round(s.px-X,3); fy=np.round(s.py-Y,3)
        s.ux,s.ix=np.unique(fx,return_inverse=True); s.uy,s.iy=np.unique(fy,return_inverse=True)
        sat=glyph_sat(cw,ch,fs,base,font); s.T={}
        for a,x in enumerate(s.ux):
            for b,y in enumerate(s.uy): s.T[(a,b)]=box(sat,cw,ch,x,y,s.pw,s.ph).reshape(len(CH),-1)
        s.sel={(a,b):np.nonzero(((s.iy[:,None]==b)&(s.ix[None,:]==a)).ravel())[0] for a in range(len(s.ux)) for b in range(len(s.uy))}
        s.iyx=(np.clip(s.py[:,None]+np.arange(s.ph),0,H-1)[:,None,:,None]*W+np.clip(s.px[:,None]+np.arange(s.pw),0,W-1)[None,:,None,:]).reshape(s.rows*s.cols,-1)
    def cells(s,img): return img.reshape(-1,img.shape[-1])[s.iyx]  # cells,pix,ch
def match(geo,img,ret=False):
    """best glyph per cell with free bg; returns idx, s(3), b(3), resid, energy"""
    v=geo.cells(img.astype(np.float32)); n=len(v); idx=np.zeros(n,int); sc=np.zeros((n,3),np.float32); en=np.zeros(n,np.float32); ex=np.zeros(n,np.float32)
    m=v.mean(1,keepdims=True); d=v-m; en=(d*d).sum((1,2)); bg=np.zeros((n,3),np.float32)
    for k,sel in geo.sel.items():
        if not len(sel): continue
        T=geo.T[k]; tm=T.mean(1,keepdims=True); Tn=T-tm; nn=np.sqrt((Tn*Tn).sum(1))+1e-6; Th=Tn/nn[:,None]
        Th[nn<.05]=0
        p=np.einsum('cpk,gp->cgk',d[sel],Th,optimize=True); p=np.maximum(p,0); q=(p*p).sum(2); g=q.argmax(1); r=np.arange(len(sel))
        idx[sel]=g; ex[sel]=q[r,g]; s_=p[r,g]/nn[g][:,None]; sc[sel]=s_; bg[sel]=m[sel,0]-s_*tm[g]
    return idx,sc,bg,en-ex,en
