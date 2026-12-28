"""Evaluate both frozen baseline and independent rule revision on the fixed holdout.
No production edits. Utility proxy and semantic proposal coverage are separate.
"""
import csv,gzip,hashlib,json,importlib.util,sys,statistics
from collections import Counter,defaultdict
from pathlib import Path
from candidate_titles_v2 import candidate_family,json_family
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
pin=json.loads((HERE/'fresh-holdout-pin.json').read_text())
assert hashlib.sha256(json.dumps(pin['sample'],separators=(',',':')).encode()).hexdigest()==pin['sample_sha256']
assert len(pin['sample'])==200
codes={r['productCode'] for r in pin['sample']}
baseline_pin=json.loads((ROOT/'title-pilot/sample-pin.json').read_text())
assert not codes&{r['productCode'] for r in baseline_pin['sample']}
# Load baseline in a separate module to avoid v2's own immutable copied rules.
spec=importlib.util.spec_from_file_location('frozen_baseline_titles',ROOT/'title-pilot/candidate_titles.py')
baseline=importlib.util.module_from_spec(spec);sys.modules[spec.name]=baseline;spec.loader.exec_module(baseline)
src=ROOT/'source/articles.csv';sha=lambda b:hashlib.sha256(b).hexdigest();assert sha(src.read_bytes())==pin['source_sha256']
with src.open(newline='',encoding='utf8') as f:original={r['article_id']:r for r in csv.DictReader(f) if r['product_code'] in codes}
families=defaultdict(list);files=[]
for f in sorted((ROOT/'v12-baseline/public/data/shop-bits').glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
    b=f.read_bytes();files.append((f.name,sha(b)))
    for r in json.loads(gzip.decompress(b)):
        if r['productCode'] in codes:
            o=original[r['id']];assert o['article_id']==r['id'] and o['product_code']==r['productCode'] and (o['detail_desc'] or '')==(r['description'] or '')
            r['original_name']=o['prod_name'];families[r['productCode']].append(r)
assert sha(json.dumps(files,separators=(',',':')).encode())==pin['shards_sha256_chain']
assert set(families)==codes
results=[];spans=shared=0
for p in pin['sample']:
    code=p['productCode'];rs=sorted(families[code],key=lambda a:a['id']);assert len(rs)==p['variant_count']
    rep=p['representative_article_id'];a=baseline.candidate_family(rs,rep);b=json_family(candidate_family(rs,rep))
    source={r['id']:{'article_id':r['id'],'productCode':code,'original_name':r['original_name'],'v12_display_name':r['name'],'description':r['description'],'source_type':r['type'],'source_appearance':r['appearance'],'source_colour':r['colour'],'path':r['path'],'facet_evidence':r['facets'],'recentPurchaseCount':r.get('recentPurchaseCount',0)} for r in rs}
    for v in b['variants']:
        desc=source[v['article_id']]['description']
        for e in v['components']:
            assert desc[e['start']:e['end']]==e['text'],(code,v,e);spans+=1
        if v['status']=='proposed':assert v['title']
    if b['status']=='proposed':
        assert b['title']
        labels={x['value'] for x in b['shared_components']}
        for v in b['variants']:
            assert labels<={x['value'] for x in v['components']},(code,labels,v);shared+=len(labels)
    else:assert b['title'] is None
    results.append({**p,'baseline':a,'revised':b,'source':list(source.values())})
with (HERE/'holdout-results.jsonl').open('w') as f:
    for r in results:f.write(json.dumps(r,ensure_ascii=False)+'\n')
bp=[r for r in results if r['baseline']['status']=='proposed'];rp=[r for r in results if r['revised']['status']=='proposed']
n=sum(len(r['source']) for r in results)
# proposal is an eligibility rate. Automated utility signals show which guard
# passed; neither coverage nor the proxy measures actual improvement.
rr=Counter()
for r in results:
    b=r['revised']
    if b['status']=='abstain':
        reason=b['reason'];key=reason.split(':',1)[0]
        rr[key]+=1
metrics={'families':len(results),'articles':n,'description_conflict_families_in_source':pin['exact_description_conflict_families'],
 'baseline_proposed':len(bp),'baseline_abstained':len(results)-len(bp),
 'revised_proposed':len(rp),'revised_abstained':len(results)-len(rp),'revised_abstention_reasons':rr,
 'baseline_article_proposed':sum(v['status']=='proposed' for r in results for v in r['baseline']['variants']),
 'revised_article_proposed':sum(v['status']=='proposed' for r in results for v in r['revised']['variants']),
 'revised_family_utility_proxy':Counter(r['revised']['utility_proxy'] for r in rp),'revised_family_noun_only':sum(len(r['revised']['shared_components'])==1 for r in rp),
 'revised_family_modifiers':sum(len(r['revised']['shared_components'])>1 for r in rp),
 'revised_unique_titles':len({r['revised']['title'].casefold() for r in rp}),
 'baseline_unique_titles':len({r['baseline']['title'].casefold() for r in bp}),
 'baseline_proposed_revised_abstained':sum(r['baseline']['status']=='proposed' and r['revised']['status']=='abstain' for r in results),
 'baseline_abstained_revised_proposed':sum(r['baseline']['status']=='abstain' and r['revised']['status']=='proposed' for r in results),
 'both_proposed':sum(r['baseline']['status']=='proposed' and r['revised']['status']=='proposed' for r in results),
 'both_abstained':sum(r['baseline']['status']=='abstain' and r['revised']['status']=='abstain' for r in results),
 'literal_spans_checked':spans,'shared_claim_variant_checks':shared,
 'independent_semantic_support':None,'independent_shopper_usefulness':None,
 'by_variant_risk_class':{k:{'families':sum(r['variant_risk_class']==k for r in results),'baseline_proposed':sum(r['variant_risk_class']==k for r in bp),'revised_proposed':sum(r['variant_risk_class']==k for r in rp)} for k in ('metadata-different','other')},
 'by_scope':{k:{'families':sum(r['scope']==k for r in results),'baseline_proposed':sum(r['scope']==k for r in bp),'revised_proposed':sum(r['scope']==k for r in rp)} for k in ('recent','archive-only')}}
(HERE/'holdout-metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
# All cases for independent reviewer. Do not claim review outcomes or use
# review labels to iterate further on frozen holdout.
header=['productCode','root','scope','variant_risk_class','representative_article_id','variant_count','baseline_family_title','revised_family_title','revised_pre_guard_title','revised_status','revised_reason','utility_proxy','representative_original_name','representative_v12_name','representative_source_description','shared_claims_json','all_variant_source_and_evidence_json','review_semantic_support','review_shopper_usefulness','review_variant_consistency','review_unsupported_claims','reviewer_notes']
with (HERE/'holdout-review-ready.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(header)
    for r in results:
        b=r['revised'];rep=next(s for s in r['source'] if s['article_id']==r['representative_article_id']);vmap={v['article_id']:v for v in b['variants']}
        v=[{**s,'revised':vmap[s['article_id']]} for s in r['source']]
        w.writerow([r['productCode'],r['root'],r['scope'],r['variant_risk_class'],r['representative_article_id'],r['variant_count'],r['baseline']['title'],b['title'],b['proposed_title'],b['status'],b['reason'],b['utility_proxy'],rep['original_name'],rep['v12_display_name'],rep['description'],json.dumps(b['shared_components'],ensure_ascii=False),json.dumps(v,ensure_ascii=False)]+['']*5)
print(json.dumps(metrics,indent=2))
