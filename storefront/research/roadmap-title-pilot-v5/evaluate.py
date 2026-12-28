import csv,json,gzip,hashlib
from collections import Counter,defaultdict
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'title-pilot-v4'))
from candidate_v4 import family
P=Path(__file__).parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.load((P/'pin.json').open());assert sha(json.dumps(pin['sample'],separators=(',',':')).encode())==pin['sample_sha256']
codes={r['productCode'] for r in pin['sample']};assert len(codes)==300
S=R/'source/articles.csv';assert sha(S.read_bytes())==pin['source_sha256']
raw={r['article_id']:r for r in csv.DictReader(S.open()) if r['product_code'] in codes}
groups=defaultdict(list);hashes=[]
for f in sorted((R/'v12-baseline/public/data/shop-bits').glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
 b=f.read_bytes();hashes.append((f.name,sha(b)))
 for a in json.loads(gzip.decompress(b)):
  if a['productCode'] not in codes:continue
  r=raw[a['id']];assert a['productCode']==r['product_code'] and a['type']==r['product_type_name'] and a['description']==r['detail_desc']
  a['original_name']=r['prod_name'];groups[a['productCode']].append(a)
assert sha(json.dumps(hashes,separators=(',',':')).encode())==pin['shards_sha256_chain'] and set(groups)==codes
rows=[];literal=0
for h in pin['sample']:
 items=sorted(groups[h['productCode']],key=lambda a:a['id']); rep=next(a for a in items if a['id']==h['representative_article_id']);assert len(items)==h['variant_count']
 c=family(items,rep['id'])
 for v,a in zip(c['variants'],items):
  assert v['article_id']==a['id'] and v['raw_style']==a['original_name']
  rawstyle=a['original_name']; reconstructed=rawstyle
  for x in sorted(v['expansions'],key=lambda x:-x['start']):
   assert rawstyle[x['start']:x['end']]==x['raw'];reconstructed=reconstructed[:x['start']]+x['replacement']+reconstructed[x['end']:]
   e=x['evidence'];assert a['description'][e['start']:e['end']]==e['text'];literal+=1
  assert reconstructed==v['expanded_style']
  if c['primary_descriptor']:
   for e in c['primary_descriptor']['evidence']:assert a['description'][e['start']:e['end']]==e['text'];literal+=1
 rows.append({**h,'candidate':c,'source':items,'rep':rep})
def stats(group):
 return {'families':len(group),'proposed':sum(r['candidate']['status']=='proposed' for r in group),'descriptor':sum(bool(r['candidate']['primary_descriptor']) for r in group),'families_expanded':sum(any(v['expansions'] for v in r['candidate']['variants']) for r in group),'articles_expanded':sum(bool(v['expansions']) for r in group for v in r['candidate']['variants']),'families_sleeve_expanded':sum(any(x['evidence']['dimension']=='sleeve_length' for v in r['candidate']['variants'] for x in v['expansions']) for r in group),'families_quantity_expanded':sum(any(x['evidence']['dimension']=='quantity' for v in r['candidate']['variants'] for x in v['expansions']) for r in group),'families_unresolved_tokens':sum(any(v['unresolved'] for v in r['candidate']['variants']) for r in group),'reason':dict(Counter(r['candidate']['reason'] for r in group if r['candidate']['status']=='abstain'))}
out={**stats(rows),'articles':sum(len(r['source']) for r in rows),'literal_spans_verified':literal,'strata':{k+'='+v:stats([r for r in rows if r[k]==v]) for k in ['scope','kind','risk'] for v in sorted(set(r[k] for r in rows))}}
(P/'metrics.json').write_text(json.dumps(out,indent=2)+'\n')
(P/'results.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
with (P/'independent-review-ready.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['productCode','scope','kind','risk','raw_style','expanded_style','primary_descriptor','descriptor_kind','status','reason','description','source_type','all_source_and_variant_evidence','semantic_support','utility_dual_vs_raw','readability','style_identity_visible_preserved','notes'])
 for r in rows:
  c=r['candidate'];a=r['rep'];v=next(v for v in c['variants'] if v['article_id']==a['id']);d=c['primary_descriptor'] or {}
  w.writerow([r['productCode'],r['scope'],r['kind'],r['risk'],v['raw_style'],v['expanded_style'],d.get('text'),d.get('kind'),c['status'],c['reason'],a['description'],a['type'],json.dumps({'source':r['source'],'candidate':c},ensure_ascii=False),'','','','',''])
print(json.dumps(out,indent=2))
