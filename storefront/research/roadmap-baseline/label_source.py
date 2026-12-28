#!/usr/bin/env python3
"""Build deterministic source support labels, independent of v12 search rankings."""
import argparse,csv,gzip,hashlib,json,pathlib,re
p=pathlib.Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
arg.add_argument('--index',type=pathlib.Path,default=p/'v12/public/data/shop-bits')
arg.add_argument('--source',type=pathlib.Path,default=p.parent/'source/articles.csv')
arg.add_argument('--tasks',type=pathlib.Path,default=p/'tasks.json')
arg.add_argument('--output',type=pathlib.Path,default=p/'source-support.json')
a=arg.parse_args()
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
assert sha(a.source)=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
source={r['article_id'].zfill(10):r for r in csv.DictReader(a.source.open())}
assert len(source)==105542
# Index ONLY identifies historical assortment membership and confirms exact product code/ID alignment.
# Conditions on type, color, department, and descriptor wording use independent original rows.
scope={}
for f in a.index.glob('products-*.json.gz'):
 for r in json.load(gzip.open(f,'rt')):
    sid=r['id']; assert sid in source and sid not in scope
    assert r['productCode']==source[sid]['product_code'].zfill(7)
    scope[sid]=(bool(r.get('recentPurchaseCount')),bool(r.get('image')))
assert len(scope)==len(source)
assert sum(s[0] for s in scope.values())==28889
tasks=json.load(a.tasks.open())['relevance_tasks']; assert len(tasks)==100
result={}
for t in tasks:
 c=t['source_criteria']; retext=re.compile(c['text_regex'],re.I) if 'text_regex' in c else None
 redesc=re.compile(c['description_regex'],re.I) if 'description_regex' in c else None
 ids=[];families=set();fulln=0
 for sid,r in source.items():
    if r['product_type_name'] not in c['types']:continue
    if c.get('colour_master') and r['perceived_colour_master_name'] not in c['colour_master']:continue
    if c.get('source_index_group') and r['index_group_name'] not in c['source_index_group']:continue
    desc=r['detail_desc'] or ''; txt=(r['prod_name'] or '')+' '+desc
    if retext and not retext.search(txt):continue
    if redesc and not redesc.search(desc):continue
    fulln+=1
    if t['scope']=='active' and not scope[sid][0]:continue
    if t['scope']=='pictured' and not scope[sid][1]:continue
    ids.append(sid);families.add(r['product_code'])
 result[t['id']]={"supported_articles":sorted(ids),"support_families":len(families),"full_archive_support_articles":fulln}
out={"source_sha256":sha(a.source),"tasks_sha256":sha(a.tasks),"label_definition":"Strict binary independently source-supported candidate; absent support means unverified, not proven irrelevant. Literal description patterns may miss genuine synonyms or mixed/negated contexts. No human/user relevance assertion.","labels":result}
a.output.write_text(json.dumps(out,separators=(',',':'))+'\n')
print('Tasks',len(result),'with recent support',sum(v['support_families']>0 for v in result.values()),'strict recent support count',sum(len(v['supported_articles']) for v in result.values()))
for t in tasks:
 if not result[t['id']]['support_families']:print('NO INDEPENDENT RECENT SUPPORT',t['id'],t['query'],result[t['id']]['full_archive_support_articles'])
