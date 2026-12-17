import sys,os; R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..')); sys.path.insert(0,R)
import numpy as np, pandas as pd
import classify as C
rows=pd.DataFrame(C.load(R))
s2=rows[rows.scale==2].set_index('program')
pred=pd.read_csv(os.path.join(R,'predictions.csv'))
print("== class profiles at scale 2 (median [IQR])")
for f in ['cpu_util','user_frac','peak_rss_mb','footprint_mb','vol_ctx_s','write_ops_s']:
    print(f)
    for c in ['cpu','memory','io','mixed']:
        v=s2[s2.label==c][f]; print(f"   {c:6s} {v.median():9.2f} [{v.quantile(.25):8.2f}, {v.quantile(.75):8.2f}]  min {v.min():8.2f} max {v.max():8.2f}")
# confusion RF scale 2
p2=pred[pred.scale==2].set_index('program')
for m in ['random_forest','rule']:
    print("\nconfusion",m);print(pd.crosstab(p2.true,p2[m]).reindex(index=['cpu','memory','io','mixed'],columns=['cpu','memory','io','mixed'],fill_value=0))
# accuracy by scale (rows) per model
print("\nrow-level accuracy by scale (LOPO)")
for m in ['rule','random_forest']:
    print(m,{s:round((pred[pred.scale==s].true==pred[pred.scale==s][m]).mean(),3) for s in (1,2,3)})
# do the program-level predictions agree across scales? RF
pv=pred.pivot(index='program',columns='scale',values='random_forest')
print("RF prediction identical across 3 scales for",(pv.nunique(axis=1)==1).mean().round(2),"of programs")
# errors: feature values of RF-wrong programs vs their true class medians
wrong=p2[p2.random_forest!=p2.true].index
print("\nRF errors at scale 2: features")
print(s2.loc[wrong,['label','cpu_util','user_frac','peak_rss_mb','footprint_mb','vol_ctx_s']].assign(pred=p2.loc[wrong,'random_forest']).round(2).to_string())
# mixed programs: what is their dominant component? by name tokens
mix=s2[s2.label=='mixed'].copy(); mix['pred']=p2.loc[mix.index,'random_forest']
print("\nmixed programs: cpu_util bins vs RF recall")
mix['bin']=pd.cut(mix.cpu_util,[0,0.5,0.85,1.5],labels=['<0.5','0.5-0.85','>=0.85'])
print(pd.crosstab(mix.bin,mix.pred))
# feature gaps: rule thresholds - mixed programs with util >= .85 are called cpu/memory by the rule
print("rule failure mixed util>=0.85:",(mix.cpu_util>=0.85).sum(),"of",len(mix))
mem=s2[s2.label=='memory']
print("memory programs with footprint <100MB (rule says cpu):",(mem.footprint_mb<100).sum(),"of",len(mem))
print("cpu programs with footprint>=100MB:",(s2[s2.label=='cpu'].footprint_mb>=100).sum())
