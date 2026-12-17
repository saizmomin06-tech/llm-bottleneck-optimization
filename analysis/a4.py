from load import *
import pandas as pd
df=pd.DataFrame(rows); d=df[df.cond.isin(list('ACD'))].copy()
pm=d.pivot_table(index='program',columns='cond',values='succ',aggfunc='mean')
pm['cls']=[man[p]['resource_class'] for p in pm.index]; pm['diff']=[man[p]['difficulty'] for p in pm.index]
n=len(pm)
print("== programs by A success level (A = 0,1,2,3 of 3 samples) and what C and D do")
pm['A3']=(pm.A*3).round().astype(int)
for a in range(4):
    x=pm[pm.A3==a]
    print(f"A={a}/3  n={len(x):3d}  mean A {x.A.mean():.2f}  C {x.C.mean():.2f}  D {x.D.mean():.2f}   C-A {x.C.mean()-x.A.mean():+.2f}  D-A {x.D.mean()-x.A.mean():+.2f}")
# room for the label to help: programs with A<1 ; room for harm: A>0
print("programs where A fails all 3:",(pm.A3==0).sum(),"; where A succeeds all 3:",(pm.A3==3).sum())
print("label can rescue (A=0): C>0 in",((pm.A3==0)&(pm.C>0)).sum(),"of",(pm.A3==0).sum(),"; D>0 in",((pm.A3==0)&(pm.D>0)).sum())
print("label can break (A=3): C<1 in",((pm.A3==3)&(pm.C<1)).sum(),"of",(pm.A3==3).sum(),"; D<1 in",((pm.A3==3)&(pm.D<1)).sum())
# difficulty
print("\n== difficulty x class: C-A and D-C (pt)")
for dif in ['obvious','subtle']:
    for c in ['cpu','memory','io','mixed']:
        x=pm[(pm['diff']==dif)&(pm.cls==c)]
        if len(x): print(f"{dif:8s}{c:7s} n={len(x):2d} A {x.A.mean()*100:4.0f} C {x.C.mean()*100:4.0f} D {x.D.mean()*100:4.0f}  C-A {(x.C-x.A).mean()*100:+5.1f}  D-C {(x.D-x.C).mean()*100:+5.1f}")
# is there a ceiling effect? corr of (C-A) with A
import scipy.stats as st
print("\ncorr(A, C-A) =",round(st.pearsonr(pm.A,pm.C-pm.A)[0],2)," corr(A, D-A)=",round(st.pearsonr(pm.A,pm.D-pm.A)[0],2))
print("\n== most label-sensitive programs (C-D, 3-sample)")
pm['CD']=pm.C-pm.D
print(pm.sort_values('CD',ascending=False)[['cls','A','C','D']].head(10).round(2).to_string())
print(pm.sort_values('CD')[['cls','A','C','D']].head(5).round(2).to_string())
print("share of programs where D<C:",(pm.D<pm.C).mean().round(2)," D>C:",(pm.D>pm.C).mean().round(2)," equal:",(pm.D==pm.C).mean().round(2))
# split-half consistency of the program-level effect (sample0 vs rest)
E=d.pivot_table(index='program',columns=['cond','sample'],values='succ')
e1=(E[('D',0)]-E[('C',0)]); e2=(E[('D',1)]+E[('D',2)]-E[('C',1)]-E[('C',2)])/2
print("\nprogram-level (D-C) effect, sample0 vs samples1-2: corr =",round(st.pearsonr(e1,e2)[0],2))
