import numpy as np
n='work/out/samurai-720p'; G=np.load(n+'_g.npy'); C=np.load(n+'_c.npy'); M=np.load('work/samurai_mask.npy').reshape(G.shape); F=len(G)
print('masked %.3f'%M.mean(),'empty under mask before %.3f'%(G[M]==0).mean(),'elsewhere %.3f'%(G[~M]==0).mean())
seen=~M[0]
for t in range(1,F): m=M[t]; G[t][m]=G[t-1][m]; C[t][m]=C[t-1][m]
for t in range(F-2,-1,-1):   # cells hidden since the first frame: take the next visible one
    m=M[:t+1].all(0); G[t][m]=G[t+1][m]; C[t][m]=C[t+1][m]
print('after %.3f'%(G[M]==0).mean()); np.save(n+'_g.npy',G); np.save(n+'_c.npy',C)
