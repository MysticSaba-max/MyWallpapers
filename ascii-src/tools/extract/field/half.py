import numpy as np,sys
from concurrent.futures import ThreadPoolExecutor
def go(a):
    n,src=a; v=np.load(f'work/{src}.npy',mmap_mode='r'); o=np.zeros((600,360,640,3),np.uint8)
    def f(i): o[i]=np.round(np.asarray(v[i]).reshape(360,2,640,2,3).astype(np.float32).mean((1,3)))
    with ThreadPoolExecutor(8) as ex: list(ex.map(f,range(600)))
    np.save(f'work/out/{n}-colours_px.npy',o); print(n,o.shape)
for a in (('field','field_nf'),('aurora','aurora_v')): go(a)
