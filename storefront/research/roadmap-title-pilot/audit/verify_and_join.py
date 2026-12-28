"""Independent read-only validation and frozen 80-row audit join."""
from pathlib import Path
import csv,json,collections,hashlib,re
p=Path(__file__).resolve().parent.parent
audit=p/'audit'
def rows(name,**kwargs):
    with (p/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f,**kwargs))
def counts(xs):return dict(collections.Counter(xs))
review_rows=rows('independent-review-ready.csv')
notes=rows('audit/independent-review-notes.tsv',delimiter='\t')
assert len(review_rows)==len(notes)==80
assert all(int(n['row'])==i for i,n in enumerate(notes,1))
assert len({r['productCode'] for r in review_rows})==80
cols=['row','productCode','root','scope','representative_article_id','variant_count','candidate_status','abstention_reason','v12_display_name','candidate_family_title','support','utility','issue_category','decision','suggested_title','notes']
judgments=[{k:({**r,**n})[k] for k in cols} for r,n in zip(review_rows,notes)]
with (audit/'independent-family-judgments.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(judgments)
source_rows=rows('all-family-review-ready.csv')
variant_rows=rows('variant-evidence.csv')
pilot=[json.loads(l) for l in (p/'pilot-results.jsonl').open()]
assert len(pilot)==len(source_rows)==300 and len(variant_rows)==636
assert {r['productCode'] for r in pilot}=={r['productCode'] for r in source_rows}
assert len({r['article_id'] for r in variant_rows})==len(variant_rows)
variant_ids={r['article_id'] for r in variant_rows}
token=lambda s:set(re.findall(r"[a-z0-9]+",s.casefold()))
def spanok(c,d):return 0<=c['start']<c['end']<=len(d) and d[c['start']:c['end']]==c['text']
def value_tokens(cs):return token(' '.join(c['value'] for c in cs))
bad_spans=[];bad_family=[];unexpected_title_tokens=[]
exact_spans=0;family_claims=0;family_claim_variant_checks=0;emitted=0
for row in pilot:
    fam=row['family'];vs=fam['variants'];src={r['article_id']:r for r in row['source']}
    assert len(src)==len(vs)==row['variant_count'] and set(src)=={v['article_id'] for v in vs}
    assert set(src)<=variant_ids
    for v in vs:
        s=src[v['article_id']]['description']
        for c in v['components']:
            exact_spans+=1
            if not spanok(c,s):bad_spans.append((row['productCode'],v['article_id'],c))
        if v['title']:
            emitted+=1;unexpected=token(v['title'])-value_tokens(v['components'])
            if unexpected:unexpected_title_tokens.append((v['article_id'],sorted(unexpected)))
    if fam['title']:
        emitted+=1;unexpected=token(fam['title'])-value_tokens(fam['shared_components'])
        if unexpected:unexpected_title_tokens.append((row['productCode'],sorted(unexpected)))
        for c in fam['shared_components']:
            family_claims+=1
            for v in vs:
                family_claim_variant_checks+=1
                if not any(x['dimension']==c['dimension'] and x['value']==c['value'] for x in v['components']):
                    bad_family.append((row['productCode'],v['article_id'],c))
csv_counts={}
csv_errors=[]
for col in ('title_components_json','all_evidence_json'):
    n=0
    for r in variant_rows:
        cs=json.loads(r[col]);n+=len(cs)
        for c in cs:
            if not spanok(c,r['source_description']):csv_errors.append((r['article_id'],col,c))
        if col=='title_components_json' and r['candidate_variant_title']:
            unexpected=token(r['candidate_variant_title'])-value_tokens(cs)
            if unexpected:csv_errors.append((r['article_id'],'unexpected title token',sorted(unexpected)))
    csv_counts[col]=n
proposed=[j for j in judgments if j['candidate_status']=='proposed']
abstained=[j for j in judgments if j['candidate_status']=='abstain']
distinct_desc=lambda r:len({v['description'] for v in json.loads(r['all_variant_source_and_evidence_json'])})
all_multi_diff=sum(distinct_desc(r)>1 for r in source_rows)
proposed_multi_diff=sum(distinct_desc(r)>1 for r in source_rows if r['candidate_status']=='proposed')
metrics={
    'review_method':'Independent model evidence/UX audit; frozen stratified sample; not a human study or random population estimate',
    'input_sha256':{n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in ['independent-review-ready.csv','all-family-review-ready.csv','variant-evidence.csv','pilot-results.jsonl']},
    'frozen_manual_review':{
        'family_rows':80,'proposed':len(proposed),'abstain':len(abstained),'article_variants':sum(int(r['variant_count']) for r in review_rows),
        'proposed_article_variants':sum(int(r['variant_count']) for r in review_rows if r['candidate_status']=='proposed'),
        'multi_article_families':sum(int(r['variant_count'])>1 for r in review_rows),
        'distinct_variant_description_families':sum(distinct_desc(r)>1 for r in review_rows),
        'semantic_support_on_proposed':counts(r['support'] for r in proposed),
        'shopper_utility_on_proposed':counts(r['utility'] for r in proposed),
        'review_decisions':counts(r['decision'] for r in judgments),
        'issues_on_proposed':counts(r['issue_category'] for r in proposed),
        'scope_review_outcomes':{s:counts(r['decision'] for r in judgments if r['scope']==s) for s in sorted({r['scope'] for r in judgments})}
    },
    'full_automated_lexical_verification':{
        'family_rows':len(pilot),'article_rows':len(variant_rows),'proposed_families':sum(r['family']['status']=='proposed' for r in pilot),
        'distinct_variant_description_families':all_multi_diff,'proposed_distinct_variant_description_families':proposed_multi_diff,
        'emitted_titles':emitted,'unexpected_title_tokens':unexpected_title_tokens,'pilot_description_component_spans':exact_spans,'invalid_pilot_spans':bad_spans,
        'distinct_family_claims':family_claims,'family_claim_variant_membership_checks':family_claim_variant_checks,'failed_family_claim_membership':bad_family,
        'variant_csv_components':csv_counts,'variant_csv_failures':csv_errors
    }
}
(audit/'independent-audit-metrics.json').write_text(json.dumps(metrics,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(metrics,indent=2,ensure_ascii=False))
assert not (bad_spans or bad_family or unexpected_title_tokens or csv_errors)
