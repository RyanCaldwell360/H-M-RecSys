"""Freeze disjoint family cohort before coding or candidate evaluation."""
import csv,gzip,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
P=Path(__file__).parent;ROOT=P.parent; SRC=ROOT/'source/articles.csv'; IDX=ROOT/'v12-baseline/public/data/shop-bits'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not (P/'pin.json').exists()
s1=json.load((ROOT/'title-pilot/sample-pin.json').open());s2=json.load((ROOT/'title-pilot-v2/fresh-holdout-pin.json').open())
excluded={r['productCode'] for r in s1['sample']+s2['sample']}
assert len(excluded)==500
assert sha(SRC.read_bytes())=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
src={r['article_id']:r for r in csv.DictReader(SRC.open())}
groups=defaultdict(list); hashes=[]
for f in sorted(IDX.glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
 b=f.read_bytes();hashes.append((f.name,sha(b)))
 for p in json.loads(gzip.decompress(b)):
  o=src[p['id']];assert o['product_code']==p['productCode'] and p['type']==o['product_type_name'] and p['description']==(o['detail_desc'] or '')
  groups[p['productCode']].append(p)
assert len(src)==105542 and len(groups)==47224
chain=sha(json.dumps(hashes,separators=(',',':')).encode());assert chain==s2['shards_sha256_chain']
strata=defaultdict(list)
for code,items in groups.items():
 if code in excluded:continue
 active=any(p.get('recentPurchaseCount') for p in items);types=sorted({p['type'] for p in items})
 # Explicit type conflicts prioritized; descriptions are shared across family throughout source.
 scope='recent' if active else 'archive-only'
 risk='type-conflict' if len(types)>1 else 'type-consistent'
 representative=min(items,key=lambda p:(not bool(p.get('recentPurchaseCount')),not bool(p.get('image')),-int(p.get('recentPurchaseCount',0)),p['id']))
 strata[scope,risk].append({'productCode':code,'scope':scope,'variant_risk_class':risk,'types':types,'appearances':sorted({p['appearance'] for p in items}),'variant_count':len(items),'representative_article_id':representative['id'],'root':(representative['path'] or ['__unassigned'])[0]})
q={('recent','type-conflict'):25,('recent','type-consistent'):75,('archive-only','type-conflict'):15,('archive-only','type-consistent'):35}
sample=[]
for k,n in q.items():
 assert len(strata[k])>=n
 sample+=sorted(strata[k],key=lambda r:sha(('HM-title-v3-holdout|'+r['productCode']).encode()))[:n]
assert len(sample)==len({r['productCode'] for r in sample})==150 and not excluded&{r['productCode'] for r in sample}
pin={'source_sha256':sha(SRC.read_bytes()),'shards_sha256_chain':chain,'excluded_prior_families':len(excluded),'prior_sample_sha256s':[s1['sample_sha256'],s2['sample_sha256']],'sample_sha256':sha(json.dumps(sample,separators=(',',':')).encode()),'sample':sample,'population_strata':{'|'.join(k):len(v) for k,v in strata.items()},'sample_strata':{'|'.join(k):n for k,n in q.items()},'note':'Frozen before candidate code or ranking. Risk-oversampled, disjoint V1 and V2, 100 recent / 50 archive only, 40 explicit type conflicts.'}
(P/'pin.json').write_text(json.dumps(pin,indent=2)+'\n')
print(pin['sample_sha256'],pin['sample_strata'])
