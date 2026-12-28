"""Mechanical exact parity with already-frozen V5 source output, no new model judgments."""
from pathlib import Path
import json,gzip,hashlib
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'shelf-precompute-v5/m6-v5-top2-pilot'
V5=ROOT/'style-pilot/v5'
ids=json.load(gzip.open(ROOT/'v12-baseline/public/data/shop-bits/ids.json.gz','rt'));ordmap={a:i for i,a in enumerate(ids)}
rows=json.load(open(V5/'results.json'));tasks=json.load(open(V5/'seed-tasks.json'));assert len(rows)==len(tasks)==80
manifest=json.load(gzip.open(OUT/'manifest.json.gz','rt'));assert manifest['computedRows']==80 and manifest['ranker']=='v5' and manifest['limit']==2
out=[];fault=[]
for row,t in zip(rows,tasks):
 a=row['seed']['id'];assert a==t['id'] and row['scope']==t['scope'];i=ordmap[a];s=t['scope']
 shard=json.load(gzip.open(OUT/'shards'/f'style-{i//64}.json.gz','rt'))
 actual=[ids[j] for j in shard[f'{s}:{i}']];expected=[y['id'] for y in row['v5']]
 if actual!=expected:fault.append({'seed':a,'scope':s,'expected':expected,'actual':actual})
 out.append({'seed':a,'scope':s,'actual':actual,'expected':expected,'exact':actual==expected})
summary={'tasks':len(out),'exact_slate_matches':sum(t['exact'] for t in out),'exact_cards':sum(len(t['actual']) for t in out),'nonempty':sum(bool(t['actual']) for t in out),'faults':fault,'frozen_results_SHA256':hashlib.sha256((V5/'results.json').read_bytes()).hexdigest(),'planSHA256':manifest['planSHA256'],'productionClearance':False}
(OUT/'frozen-parity-summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));assert not fault
