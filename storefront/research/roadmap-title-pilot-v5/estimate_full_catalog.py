"""Stratified estimator ONLY; reads frozen audit results, never invokes candidate generator."""
from pathlib import Path
import json,collections,statistics,math,hashlib
P=Path(__file__).parent;sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.load((P/'pin.json').open());rows=list(map(json.loads,(P/'results.jsonl').open()))
assert sha(json.dumps(pin['sample'],separators=(',',':')).encode())==pin['sample_sha256']
assert {r['productCode'] for r in rows}=={r['productCode'] for r in pin['sample']}
groups=collections.defaultdict(list)
for r in rows:groups['|'.join((r['scope'],r['kind'],r['risk']))].append(r)
def entrycount(r):
 c=r['candidate'];return len(c['variants']) if c['primary_descriptor'] else sum(bool(v['expansions']) for v in c['variants'])
metrics={'eligible_families':lambda r:int(r['candidate']['status']=='proposed'),'descriptor_families':lambda r:int(bool(r['candidate']['primary_descriptor'])),'expansion_families':lambda r:int(any(v['expansions'] for v in r['candidate']['variants'])),'potential_article_entries':entrycount}
out={'limitations':'Survey-style estimates of mechanical rule eligibility not independently approved, not actual generation. Based on deterministic stratified hash sample rather than a true random sample with known inferential design; approximate variability only. 800 prior families excluded. Does not estimate shopper approval/utility. Rule changes and broad-field gate may sharply lower actual scope.','sample_sha256':pin['sample_sha256'],'results_sha256':sha((P/'results.jsonl').read_bytes()),'eligible_population_families':sum(pin['population'].values()),'estimate':{}}
for name,fn in metrics.items():
 total=variance=0;scope=collections.Counter()
 for k,N in pin['population'].items():
  if N<=0:continue
  rs=groups[k];n=len(rs);assert n>0 and n<=N and n==pin['quota'][k]
  ys=[fn(r) for r in rs];estimate=N*statistics.mean(ys)
  total+=estimate;scope[k.split('|')[0]]+=estimate
  if n>1:variance+=N*N*(1-n/N)*statistics.variance(ys)/n
 se=math.sqrt(variance)
 out['estimate'][name]={'estimated_total':total,'scope':dict(scope),'approximate_standard_error':se,'illustrative_95_percent_range':[max(0,total-1.96*se),total+1.96*se]}
pilot=json.load((P.parent/'title-pilot-v4/reviewed-overlay-receipt.json').open())
n=out['estimate']['potential_article_entries']['estimated_total'];out['storage_estimate']={'pilot_entries':pilot['exact_entries'],'pilot_gzip_bytes':pilot['gzip_bytes'],'pilot_raw_bytes':pilot['raw_bytes'],'raw_bytes_linear':n*pilot['raw_bytes']/pilot['exact_entries'],'single_gzip_bytes_linear':n*pilot['gzip_bytes']/pilot['exact_entries'],'planning_sharded_compressed_range_bytes':[500000,2000000],'note':'Linear pilot ratio likely under/over estimates distinct strings; sharded headers/cache tradeoff. Measure exact when generation authorized.'}
(P/'full-catalog-estimate.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
