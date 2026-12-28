"""Freeze a review set before any independent assessor sees outcomes.
Review all 300-family CSV if desired; this plan balances roots and cases.
"""
import csv,json,hashlib
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
rows=list(map(json.loads, (HERE/'pilot-results.jsonl').open()))
seed='independent-hm-v12-title-candidate-v2-2026-12-28'
digest=lambda r:hashlib.sha256((seed+'|'+r['productCode']).encode()).hexdigest()
# Prefer an independent set not seen in preliminary self audit. Still reserve
# minimum one family per eligible root. Sample 60 proposals, 20 abstentions
# for semantic precision, usefulness, and improvement opportunity.
self_seen={x['productCode'] for x in json.load((HERE/'manual-audit-plan.json').open())['sample']}
def select(status,n):
    pool=[r for r in rows if r['family']['status']==status]
    by=defaultdict(list)
    for r in pool:by[r['root']].append(r)
    picked=[min(v,key=lambda r:(r['productCode'] in self_seen,digest(r))) for _,v in sorted(by.items())]
    remaining=[r for r in pool if r['productCode'] not in {x['productCode'] for x in picked}]
    picked+=sorted(remaining,key=lambda r:(r['productCode'] in self_seen,digest(r)))[:n-len(picked)]
    assert len(picked)==n
    return picked
sample=select('proposed',60)+select('abstain',20)
assert len({r['productCode'] for r in sample})==80
# Do not conflate reviewer with self-auditor. Record any unavoidable overlap,
# and keep independent decisions blank. Sample is not prevalence-weighted.
plan={'seed':seed,'candidate_version':'2','sample_count':80,'proposed_count':60,'abstained_count':20,
      'self_audit_overlap_count':sum(r['productCode'] in self_seen for r in sample),
      'sample':[{'productCode':r['productCode'],'representative':r['representative'],'status':r['family']['status']} for r in sample]}
plan['sample_sha256']=hashlib.sha256(json.dumps(plan['sample'],separators=(',',':')).encode()).hexdigest()
(HERE/'independent-review-pin.json').write_text(json.dumps(plan,indent=2)+'\n')

def fields(r):
    f=r['family']; rep=next(s for s in r['source'] if s['article_id']==r['representative']); rv=next(v for v in f['variants'] if v['article_id']==r['representative'])
    source_by_id={s['article_id']:s for s in r['source']}
    data=[]
    for v in f['variants']:
        s=source_by_id[v['article_id']]
        data.append({**s,'candidate_variant_title':v['title'],'status':v['status'],'reason':v['reason'],'candidate_components':v['components'][:3],
                     'all_evidence_components':v['components']})
    return [r['productCode'],r['root'],r['scope'],r['representative'],r['variant_count'],f['status'], f['reason'],rep['original_name'],rep['v12_display_name'],
            f['title'],rv['title'],rep['description'],json.dumps(f['shared_components'],ensure_ascii=False),json.dumps(data,ensure_ascii=False)]
header=['productCode','root','scope','representative_article_id','variant_count','candidate_status','abstention_reason',
        'original_representative_name','v12_display_name','candidate_family_title','candidate_representative_variant_title',
        'representative_source_description','family_title_claims_json','all_variant_source_and_evidence_json','review_semantic_support',
        'review_shopper_usefulness','review_variant_consistency','review_unsupported_claims','review_suggested_title','reviewer_notes']
for fn,values in [('independent-review-ready.csv',sample),('all-family-review-ready.csv',rows)]:
    with (HERE/fn).open('w',newline='',encoding='utf-8') as out:
        w=csv.writer(out);w.writerow(header)
        for r in values:w.writerow(fields(r)+['']*6)
# One row per exact variant, for targeted debugging. No customer records.
with (HERE/'variant-evidence.csv').open('w',newline='',encoding='utf-8') as out:
    w=csv.writer(out);w.writerow(['productCode','article_id','original_name','v12_display_name','source_description','catalog_type','source_color','source_appearance','path_json',
        'candidate_family_title','candidate_variant_title','candidate_status','title_components_json','all_evidence_json'])
    for r in rows:
        smap={s['article_id']:s for s in r['source']}
        for v in r['family']['variants']:
            s=smap[v['article_id']];w.writerow([r['productCode'],s['article_id'],s['original_name'],s['v12_display_name'],s['description'],s['product_type_name'],s['color'],s['appearance'],json.dumps(s['path']),
                                    r['family']['title'],v['title'],v['status'],json.dumps(v['components'][:3],ensure_ascii=False),json.dumps(v['components'],ensure_ascii=False)])
print(json.dumps({k:v for k,v in plan.items() if k!='sample'},indent=2))
