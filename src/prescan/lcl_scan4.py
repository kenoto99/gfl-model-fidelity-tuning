import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
sys.path.insert(0,'/home/claude/pkgO/src')
import O_sampled as OS
p0=json.load(open('/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json'))['best']
for mod in [dict(g=0.0,Rv=0.0,pred=False), dict(g=0.0,Rv=0.0), dict()]:
  for fc in (500,250,100):
    q=dict(p0); q.update(mod); q['fc_cl']=fc
    res=[]
    for Kad in (0,0.25,0.5,1.0,1.5,2.0,3.0):
        r=[]
        for scr in (1.25,5.0):
          for d in (100,300,450):
            S=OS.Sampled(q,scr,d,filt=("LCL",0.10,0.05,0.05,0.0),K_ad=Kad,isens="i2"); S.equilibrium(); r.append(OS.modes(S.linearise())['rho'] if S.eq_res<1e-6 else 9)
        res.append((Kad,round(max(r),3)))
    print(mod,fc,res,flush=True)
