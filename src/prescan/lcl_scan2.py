import sys, json, numpy as np, warnings; warnings.filterwarnings("ignore"); np.seterr(all="ignore")
sys.path.insert(0,'/home/claude/pkgO/src')
import O_sampled as OS
p0=json.load(open('/home/claude/pkgO/results/N/runs/N1_SF_ALL_P30A_DE_s3005.json'))['best']
def run(q,filt,Kad):
    out=[]
    for scr in (1.25,3.0,5.0):
      for d in (100,300,450):
          S=OS.Sampled(q,scr,d,filt=filt,K_ad=Kad); S.equilibrium(); md=OS.modes(S.linearise())
          out.append(round(md['rho'],3) if S.eq_res<1e-6 else np.nan)
    return out
print('g, Rv, Tp:',p0['g'],p0['Rv'],p0['Tp_us'])
for lab,mod in [('as is',{}),('g=0',{'g':0.0}),('g=0,Rv=0',{'g':0.0,'Rv':0.0}),('g=0,Rv=0,nopred',{'g':0.0,'Rv':0.0,'pred':False}),('g=1',{'g':1.0}),('fc100,g0',{'fc_cl':100,'g':0.0,'Rv':0.0})]:
    q=dict(p0); q.update(mod)
    for Kad in (-0.4,-0.2,0.0,0.2):
        print(lab,Kad,'LCLp0',run(q,("LCL",0.10,0.05,0.05,0.0),Kad))
    print(lab,'LCLp(Rd .3)',run(q,("LCL",0.10,0.05,0.05,0.3),0.0),'C05',run(q,("C",0.05),0.0))
