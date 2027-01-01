# the same daisy may have been followed several times: keep one of each, best frames of all, then smooth
import numpy as np,pickle,sys; sys.path.insert(0,'work')
from scipy.signal import savgol_filter
O=[z for z in pickle.load(open('work/flowers0.pkl','rb')) if z[0].ndim==2 and len(z[0])  >=10]; sc=[float((np.maximum(z[0][:,5]-.5,0)*z[0][:,3]).sum()) for z in O]; O=[O[i] for i in np.argsort(sc)[::-1]]
D=[{int(q[0]):q for q in z[0]} for z in O]; K=[]; gone=0
byf={}
for i,(d,z) in enumerate(zip(D,O)):
    hit={}
    for f,q in d.items():
        for k in byf.get(f,()):
            p=K[k]['d'].get(f)
            if p is not None and np.hypot(p[1]-q[1],p[2]-q[2])<.38*max(p[3],q[3]): hit[k]=hit.get(k,0)+1
    best=max(hit,key=hit.get) if hit else None
    if best is not None and hit[best]>=min(5,.2*len(d)) and hit[best]>.5*len(set(d)&set(K[best]['d'])):
        m=K[best]; gone+=1
        if z[2]==m['va'] :   # same drawing: it may carry frames the first one lacks
            for f,q in d.items():
                if f not in m['d'] and abs(q[3]*np.polyval(m['k'],f)-1)<.2: m['d'][f]=q; byf.setdefault(f,set()).add(best)
        continue
    K.append(dict(d=dict(d),k=z[1],va=z[2])); 
    for f in d: byf.setdefault(f,set()).add(len(K)-1)
print('kept',len(K),'merged',gone)
F=[]
for m in K:
    a=np.array([m['d'][f] for f in sorted(m['d'])]); f=a[:,0]; good=(a[:,5]>.62)
    if good.sum()<8: continue
    med=np.median(a[good][:,7:10].mean(1)-a[good][:,13:16].mean(1)); 
    if med<30: continue                      # not a daisy: too dim
    w=a[:,3]**2*np.maximum(a[:,5]-.45,.01); 
    for _ in range(4): k=np.polyfit(f,1/a[:,3],1,w=np.sqrt(w)); e=abs(np.polyval(k,f)*a[:,3]-1); w=a[:,3]**2*np.maximum(a[:,5]-.45,.01)/(1+(e/.03)**2)
    F.append((a,m['k'],m['va']))
print('daisies',len(F),'per frame',sum(len(x[0]) for x in F)/600); sl=np.array([x[1][0]/np.polyval(x[1],0) if 0 else x[1][0] for x in F]); print('slope of 1/r',np.percentile(sl,[5,25,50,75,95]))
L=np.array([len(x[0]) for x in F]); print('len',np.percentile(L,[5,25,50,75,95]))
pickle.dump(F,open('work/flowers3.pkl','wb'))
