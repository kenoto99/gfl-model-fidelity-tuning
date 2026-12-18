import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
sys.path.insert(0,'/home/claude/pkgO/src')
import O_sampled as OS
p0=json.load(open('/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json'))['best']
for mod in [dict(g=0.0,Rv=0.0,pred=False), dict(), dict(g=0.0)]:
  for fc in (500,250):
    q=dict(p0); q.update(mod); q['fc_cl']=fc
    res=[]
    for Kad in np.arange(-2.0,2.01,0.25):
        r=[]
        for scr in (1.25,5.0):
          for d in (100,300,450):
            S=OS.Sampled(q,scr,d,filt=("LCL",0.10,0.05,0.05,0.0),K_ad=Kad); S.equilibrium(); r.append(OS.modes(S.linearise())['rho'])
        res.append((round(Kad,2),round(max(r),3)))
    print(mod,fc,res)
