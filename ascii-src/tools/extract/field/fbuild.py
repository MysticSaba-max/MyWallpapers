# 1) smooth paths + colours -> flower list for the engine   2) the video without its daisies -> work/field_nf.npy
import numpy as np,pickle,json,base64,struct,sys,time; sys.path.insert(0,'work'); from ffit import *
def smooth(f,q,w,at,sg,deg=2):
    out=np.zeros((len(at),q.shape[1])); wm=np.median(w)
    for i,t in enumerate(at):
        d=f-t; s=sg
        for _ in range(5):
            k=w*np.exp(-.5*(d/s)**2)
            if (k>wm*.05).sum()>=deg+3: break
            s*=1.5
        A=np.stack([d**j for j in range(deg+1)],1); H=(A*k[:,None]).T@A+np.diag([1e-12]+[1e-5*k.sum()*s**(2*j) for j in range(1,deg+1)]); out[i]=np.linalg.solve(H,(A*k[:,None]).T@q)[0]
    return out
def path(o):
    a,k,va=o; a=a.astype(np.float64); f=a[:,0]; w=np.maximum(a[:,5]-.35,.02)**2*np.maximum(a[:,6],.03); at=np.arange(f[0],f[-1]+1); r=1/np.maximum(np.polyval(k,at),1e-3)
    p=a[:,1:3]
    w0=w
    for _ in range(2): z=smooth(f,p,w,f,2.4); e=np.hypot(*(p-z).T); w=w0/(1+(e/np.maximum(.8,.07*a[:,3]))**2)
    xy=smooth(f,p,w,at,1.9 if np.median(a[:,3])>12 else 2.8)
    pet=a[:,7:10]; hrt=a[:,10:13]; wc=w*np.clip((a[:,3]-4)/6,.1,1); c=smooth(f,np.concatenate([pet,hrt],1),wc,at,6.,1)
    al=np.clip((r-4.6)/1.8,0,1); 
    if at[0]>0: al*=np.clip((at-at[0]+1)/8,0,1)
    if at[-1]<599: al*=np.clip((at[-1]-at+1)/8,0,1)
    return at.astype(int),xy,r,c,al,va
def fill(a):
    f,L=a; v=np.load('work/field_v.npy',mmap_mode='r'); im=np.array(v[f]).astype(np.float32); W=np.zeros((720,1280),np.float32)
    for x,y,r,va,al in sorted(L,key=lambda q:q[1]):
        c,s,b=RT[va]; m=r*1.12+2.5; X0,X1,Y0,Y1=max(0,int(x-m)),min(1280,int(x+m)+2),max(0,int(y-m*b-2)),min(720,int(y+m*b+2)+2)
        if X1<=X0 or Y1<=Y0: continue
        yy,xx=np.mgrid[Y0:Y1,X0:X1]; dx=(xx-x)/r; dy=(yy-y)/(r*b); ux=c*dx+s*dy; uy=-s*dx+c*dy; i=np.clip(((uy+1.25)/h-.5).round().astype(int),0,N-1); j=np.clip(((ux+1.25)/h-.5).round().astype(int),0,N-1); q=(A0[i,j]>.16).astype(np.float32); q=nd.maximum_filter(q,size=3 if r<11 else 5); W[Y0:Y1,X0:X1]=np.maximum(W[Y0:Y1,X0:X1],np.clip(nd.gaussian_filter(q,.5)*1.3,0,1)*al)
    # grass colour around, never the pale petals of a neighbour
    ok=(1-np.clip(W*1.6,0,1)); pale=np.clip((im[...,2]-105)/25,0,1)*(np.arange(720)[:,None]>380)*(np.abs(im[...,0]-im[...,2])<110); ok=ok*(1-pale); big=np.zeros_like(im); den=np.full((720,1280,1),1e-9,np.float32)
    for sg,wt in ((2.5,1.),(6,.05),(16,.002),(44,.0001)):
        n=nd.gaussian_filter(ok,(sg*1.4,sg))[...,None]; big+=wt*np.stack([nd.gaussian_filter(im[...,k]*ok,(sg*1.4,sg)) for k in range(3)],-1); den+=wt*n
    F=big/den; o=im*(1-W[...,None])+F*W[...,None]; return f,np.clip(np.round(o),0,255).astype(np.uint8),float((W>.5).mean())
if __name__=='__main__':
    t0=time.time(); O=pickle.load(open(sys.argv[1],'rb'))
    with ProcessPoolExecutor(28) as ex: P=list(ex.map(path,O,chunksize=8))
    pw=np.array([228.,243,255]); hw=np.array([250.,229,72]); B=b''; per=[[] for _ in range(600)]; n=0
    for at,xy,r,c,al,va in P:
        keep=(al>0)&(xy[:,0]>-r*1.1)&(xy[:,0]<1280+r*1.1)&(xy[:,1]<720+r*1.1)
        if keep.sum()<3: continue
        i0,i1=np.where(keep)[0][[0,-1]]; s=slice(i0,i1+1); at,xy,r,c,al=at[s],xy[s],r[s],c[s],al[s]; tp=np.clip(c[:,:3]/pw,0,1.25); th=np.clip(c[:,3:]/hw,0,1.25); B+=struct.pack('<HHH',int(at[0]),len(at),va)
        for q in range(len(at)):
            B+=struct.pack('<hhH',int(round(xy[q,0]*24)),int(round(xy[q,1]*24)),int(round(r[q]*400)))+bytes(np.round(tp[q]*200).astype(np.uint8))+bytes(np.round(th[q]*200).astype(np.uint8))+bytes([int(al[q]*255),0]); per[at[q]].append((xy[q,0],xy[q,1],r[q],va,al[q])); n+=1
    kinds=[[a,float(np.deg2rad(t))] for a,t in VAR]; json.dump(dict(kinds=kinds,data=base64.b64encode(B).decode()),open('work/field_flowers.json','w')); print('paths',len(P),'places',n,'%.2f MB'%(len(B)*4/3/1e6),'t',round(time.time()-t0)); pickle.dump(per,open('work/field_per.pkl','wb')); dv=np.concatenate([np.hypot(*(p[1][np.clip((o[0][:,0]-p[0][0]).astype(int),0,len(p[1])-1)]-o[0][:,1:3]).T)[o[0][:,5]>.75] for p,o in zip(P,O)]); print('smoothed vs measured px',np.percentile(dv,[50,90,99,99.9]).round(2),flush=True)
    out=np.zeros((600,720,1280,3),np.uint8); cv=[]
    with ProcessPoolExecutor(28) as ex:
        for f,o,q in ex.map(fill,[(f,per[f]) for f in range(600)],chunksize=4): out[f]=o; cv.append(q)
    np.save('work/field_nf.npy',out); print('covered %.1f%%'%(np.mean(cv)*100),'t',round(time.time()-t0))
    from PIL import Image
    Image.fromarray(np.concatenate([out[f][372:] for f in (60,330,520)],0)).resize((1920,1566)).save('t/nf.png')
