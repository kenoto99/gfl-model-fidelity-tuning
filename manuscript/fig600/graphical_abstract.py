"""Graphical abstract: flow (two stability models -> same optimiser -> different designs -> hold-out robustness), data from
results/O|N runs (design space) and results/R/RF5_holdout_summary.json (hold-out). 600 dpi, serif font."""
import json, glob, os, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams.update({"font.size": 8, "axes.grid": True, "grid.alpha": 0.3, "savefig.dpi": 600})
PK="/home/claude/pkgO"; FO="/home/claude/resub/tex/figures/"
rv=json.load(open(PK+"/results/R/RF5_holdout_summary.json"))
def load(pat): return [json.load(open(f)) for f in sorted(glob.glob(pat))]
O=[r for r in load(PK+"/results/O/runs/O1_*.json") if r["arch"] in ("SF_ALL","SSDC_F")]
N=[r for r in load(PK+"/results/N/runs/N1_*.json") if r["arch"] in ("SF_ALL","SSDC_F")]
fig=plt.figure(figsize=(7.2,3.4))
gs=fig.add_gridspec(1,3,width_ratios=[1.15,1,1],wspace=0.38,left=0.02,right=0.99,top=0.84,bottom=0.2)
# ---- panel 1: flow diagram
ax=fig.add_subplot(gs[0]); ax.set_axis_off(); ax.set_xlim(0,1); ax.set_ylim(0,1)
def box(x,y,w,h,txt,fc="#f2f2f2",ec="k",fs=7.2,bold=False):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.012",fc=fc,ec=ec,lw=0.8))
    ax.text(x+w/2,y+h/2,txt,ha="center",va="center",fontsize=fs,fontweight="bold" if bold else "normal")
def arrow(x0,y0,x1,y1):
    ax.add_patch(FancyArrowPatch((x0,y0),(x1,y1),arrowstyle="-|>",mutation_scale=9,lw=0.8,color="k"))
box(0.05,0.80,0.90,0.14,"Digitally controlled GFL converter\nweak grid (SCR 1.1–5), delay 0.5–3.5 samples",fc="white")
box(0.03,0.50,0.44,0.18,"Continuous\nexact-delay model\n(Nyquist-truncated)",fc="#fde0dc",ec="#c0392b")
box(0.53,0.50,0.44,0.18,"One-sample\nsampled-data map\n(this work)",fc="#dbe9f6",ec="#1f5fa6")
arrow(0.30,0.80,0.25,0.69); arrow(0.70,0.80,0.75,0.69)
box(0.20,0.27,0.60,0.13,"Same optimiser, bounds, seeds,\n28 training conditions, budget",fc="white")
arrow(0.25,0.50,0.35,0.41); arrow(0.75,0.50,0.65,0.41)
box(0.03,0.02,0.44,0.15,"$T_p$ = 217–275 µs\nhold-out $\\zeta_{\\min}$ ≈ 0.09",fc="#fde0dc",ec="#c0392b")
box(0.53,0.02,0.44,0.15,"$T_p$ at 50 µs bound\nhold-out $\\zeta_{\\min}$ 0.22–0.30",fc="#dbe9f6",ec="#1f5fa6")
arrow(0.35,0.27,0.25,0.18); arrow(0.65,0.27,0.75,0.18)
ax.set_title("The stability model inside the objective decides the design",fontsize=8,fontweight="bold")
# ---- panel 2: design space
ax=fig.add_subplot(gs[1])
ax.scatter([r["best"]["Tp_us"] for r in N],[r["best"]["Rv"] for r in N],marker="x",s=18,c="#c0392b",label="continuous objective")
ax.scatter([r["best"]["Tp_us"] for r in O],[r["best"]["Rv"] for r in O],marker="o",s=18,c="#1f5fa6",label="sampled-data objective")
ax.set_xscale("log"); ax.set_xticks([50,100,200,300,500]); ax.set_xticklabels(["50","100","200","300","500"]); ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
ax.set_xlabel(r"predictor time constant $T_p$ (µs)"); ax.set_ylabel(r"virtual resistance $R_v$ (pu)"); ax.legend(fontsize=6.5,loc="upper center",bbox_to_anchor=(0.5,-0.14),ncol=2,frameon=False,columnspacing=0.8,handletextpad=0.3)
ax.set_title("Different optima (architectures A, B)",fontsize=8,fontweight="bold")
# ---- panel 3: hold-out
ax=fig.add_subplot(gs[2]); rng=np.random.default_rng(0); labs={"SF_ALL":"A","SSDC_F":"B","SF_PLEAD":"C","SF_DFF":"D"}
for i,a in enumerate(labs):
    yo=[v["min_zeta"] for v in rv if v["src"]=="O" and v["arch"]==a]; ax.plot(i+0.15+rng.uniform(-0.08,0.08,len(yo)),yo,"o",c="#1f5fa6",ms=3.5,label="sampled-data objective" if i==0 else None)
    an=a if a!="SF_DFF" else "SF_PLUS"; yn=[v["min_zeta"] for v in rv if v["src"]=="N" and v["arch"]==an and v["n_stable"]==192]
    ax.plot(i-0.15+rng.uniform(-0.08,0.08,len(yn)),yn,"x",c="#c0392b",ms=4.5,label="continuous objective" if i==0 else None)
ax.set_xticks(range(4)); ax.set_xticklabels(["A","B","C","D / D$_N$"]); ax.set_xlim(-0.6,3.6)
ax.set_ylabel(r"hold-out minimum $\zeta$ (192 evaluations)"); ax.legend(fontsize=6.5,loc="upper center",bbox_to_anchor=(0.5,-0.14),ncol=2,frameon=False,columnspacing=0.8,handletextpad=0.3)
ax.set_title("Robustness on unseen conditions\n(HL shift +0.14 to +0.21, CI excludes zero)",fontsize=8,fontweight="bold")
fig.text(0.5,-0.03,"Model-fidelity-aware robust tuning of digitally controlled grid-following converters: the sampled-data map moves the optimum and raises the hold-out minimum damping ratio from 0.09 to 0.22–0.30; "
         "switching EMT confirms the predicted stability boundary to within 0.1 sample.",ha="center",fontsize=6.6,wrap=True)
fig.savefig(FO+"graphical_abstract.png",bbox_inches="tight"); fig.savefig(FO+"graphical_abstract.pdf",bbox_inches="tight"); print("ok")
