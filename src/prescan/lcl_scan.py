import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
sys.path.insert(0,'/home/claude/pkgO/src')
import O_sampled as OS
p=json.load(open('/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json'))['best']
LCL=("LCL",0.10,0.05,0.05,0.0)
for fc in (500, 200, 100, 50):
  q=dict(p); q['fc_cl']=fc
  for Kad in (0.0,0.1,0.2,0.4,0.8,1.5):
    out=[]
    for scr in (1.25,3.0,5.0):
      for d in (100,300,450):
        try:
          S=OS.Sampled(q,scr,d,filt=LCL,K_ad=Kad); S.equilibrium(); md=OS.modes(S.linearise())
          out.append(md['rho'] if S.eq_res<1e-6 else np.nan)
        except Exception as e: out.append(np.nan)
    print(fc,Kad,np.round(out,3))
