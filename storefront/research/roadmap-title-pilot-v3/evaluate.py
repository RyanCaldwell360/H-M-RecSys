import csv,json,gzip,hashlib
from collections import Counter,defaultdict
from pathlib import Path
from candidate_v3 import candidate_family
P=Path(__file__).parent; ROOT=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.load((P/'pin.json').open()); assert sha(json.dumps(pin['sample'],separators=(',',':')).encode())==pin['sample_sha256']
codes={r['productCode'] for r in pin['sample']};assert len(codes)==150
src=ROOT/'source/articles.csv';assert sha(src.read_bytes())==pin['source_sha256']
raw={r['article_id']:r for r in csv.DictReader(src.open()) if r['product_code'] in codes}
groups=defaultdict(list); hashes=[]
for f in sorted((ROOT/'v12-baseline/public/data/shop-bits').glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
 b=f.read_bytes();hashes.append((f.name,sha(b)))
 for a in json.loads(gzip.decompress(b)):
  if a['productCode'] not in codes:continue
  r=raw[a['id']];assert a['productCode']==r['product_code'] and a['description']==r['detail_desc'] and a['type']==r['product_type_name']
  a['original_name']=r['prod_name'];groups[a['productCode']].append(a)
assert sha(json.dumps(hashes,separators=(',',':')).encode())==pin['shards_sha256_chain'];assert set(groups)==codes
rows=[];nspans=0
for h in pin['sample']:
 items=sorted(groups[h['productCode']],key=lambda a:a['id']);assert len(items)==h['variant_count'];rep=next(a for a in items if a['id']==h['representative_article_id'])
 c=candidate_family(items,rep['id'])
 for v in c['variants']:
  a=next(a for a in items if a['id']==v['article_id']);assert v['original_name']==a['original_name']
  for e in v['evidence']:assert a['description'][e['start']:e['end']]==e['text'];nspans+=1
 if c['status']=='proposed':
  assert len(c['variants'])==len(items) and len({a['type'] for a in items})==1
  assert len({json.dumps(v['evidence'],sort_keys=True) for v in c['variants']})==1
 rows.append({**h,'candidate':c,'representative':rep,'articles':items})
(P/'results.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
stats={'families':len(rows),'articles':sum(len(r['articles']) for r in rows),'proposed':sum(r['candidate']['status']=='proposed' for r in rows),'article_proposals':sum(len(r['candidate']['variants']) for r in rows),'abstain_reasons':dict(Counter(r['candidate']['reason'] for r in rows if r['candidate']['status']=='abstain')),'exact_spans_verified':nspans,'strata':{}}
for k in ['scope','variant_risk_class']:
 for v in set(r[k] for r in rows):
  group=[r for r in rows if r[k]==v];stats['strata'][k+'='+v]={'n':len(group),'proposals':sum(r['candidate']['status']=='proposed' for r in group)}
(P/'metrics.json').write_text(json.dumps(stats,indent=2)+'\n')
with (P/'independent-review-ready.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['productCode','scope','variant_risk_class','raw_name','v12_name','proposed','status','reason','source_type','description','all_variants_json','exact_evidence_json','semantic_support','utility','readability','variant_consistency','notes'])
 for r in rows:
  a=r['representative'];c=r['candidate'];w.writerow([r['productCode'],r['scope'],r['variant_risk_class'],a['original_name'],a['name'],c['title'],c['status'],c['reason'],a['type'],a['description'],json.dumps(r['articles'],ensure_ascii=False),json.dumps(c['variants'],ensure_ascii=False),'','','','',''])
print(json.dumps(stats,indent=2))
