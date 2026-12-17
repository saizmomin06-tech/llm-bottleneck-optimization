import csv,json,re,math,collections,random
import numpy as np
import os
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))  # repo root
RUNS=os.path.join(R,'llm_runs')+os.sep
man={r['program']:r for r in csv.DictReader(open(os.path.join(R,'manifest.csv')))}
def sp(r): return float(r['speedup']) if r['status']=='ok' and r['speedup'] else 1.0
rows=[]
for ev,jl in (('main_eval.csv','main.jsonl'),('extra_eval.csv','extra.jsonl')):
    E={(r['program'],r['condition'],int(r['sample'])):r for r in csv.DictReader(open(RUNS+ev))}
    for l in open(RUNS+jl):
        j=json.loads(l); k=(j['program'],j['condition'],j['sample'])
        if k not in E: continue
        e=E[k]; code=j['reply'] or ''
        rows.append(dict(program=k[0],cond=k[1],sample=k[2],status=e['status'],detail=e['detail'],sp=sp(e),
            succ=float(e['status']=='ok' and sp(e)>=2),valid=float(e['status']=='ok'),cls=man[k[0]]['resource_class'],diff=man[k[0]]['difficulty'],
            code=code,fin=j['finish_reason'],pt=j['usage'].get('prompt_tokens',0),ct=j['usage'].get('completion_tokens',0),first=(ev=='main_eval.csv')))
TAG={'conc':r'\b(threading|ThreadPoolExecutor|ProcessPoolExecutor|concurrent\.futures|asyncio|multiprocessing)\b',
 'numpy':r'\bnumpy\b|\bnp\.',
 'index':r'CREATE\s+(UNIQUE\s+)?INDEX',
 'sqlbatch':r'executemany|\bJOIN\b|\bIN\s*\(\s*\?|GROUP\s+BY',
 'cache':r'lru_cache|functools\.cache|memoi[sz]|\b_?cache\b|_cache\b',
 'buffer':r'BytesIO|StringIO|writelines|bytearray|buffering',
 'dstruct':r'\bset\(|bisect|heapq|Counter\(|defaultdict|frozenset'}
for r in rows:
    for t,p in TAG.items(): r[t]=bool(re.search(p,r['code']))
if __name__=='__main__':
    print(len(rows),collections.Counter(r['cond'] for r in rows))
