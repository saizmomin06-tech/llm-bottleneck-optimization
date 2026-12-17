from load import *
import pandas as pd
df=pd.DataFrame(rows)
d=df[df.cond.isin(list('ACD'))]
# 1 strategy usage by class x cond
print("== strategy usage (share of replies) by class & condition")
for t in ['conc','numpy','index','sqlbatch','cache','buffer','dstruct']:
    print(t); print((d.groupby(['cls','cond'])[t].mean().unstack().round(2)*100).astype(int).to_string())
# 2 success given strategy, by class (pooled A,C,D)
print("\n== success rate given strategy used / not (pooled A,C,D)")
for c in ['io','mixed','memory','cpu']:
    for t in ['conc','numpy','index','sqlbatch','cache','buffer','dstruct']:
        s=d[d.cls==c]; a=s[s[t]]; b=s[~s[t]]
        if len(a)>=15 and len(b)>=15: print(f"{c:6s} {t:8s} used n={len(a):3d} succ={a.succ.mean():.2f} wrong={(a.status=='wrong_output').mean():.2f} | not n={len(b):3d} succ={b.succ.mean():.2f} wrong={(b.status=='wrong_output').mean():.2f}")
# 3 mediation for conc in io and mixed
print("\n== decomposition of D-C success gap via concurrency use")
for c in ['io','mixed','memory','cpu']:
    s=d[d.cls==c]
    for t in ['conc','numpy']:
        pool=s; s1=pool[pool[t]].succ.mean(); s0=pool[~pool[t]].succ.mean()
        res={}
        for k in 'ACD':
            x=s[s.cond==k]; res[k]=(x[t].mean(),x[x[t]].succ.mean() if x[t].sum() else np.nan,x[~x[t]].succ.mean(),x.succ.mean())
        shift=(res['D'][0]-res['C'][0])*(s1-s0)
        tot=res['D'][3]-res['C'][3]
        print(f"{c:6s} {t:6s} total D-C={tot*100:+.1f}pt | via share shift {shift*100:+.1f}pt (share C {res['C'][0]:.2f} -> D {res['D'][0]:.2f}; succ with {s1:.2f} w/o {s0:.2f}) | remainder {(tot-shift)*100:+.1f}pt")
        print("      within-strategy succ: C used %.2f notused %.2f | D used %.2f notused %.2f"%(res['C'][1],res['C'][2],res['D'][1],res['D'][2]))
