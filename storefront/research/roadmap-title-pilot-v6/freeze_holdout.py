import csv,gzip,json,hashlib,re
from pathlib import Path
from collections import defaultdict,Counter
P=Path(__file__).parent;R=P.parent;S=R/'source/articles.csv';I=R/'v12-baseline/public/data/shop-bits';sha=lambda b:hashlib.sha256(b).hexdigest()
assert not (P/'pin.json').exists()
assert sha(S.read_bytes())=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
pins=[json.load((R/p).open()) for p in ['title-pilot/sample-pin.json','title-pilot-v2/fresh-holdout-pin.json','title-pilot-v3/pin.json','title-pilot-v4/pin.json','title-pilot-v5/pin.json']]
prior={r['productCode'] for x in pins for r in x['sample']};assert len(prior)==1100
src={r['article_id']:r for r in csv.DictReader(S.open())}
groups=defaultdict(list);hashes=[]
for f in sorted(I.glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
 b=f.read_bytes();hashes.append((f.name,sha(b)))
 for a in json.loads(gzip.decompress(b)):
  r=src[a['id']];assert a['productCode']==r['product_code'] and a['description']==r['detail_desc'] and a['type']==r['product_type_name'];a['raw']=r['prod_name'];groups[a['productCode']].append(a)
chain=sha(json.dumps(hashes,separators=(',',':')).encode());assert chain==pins[-1]['shards_sha256_chain']
assert len(groups)==47224
sleeve=re.compile(r'(?<!\w)(?:L/S|S/S|LS|SS)(?!\w)',re.I)
pack=re.compile(r'(?<!\w)\d+\s*[- ]?(?:P|PK|PCS|PACK)(?!\w)',re.I)
strata=defaultdict(list)
for code,items in groups.items():
 if code in prior:continue
 raw=' | '.join(a['raw'] for a in items);scope='recent' if any(a.get('recentPurchaseCount') for a in items) else 'archive-only'
 risk='type-conflict' if len({a['type'] for a in items})>1 else 'consistent'
 ss=bool(sleeve.search(raw));pp=bool(pack.search(raw));kind='both' if ss and pp else 'sleeve' if ss else 'pack' if pp else 'control'
 representative=min(items,key=lambda a:(not bool(a.get('recentPurchaseCount')),not bool(a.get('image')),-int(a.get('recentPurchaseCount',0)),a['id']))
 strata[scope,kind,risk].append({'productCode':code,'scope':scope,'kind':kind,'risk':risk,'representative_article_id':representative['id'],'variant_count':len(items),'types':sorted({a['type'] for a in items})})
q={('recent','sleeve'):60,('recent','pack'):60,('recent','both'):16,('recent','control'):64,('archive-only','sleeve'):30,('archive-only','pack'):30,('archive-only','both'):4,('archive-only','control'):36}
sample=[];quota={}
for (scope,kind),n in q.items():
 # Risk enrichment: up to 2 type conflicts per shorthand stratum, 4 per control.
 risk='type-conflict';k=(scope,kind,risk)
 conflict=min(len(strata[k]),8 if kind=='control' else 4,n)
 for risk,num in [('type-conflict',conflict),('consistent',n-conflict)]:
  k=(scope,kind,risk);assert len(strata[k])>=num
  quota['|'.join(k)]=num
  sample+=sorted(strata[k],key=lambda p:sha(('hm-title-v6-disjoint|'+p['productCode']).encode()))[:num]
assert len(sample)==len({s['productCode'] for s in sample})==300 and not prior&{s['productCode'] for s in sample}
pin={'notes':'Frozen before candidate scoring. Shorthand regex used solely for sample stratification; not semantic evidence. 200 recent/100 archive, 200 observed shorthand/100 control, enrich type conflicts. Not representative prevalence.','source_sha256':sha(S.read_bytes()),'shards_sha256_chain':chain,'prior_samples':[p['sample_sha256'] for p in pins],'prior_family_exclusions':len(prior),'sample_sha256':sha(json.dumps(sample,separators=(',',':')).encode()),'sample':sample,'quota':quota,'population':{'|'.join(k):len(v) for k,v in strata.items()}}
(P/'pin.json').write_text(json.dumps(pin,indent=2)+'\n');print(pin['sample_sha256'],Counter(x['kind'] for x in sample),Counter(x['risk'] for x in sample))
