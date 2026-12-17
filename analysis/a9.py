from load import *
import pandas as pd
df=pd.DataFrame(rows); d=df[df.cond.isin(list('ACD'))&(df.status=='ok')].copy()
d['ls']=np.log10(d.sp.clip(lower=1))
print("== valid patches only: median speedup and share >=2x, by cond")
print(d.groupby('cond').agg(n=('sp','size'),median=('sp','median'),gmean=('ls',lambda x:10**x.mean()),ge2=('succ','mean')).round(2))
print(d.groupby(['cls','cond']).agg(median=('sp','median'),ge2=('succ','mean'),n=('sp','size')).round(2).unstack().to_string())
# paired program-level: among programs with valid patches in both, difference in log speedup
pl=d.groupby(['program','cond']).ls.mean().unstack()
for a,b in [('A','C'),('C','D'),('A','D')]:
    x=pl[[a,b]].dropna(); diff=(x[b]-x[a]); bs=sorted(np.mean(np.random.choice(diff,len(diff))) for _ in range(5000))
    print(f"mean log10 speedup {b}-{a}: {diff.mean():+.3f} [{bs[125]:+.3f},{bs[4874]:+.3f}] n={len(x)}  => x{10**diff.mean():.2f}")
# share of valid patches that are < 2x ("correct but not faster")
print("\nvalid but <2x share:",(1-d.groupby('cond').succ.mean()).round(3).to_dict())
# the correct-but-slow rate by class
print((1-d.groupby(['cls','cond']).succ.mean()).unstack().round(2).to_string())
