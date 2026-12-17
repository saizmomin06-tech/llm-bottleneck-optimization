import json,numpy as np,pandas as pd,sys,scipy.stats as st
import os; R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..')); sys.path.insert(0,R); import classify as C
rows=pd.DataFrame(C.load(R)); s2=rows[rows.scale==2].set_index('program')
d=json.load(open(os.path.join(R,'llm_runs','laya_raw.json')))
for v in ['bare','described']:
    P=pd.DataFrame([x[v]['probabilities'] for x in d],index=[x['program'] for x in d])
    t=pd.Series([x['true'] for x in d],index=P.index)
    print(f"\n== {v}: mean probability by true class")
    print(P.groupby(t).mean().round(3).to_string())
    print("overall SD of P per class:",P.std().round(3).to_dict())
    print("between-class spread (max-min of class means) per column:",(P.groupby(t).mean().max()-P.groupby(t).mean().min()).round(3).to_dict())
    f=s2.loc[P.index]
    print("Spearman corr of Laya probability with profile feature:")
    for col in ['cpu','memory','io','mixed']:
        print("  P(%s):"%col,{k:round(st.spearmanr(P[col],f[k])[0],2) for k in ['cpu_util','user_frac','footprint_mb','vol_ctx_s']})
    # ranking quality: AUC of P(io) for io vs rest, P(cpu) etc
    from sklearn.metrics import roc_auc_score
    print("one-vs-rest AUC of its own probability:",{c:round(roc_auc_score((t==c).astype(int),P[c]),2) for c in ['cpu','memory','io','mixed']})
