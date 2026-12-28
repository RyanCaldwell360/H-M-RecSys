"""Pin and evaluate a stratified 300-family sample. Read only v12 shards and source."""
import csv, gzip, hashlib, json, pathlib, subprocess, math, itertools, statistics
from collections import Counter, defaultdict
from candidate_titles import candidate_family

HERE=pathlib.Path(__file__).resolve().parent
BASE=HERE.parent/".sites-checkout"
SHARDS=BASE/"public/data/shop-bits"
SOURCE=HERE.parent/"source/articles.csv"
SEED='hm-v12-title-pilot-2026-12-28-v1'
N=300
sha=lambda b:hashlib.sha256(b).hexdigest()
def stable(key:str):return sha((SEED+'|'+key).encode())
assert sha(SOURCE.read_bytes())=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
with SOURCE.open(newline='',encoding='utf-8') as f:
    original={r['article_id']:r for r in csv.DictReader(f)}

products={}
shard_fingerprints=[]
for file in sorted(SHARDS.glob('products-*.json.gz'),key=lambda x:int(x.name.split('-')[1].split('.')[0])):
    b=file.read_bytes();shard_fingerprints.append((file.name,sha(b)))
    for r in json.loads(gzip.decompress(b)):
        assert r['id'] not in products
        products[r['id']]=r
assert len(products)==len(original)==105542
assert products.keys()==original.keys()
families=defaultdict(list)
for aid,r in products.items():
    s=original[aid]
    assert r['productCode']==s['product_code']==aid[:7]
    # Only use the source description, not inferred tags or cleaned name for primary semantics.
    assert (r['description'] or '')==(s['detail_desc'] or ''),(aid,r['description'],s['detail_desc'])
    assert r['type']==s['product_type_name']
    families[r['productCode']].append(r)
assert len(families)==47224
strata=defaultdict(list)
representatives={}
for code,items in families.items():
    # Prefer current scope if available, then pictured, then highest observed
    # purchase count, then stable article ID. This is not random variant sampling.
    rep=min(items,key=lambda x:(not bool(x.get('recentPurchaseCount',0)),not bool(x.get('image')), -int(x.get('recentPurchaseCount',0)), x['id']))
    repscope='recent' if any(r.get('recentPurchaseCount',0) for r in items) else 'archive-only'
    root=(rep.get('path') or ['__unassigned'])[0]
    strata[(root,repscope)].append(code)
    representatives[code]=rep['id']
# Minimum 2 per nonempty stratum where possible, remainder proportional by
# population. Stable largest remainder with SHA tie-break.
quota={s:min(2,len(v)) for s,v in strata.items()}
remain=N-sum(quota.values()); pop=sum(len(strata[s])-quota[s] for s in strata)
extras={s:(len(strata[s])-quota[s])*remain/pop for s in strata}
for s,v in extras.items():quota[s]+=int(v)
left=N-sum(quota.values())
for s in sorted(strata,key=lambda s:(-(extras[s]-int(extras[s])), stable('|'.join(s))))[:left]:quota[s]+=1
sample=[]
for s,codes in sorted(strata.items()):
    for code in sorted(codes,key=stable)[:quota[s]]:
        sample.append((s,code))
assert len(sample)==N==len({code for _,code in sample})
pin={
    'seed':SEED,'base_git_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE,text=True).strip(),
    'source_file_sha256':sha(SOURCE.read_bytes()),
    'shards_sha256_chain':sha(json.dumps(shard_fingerprints,separators=(',',':')).encode()),'shard_count':len(shard_fingerprints),
    'meta_gzip_sha256':sha((SHARDS/'meta.json.gz').read_bytes()),
    'population_articles':len(products),'population_families':len(families),'sample_families':N,
    'strata':[{'root':s[0],'scope':s[1],'population_families':len(strata[s]),'sample_families':quota[s]} for s in sorted(strata)],
    'sample':[{'root':s[0],'scope':s[1],'productCode':code,'representative':representatives[code]} for s,code in sample],
}
pin['sample_sha256']=sha(json.dumps(pin['sample'],separators=(',',':')).encode())
(HERE/'sample-pin.json').write_text(json.dumps(pin,indent=2)+'\n')
results=[]
for s,code in sample:
    items=sorted(families[code],key=lambda r:r['id']);rep=representatives[code]
    decision=candidate_family(items,rep)
    sources=[]
    for r in items:
        src=original[r['id']]
        sources.append({'article_id':r['id'],'productCode':code,'original_name':src['prod_name'],'v12_display_name':r['name'],
                        'description':src['detail_desc'],'product_type_name':src['product_type_name'],'color':r['colour'],
                        'appearance':r['appearance'],'path':r['path'],'facet_evidence':r['facets'],
                        'recentPurchaseCount':r.get('recentPurchaseCount',0)})
    # Automated trace check: every generated claim includes literal source text
    # at exact offsets and same value on all family members for shared titles.
    smap={s['article_id']:s for s in sources}
    for v in decision['variants']:
        desc=smap[v['article_id']]['description']
        for e in v['components']:
            assert desc[e['start']:e['end']]==e['text'],(v,e)
    if decision['status']=='proposed':
        common={(e['dimension'],e['value']) for e in decision['shared_components']}
        for v in decision['variants']:
            assert common <= {(e['dimension'],e['value']) for e in v['components']}
    results.append({'productCode':code,'root':s[0],'scope':s[1],'representative':rep,'variant_count':len(items),'family':decision,'source':sources})
with (HERE/'pilot-results.jsonl').open('w') as f:
    for r in results:f.write(json.dumps(r,ensure_ascii=False)+'\n')

proposed=[r for r in results if r['family']['status']=='proposed']
articles=sum(len(r['source']) for r in results)
vc=[v for r in results for v in r['family']['variants']]
metrics={
    'sample_families':N,'sample_articles':articles,'sample_multi_variant_families':sum(r['variant_count']>1 for r in results),
    'family_proposed':len(proposed),'family_abstain':N-len(proposed),
    'family_abstention_reasons':Counter(r['family']['reason'] for r in results if r['family']['status']=='abstain'),
    'article_proposed':sum(v['status']=='proposed' for v in vc),'article_abstain':sum(v['status']=='abstain' for v in vc),
    'family_with_shared_modifier':sum(len(r['family']['shared_components'])>1 for r in proposed),
    'family_noun_only':sum(len(r['family']['shared_components'])==1 for r in proposed),
    'family_titles_unique':len({r['family']['title'].casefold() for r in proposed}),
    'family_titles_collisions':len(proposed)-len({r['family']['title'].casefold() for r in proposed}),
    'family_mean_characters':round(statistics.mean(len(r['family']['title']) for r in proposed),2),
    'original_mean_characters_on_proposed':round(statistics.mean(len(next(x for x in r['source'] if x['article_id']==r['representative'])['original_name']) for r in proposed),2),
    'evidence_spans_checked':sum(len(v['components']) for v in vc),
    'family_shared_components_checked':sum(len(r['family']['shared_components'])*r['variant_count'] for r in proposed),
    'counts_by_root':{root:{'sample':sum(r['root']==root for r in results),'proposed':sum(r['root']==root for r in proposed)} for root in sorted({r['root'] for r in results})},
    'counts_by_scope':{scope:{'sample':sum(r['scope']==scope for r in results),'proposed':sum(r['scope']==scope for r in proposed)} for scope in ('recent','archive-only')},
}
(HERE/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
with (HERE/'pilot-review.csv').open('w',encoding='utf-8',newline='') as out:
    w=csv.writer(out);w.writerow(['productCode','scope','root','variant_count','original_name','family_title','representative_title','status','reason','source_description','representative_evidence_spans'])
    for r in results:
        rep=next(x for x in r['source'] if x['article_id']==r['representative'])
        v=next(x for x in r['family']['variants'] if x['article_id']==r['representative'])
        w.writerow([r['productCode'],r['scope'],r['root'],r['variant_count'],rep['original_name'],r['family']['title'],v['title'],r['family']['status'],r['family']['reason'],rep['description'],json.dumps(v['components'],ensure_ascii=False)])
print(json.dumps(metrics,indent=2)); print('PIN',pin['sample_sha256'])
