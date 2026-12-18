import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
sys.path.insert(0,'/home/claude/pkgO/src')
import O_sampled as OS
p0=json.load(open('/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json'))['best']
q=dict(p0); q.update(g=0.0,Rv=0.0,pred=False)
for Rd in (0.0,0.3,1.0):
  for fc in (500,100,20):
    q['fc_cl']=fc
    S=OS.Sampled(q,3.0,300,filt=("LCL",0.10,0.05,0.05,Rd)); S.equilibrium(); Ad=S.linearise()
    w=np.linalg.eigvals(Ad); w=w[np.argsort(-abs(w))][:6]
    print(Rd,fc,[ (round(abs(z),4), round(abs(np.log(z).imag)/S.Ts/2/np.pi)) for z in w])
  print('  x-block only', np.round(sorted(abs(np.linalg.eigvals(Ad[:6,:6])))[::-1],4))
