import json,pandas as pd,numpy as np,re
import os; A=os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__),'..')),'llm_runs')+os.sep
e=pd.read_csv(A+'big_eval.csv')
j=pd.DataFrame([{k:v for k,v in json.loads(l).items() if k in('program','condition','sample','finish_reason','usage','reply')} for l in open(A+'big.jsonl')])
j['ct']=j.usage.apply(lambda u:u.get('completion_tokens'));j['pt']=j.usage.apply(lambda u:u.get('prompt_tokens'))
m=e.merge(j,on=['program','condition','sample'])
lines={'bigapp_customer_sync':124,'bigapp_document_search':128,'bigapp_frame_pipeline':118,'bigapp_log_analytics':204,'bigapp_order_fulfilment':162,'bigapp_sensor_timeseries':125,'chatgpt_1_library_lending':224,'chatgpt_2_tile_processor':179,'chatgpt_3_payment_reconciliation':221,'chatgpt_4_product_recommender':338}
m['lines']=m.program.map(lines); m['succ']=((m.status=='ok')&(m.speedup>=2)).astype(int)
g=m.groupby('program').agg(lines=('lines','first'),prompt=('pt','mean'),compl=('ct','mean'),cut=('finish_reason',lambda s:(s=='length').mean()),nocode=('status',lambda s:(s=='no_code').mean()),succ=('succ','mean'),wrong=('status',lambda s:(s=='wrong_output').mean()),crash=('status',lambda s:(s=='crash').mean())).round(2)
print(g.sort_values('lines').to_string())
print("\ncorr(lines, nocode)=",round(g.lines.corr(g.nocode),2),"corr(lines, succ)=",round(g.lines.corr(g.succ),2),"corr(prompt tokens, cut)",round(g.prompt.corr(g.cut),2))
# completion tokens for finished vs cut, by cond
print("\ncompletion tokens by condition (mean), and cut share")
print(m.groupby('condition').agg(pt=('pt','mean'),ct=('ct','mean'),cut=('finish_reason',lambda s:(s=='length').mean())).round(2))
# crash and wrong details
print("\ncrash details:");print(m[m.status=='crash'].detail.value_counts().to_string())
print("\nby author: status mix");m['author']=np.where(m.program.str.startswith('chatgpt'),'ChatGPT','Claude')
print(pd.crosstab(m.author,m.status))
# paired speedup A vs others where both ok on same program/sample
pa=m[m.status=='ok'].pivot_table(index=['program','sample'],columns='condition',values='speedup')
for c in 'BCD':
    x=pa[['A',c]].dropna(); print(f"A vs {c}: n pairs={len(x)}  median speedup A {x.A.median():.2f}  {c} {x[c].median():.2f}  share {c}>A {(x[c]>x.A).mean():.2f}")
# among successes only: speedups by cond
print(m[m.succ==1].groupby('condition').speedup.agg(['count','median']).round(2))
# what A does that B..D don't: threads?
for t,p in {'conc':r'threading|ThreadPool|concurrent\.futures|asyncio','numpy':r'numpy|np\.'}.items():
    m[t]=m.reply.fillna('').str.contains(p)
print(m.groupby('condition')[['conc','numpy']].mean().round(2))
