from load import *
import pandas as pd
df=pd.DataFrame(rows); d=df[df.cond.isin(list('ACD'))].copy()
d['wrong']=(d.status=='wrong_output')
print("== wrong-output rate by class x cond, and among replies using each strategy")
print((d.groupby(['cls','cond']).wrong.mean().unstack()*100).round(1).to_string())
for t in ['conc','numpy','dstruct','buffer']:
    x=d.groupby(['cond',t]).wrong.agg(['mean','sum','size']).round(3); print(t);print(x.to_string())
# programs where D wrong >= 2 and C wrong 0
g=d.groupby(['program','cond']).wrong.sum().unstack().fillna(0)
g['cls']=[man[p]['resource_class'] for p in g.index]
h=g[(g.D-g.C>=2)]
print("\nprograms with D wrong >= C wrong + 2:",len(h));print(h.to_string())
h2=g[(g.C-g.D>=2)];print("reverse:",len(h2))
# concentration: how many programs account for the excess
ex=(g.D-g.C).clip(lower=0).sum(); print('total positive excess',ex,'net',(g.D-g.C).sum())
# which wrong D programs repeated in A as well (intrinsically hard)?
d2=d.groupby(['program']).wrong.sum()
hard=set(d2[d2>=3].index); print('programs with >=3 wrong across ACD (9 replies):',len(hard))
print(d[d.cond=='D'].assign(h=lambda x:x.program.isin(hard)).groupby('h').wrong.agg(['sum','size']))
