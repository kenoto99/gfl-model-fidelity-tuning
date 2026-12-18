"""figM2c_wideband.png from results/M/M2c_summary.csv and M2c_reeval.csv (the code used at 22:30 on 2026-10-10)."""
import json, pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','results','M')+os.sep; F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','figures','M')+os.sep
s=pd.read_csv(R+'M2c_summary.csv'); r=pd.read_csv(R+'M2c_reeval.csv')
fig,ax=plt.subplots(1,2,figsize=(11,4))
groups=[('M1|SF_ALL|P30A|BASE','SF_ALL BASE'),('M1|SSDC_F|P30A|BASE','SSDC_F BASE'),('M3b|SF_PLEAD|P30A|BASE','SF_PLEAD BASE'),('M2|SF_ALL|P30A|EXP','SF_ALL EXP (400 Hz obj.)'),('M2|SSDC_F|P30A|EXP','SSDC_F EXP (400 Hz obj.)')]
r['key']=r.tag+'|'+r.arch+'|'+r.cls+'|'+r.bset
for i,(k,lab) in enumerate(groups):
    x=r[r.key==k]; ax[0].scatter([i]*len(x), x.train_obj_wide, s=16, color='C0'); ax[1].scatter([i]*len(x), x.hold_min_zeta_wide.clip(lower=-0.05), s=16, color='C0')
for j,a in enumerate(('SF_ALL','SSDC_F')):
    x=s[s.arch==a]; i=len(groups)+j; ax[0].scatter([i]*len(x), x.train_obj, s=22, color='C3', marker='s'); ax[1].scatter([i]*len(x), x.hold_min_zeta_wide, s=22, color='C3', marker='s')
labels=[g[1] for g in groups]+['SF_ALL EXP M2c (1.2 kHz obj.)','SSDC_F EXP M2c (K = 0 in 5/5)']
for a in ax: a.set_xticks(range(len(labels))); a.set_xticklabels(labels, rotation=35, ha='right', fontsize=7); a.grid(alpha=0.3)
ax[0].set_ylabel('training objective, 1.2 kHz window (Padé-7)'); ax[1].set_ylabel('hold-out min ζ, 1.2 kHz window (Padé-9); −1 clipped to −0.05')
fig.suptitle('M2c: all P30A winners re-evaluated with the artefact-free 1.2 kHz damping window (blue: existing runs; red: M2c runs)', fontsize=9); fig.tight_layout(); fig.savefig(F+'figM2c_wideband.png', dpi=150)
