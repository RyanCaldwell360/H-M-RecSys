"""Freeze fresh, disjoint holdout before reading title candidate output."""
from pathlib import Path
import csv,hashlib,json,gzip,itertools,re
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SHARDS=ROOT/'v12-baseline/public/data/shop-bits'
SOURCE=ROOT/'source/articles.csv'
PIN=ROOT/'title-pilot/sample-pin.json'
SEED='hm-title-rules-fresh-holdout-v2-20261228'
SHA=lambda b:hashlib.sha256(b).hexdigest()
assert SHA(SOURCE.read_bytes())=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
baseline=json.loads(PIN.read_text())
prior={r['productCode'] for r in baseline['sample']}
assert len(prior)==300
articles={}
shard_hashes=[]
for f in sorted(SHARDS.glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
    b=f.read_bytes();shard_hashes.append((f.name,SHA(b)))
    for r in json.loads(gzip.decompress(b)):
        assert r['id'] not in articles;r['description']=r['description'] or '';articles[r['id']]=r
chain=SHA(json.dumps(shard_hashes,separators=(',',':')).encode())
assert chain==baseline['shards_sha256_chain']
# The first study used exact v12 article shards but captured M1's added
# swatch metadata during a parallel build. Compare all common metadata fields
# and explicitly pin the true v12 meta; title logic reads article paths only.
meta_v12=json.loads(gzip.decompress((SHARDS/'meta.json.gz').read_bytes()))
m1_file=ROOT/'.sites-checkout/public/data/shop-bits/meta.json.gz'
if SHA(m1_file.read_bytes())==baseline['meta_gzip_sha256']:
    meta_m1=json.loads(gzip.decompress(m1_file.read_bytes()))
    assert {k:v for k,v in meta_m1.items() if k!='swatchVersion'}==meta_v12
meta_v12_hash=SHA((SHARDS/'meta.json.gz').read_bytes())
assert len(articles)==baseline['population_articles']==105542
with SOURCE.open(newline='',encoding='utf8') as f:
    raw={r['article_id']:r for r in csv.DictReader(f)}
assert raw.keys()==articles.keys()
families=defaultdict(list)
for aid,r in articles.items():
    original=raw[aid];assert r['productCode']==original['product_code']==aid[:7];assert r['description']==(original['detail_desc'] or '')
    families[r['productCode']].append(r)
assert len(families)==47224
def jaccard(a,b):return len(a&b)/len(a|b) if a|b else 1
def materially_distinct(rs):
    # Every source description is identical within a productCode family,
    # so text heterogeneity cannot be sampled. Oversample the next-highest
    # risk: non-color article metadata conflicts, not mere name/case changes.
    def signature(r):
        o=raw[r['id']]
        return (o['product_type_name'],o['product_group_name'],o['graphical_appearance_name'],
                tuple(r.get('path') or []),tuple(sorted((f['dimension'],f['value']) for f in r.get('facets',[]))))
    names=('source_type','source_product_group','source_appearance','learned_path','learned_facets')
    for a,b in itertools.combinations(sorted(rs,key=lambda x:x['id']),2):
        aa,bb=signature(a),signature(b)
        if aa!=bb:
            diffs={n:[v1,v2] for n,v1,v2 in zip(names,aa,bb) if v1!=v2}
            return {'different':True,'pair':[a['id'],b['id']],'metadata_differences':diffs}
    return {'different':False}
exact_description_conflict_families=sum(len({r['description'] for r in rs})>1 for rs in families.values())
assert exact_description_conflict_families==0
strata=defaultdict(list);lookup={}
stable=lambda s:SHA((SEED+'|'+s).encode())
for code,rs in families.items():
    if code in prior:continue
    p=min(rs,key=lambda r:(not bool(r.get('recentPurchaseCount',0)),not bool(r.get('image')),-int(r.get('recentPurchaseCount',0)),r['id']))
    heter=materially_distinct(rs)
    s=('metadata-different' if heter['different'] else 'other', (p.get('path') or ['__unassigned'])[0], 'recent' if any(r.get('recentPurchaseCount',0) for r in rs) else 'archive-only')
    strata[s].append(code);lookup[code]=(s,p['id'],heter,len(rs))
quota={}
for typ,n in [('metadata-different',110),('other',90)]:
    ss={s:rs for s,rs in strata.items() if s[0]==typ}
    q={s:1 for s in ss}; assert n>=len(q)
    remain=n-sum(q.values());pop=sum(len(ss[s])-q[s] for s in ss)
    extras={s:(len(ss[s])-q[s])*remain/pop for s in ss}
    for s,v in extras.items():q[s]+=int(v)
    left=n-sum(q.values())
    for s in sorted(ss,key=lambda s:(-(extras[s]-int(extras[s])),stable('|'.join(s))))[:left]:q[s]+=1
    assert sum(q.values())==n;quota.update(q)
sample=[]
for s,rs in sorted(strata.items()):
    for code in sorted(rs,key=stable)[:quota[s]]:
        _,rep,heter,n=lookup[code]
        sample.append({'productCode':code,'root':s[1],'scope':s[2],'variant_risk_class':s[0],'representative_article_id':rep,'variant_count':n,'heterogeneity_evidence':heter})
assert len(sample)==len({r['productCode'] for r in sample})==200 and not ({r['productCode'] for r in sample}&prior)
pin={'seed':SEED,'source_sha256':baseline['source_file_sha256'],'base_git_revision':baseline['base_git_revision'],'shards_sha256_chain':chain,'v12_meta_gzip_sha256':meta_v12_hash,'prior_concurrent_m1_meta_gzip_sha256':baseline['meta_gzip_sha256'],'excluded_previous_sample_sha256':baseline['sample_sha256'],
     'exact_description_conflict_families':exact_description_conflict_families,'description_heterogeneity_rule':'Impossible: zero distinct source descriptions within productCode across full source. Proxy: non-color article type, product group, appearance, learned path or facet signature differs. Names/color alone excluded; exact pair and observed differences recorded.',
     'sample_target':200,'sample_metadata_different_target':110,'population_eligible':len(lookup),
     'population_metadata_different':sum(v[2]['different'] for v in lookup.values()),'strata':[{'variant_risk_class':s[0],'root':s[1],'scope':s[2],'population':len(strata[s]),'sample':quota[s]} for s in sorted(strata)],'sample':sample}
pin['sample_sha256']=SHA(json.dumps(pin['sample'],separators=(',',':')).encode())
out=HERE/'fresh-holdout-pin.json'
if out.exists():
    assert json.loads(out.read_text())==pin
else:out.write_text(json.dumps(pin,indent=2)+'\n')
print('Sample pin',pin['sample_sha256'],'eligible population',pin['population_eligible'],'heterogeneous',pin['population_metadata_different'])
print('Family counts',Counter(s['variant_risk_class'] for s in sample),'variants',sum(s['variant_count'] for s in sample),'multi',sum(s['variant_count']>1 for s in sample))
