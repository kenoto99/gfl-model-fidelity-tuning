import sys, json
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(_HERE, "..", "results") + os.sep
sys.path.insert(0, _HERE)
import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm
from vsc_model import *
p = make_params(1.5); x0, w0, _ = equilibrium(p); A, B, C, D = linearise(p, x0, w0)
T=0.5; t=np.linspace(0,T,2001); Ai=np.linalg.inv(A); y0=outputs(x0,w0,p)
out={}
for amp in [0.008,0.004,0.002,0.001,0.0005]:
    du=np.array([0,0,amp]); wst=w0+du
    sol=solve_ivp(lambda tt,x: rhs(x,wst,p),[0,T],x0,t_eval=t,method="Radau",rtol=1e-11,atol=1e-14)
    yn=np.array([outputs(x,wst,p) for x in sol.y.T])
    xl=np.array([x0+Ai@(expm(A*tt)-np.eye(6))@B@du for tt in t]); yl=np.array([y0+C@(x-x0)+D@du for x in xl])
    k=2  # P_pcc
    out[str(amp)]=float(np.abs(yn[:,k]-yl[:,k]).max()/np.abs(yn[:,k]-y0[k]).max())
print(out)
json.dump(out,open(RES + "phaseA_linearity_scaling.json","w"),indent=1)
