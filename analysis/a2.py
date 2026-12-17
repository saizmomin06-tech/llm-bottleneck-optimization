from load import *
import pandas as pd
df=pd.DataFrame(rows); d=df[df.cond.isin(list('ACD'))].copy()
print("== cache share corrected");print((d.groupby(['cls','cond']).cache.mean().unstack()*100).round(0).astype(int).to_string())
# label echo in reply (code comments / prose): words about the stated bottleneck
pats={'I/O-bound':r'i/?o[- ]bound','memory-bound':r'memory[- ]bound','CPU-bound':r'cpu[- ]bound','bound_any':r'(i/?o|memory|cpu|compute)[- ]bound|bottleneck'}
for k,p in pats.items(): d[k]=d.code.str.contains(p,case=False,regex=True)
print("\n== share of replies that mention the label words anywhere in the reply (code comments or prose)")
print((d.groupby(['cls','cond']).bound_any.mean().unstack()*100).round(0).astype(int).to_string())
print((d.groupby('cond').bound_any.mean()*100).round(1))
# wording matches stated label for D: io-> memory-bound, cpu->I/O-bound, memory->CPU-bound, mixed->CPU-bound
lab={'io':'memory-bound','cpu':'I/O-bound','memory':'CPU-bound','mixed':'CPU-bound'}
tru={'io':'I/O-bound','cpu':'CPU-bound','memory':'memory-bound','mixed':'mixed'}
def echo(r):
    k=lab[r.cls] if r.cond=='D' else tru[r.cls]
    return bool(re.search(k.replace('/','/?').replace('-','[- ]'),r.code,re.I))
for c in 'CD':
    x=d[d.cond==c]; x=x.assign(e=x.apply(echo,axis=1))
    print(c,'echoes the label it was given:',round(x.e.mean()*100,1),'%; success echo vs not:',round(x[x.e].succ.mean(),2),round(x[~x.e].succ.mean(),2),'n_echo',x.e.sum())
    print(x.groupby('cls').e.mean().round(2).to_dict())
# does echoing the wrong label predict failure? compare within D
x=d[d.cond=='D'].copy(); x['e']=x.apply(echo,axis=1)
print(pd.crosstab(x.e,x.status))
# completion length & truncation
print("\n== completion tokens & finish by cond (all conds)")
print(df.groupby('cond').agg(ct=('ct','mean'),pt=('pt','mean'),trunc=('fin',lambda s:(s=='length').mean())).round(3))
print("trunc/no_code by cond");print(pd.crosstab(df.cond,df.status))
