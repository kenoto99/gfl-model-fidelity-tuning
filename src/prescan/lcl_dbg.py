import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
sys.path.insert(0,'/home/claude/pkgO/src')
import O_sampled as OS, N3_emt as E
p0=json.load(open('/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json'))['best']
q=dict(p0); q.update(g=0.0,Rv=0.0,pred=False)
S=OS.Sampled(q,3.0,300,filt=("LCL",0.10,0.05,0.05,0.3)); S.equilibrium(); Ad=S.linearise()
print('eq_res',S.eq_res,'plant Phi2 eig',np.abs(np.linalg.eigvals(S.Phi2)))
w,V=np.linalg.eig(Ad); idx=np.argsort(-abs(w))
names=[]
for nm,ln,cx in S.layout(): names += ([f"{nm}{i}.re" for i in range(ln)]+[f"{nm}{i}.im" for i in range(ln)]) if cx else [f"{nm}{i}" for i in range(ln)]
for i in idx[:6]:
    v=abs(V[:,i]); j=np.argsort(-v)[:4]; s=np.log(w[i])/S.Ts; print(np.round(w[i],4),abs(w[i]).round(4),'f',round(abs(s.imag)/2/np.pi),[(names[k],round(v[k],2)) for k in j])
# compare equilibrium with continuous N2
from N2_model import build_n2
c=build_n2(q,3.0,300,("LCL",0.10,0.05,0.05,0.3)); c.equilibrium(); print('N2 x0 first', np.round(c.x0[:4],4))
d=S.unpack(S.z0); print('samp x(SI->pu)', np.round(d['x']/np.array([E.I_PK,E.V_PK,E.I_PK]),4), 'dl',d['dl'])
