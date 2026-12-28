"""Emit approved exact-article display overlay only; no full-catalog candidate generation."""
import csv,json,gzip,hashlib
from pathlib import Path
P=Path(__file__).parent;R=P.parent;OV=R/'m4-title-overlay';IDX=OV/'public/data/shop-bits';sha=lambda b:hashlib.sha256(b).hexdigest()
pin=json.load((P/'pin.json').open()); assert sha(json.dumps(pin['sample'],separators=(',',':')).encode())==pin['sample_sha256']
audit=P/'independent-audit/judgments.csv'; source=P/'independent-review-ready.csv';summary=json.load((P/'independent-audit/summary.json').open())
assert sha(audit.read_bytes())==summary['judgment_sha256'] and sha(source.read_bytes())==summary['input_sha256']
judgments={r['productCode']:r for r in csv.DictReader(audit.open())};assert len(judgments)==72
rows={r['productCode']:r for r in map(json.loads,(P/'results.jsonl').open())};assert len(rows)==150
sourcecsv=R/'source/articles.csv';assert sha(sourcecsv.read_bytes())==pin['source_sha256']
allids={a['id'] for r in rows.values() if r['productCode'] in judgments for a in r['source']}
raw={r['article_id']:r for r in csv.DictReader(sourcecsv.open()) if r['article_id'] in allids};assert set(raw)==allids
groups={};hashes=[]
for f in sorted(IDX.glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
 b=f.read_bytes();hashes.append((f.name,sha(b)))
 for a in json.loads(gzip.decompress(b)):
  if a['id'] in allids:assert a['id'] not in groups;groups[a['id']]=a
chain=sha(json.dumps(hashes,separators=(',',':')).encode());assert chain==pin['shards_sha256_chain'];assert set(groups)==allids
entries={};trace={};counts={'descriptor_families':0,'sleeve_families':0,'held':0,'descriptor_articles':0,'sleeve_articles':0,'literal_spans':0}
def check_span(a,e):
 assert type(e['start'])==int and type(e['end'])==int and 0<=e['start']<e['end']<=len(a['description'])
 assert a['description'][e['start']:e['end']]==e['text']
 counts['literal_spans']+=1
for code,j in judgments.items():
 r=rows[code];c=r['candidate'];assert c['status']=='proposed' and j['semantic_support']=='supported' and j['style_identity_visible_preserved']=='yes'
 assert len(r['source'])==int(j['variants_reviewed'])==len(c['variants'])
 decision=j['conservative_decision']
 if decision.startswith('hold '):counts['held']+=1;continue
 assert r['risk']=='consistent' and len({a['type'] for a in r['source']})==1 and len({a['description'] for a in r['source']})==1
 chosen='descriptor' if decision.startswith('approve primary description') else 'sleeve'
 assert chosen=='descriptor' or decision.startswith('approve sleeve expansion only')
 counts[chosen+'_families']+=1
 emitted=0
 for a,v in zip(r['source'],c['variants']):
  aid=a['id'];live=groups[aid];o=raw[aid]
  assert aid==v['article_id'] and aid[:7]==code and live['productCode']==code and live['type']==a['type']==o['product_type_name']
  exact=live.get('sourceName',live['name']);assert exact==a['original_name']==o['prod_name']==v['raw_style']
  assert live['description']==a['description']==o['detail_desc']
  item={'productCode':code,'sourceStyle':exact,'sourceType':live['type']};evidence=[]
  if chosen=='descriptor':
   d=c['primary_descriptor'];assert d and d['text']==j['primary_descriptor']
   for e in d['evidence']:check_span(a,e);evidence.append(e)
   item['descriptor']=d['text']
  else:
   if not v['expansions']:continue
   rendered=exact;lengths=set()
   for x in sorted(v['expansions'],key=lambda e:-e['start']):
    assert exact[x['start']:x['end']]==x['raw']; e=x['evidence'];assert e['dimension']=='sleeve_length' and e['value'] in ('short','long')
    check_span(a,e);evidence.append(e);lengths.add(e['value'])
    rendered=rendered[:x['start']]+x['replacement']+rendered[x['end']:]
   assert rendered==v['expanded_style'] and len(lengths)==1
   item['readableStyle']=rendered;item['sleeve']=next(iter(lengths))
  assert aid not in entries and item.get('descriptor') or item.get('sleeve') # only approved display fields
  assert aid not in entries
  entries[aid]=item;trace[aid]={'decision':decision,'family':code,'sourceDescSha256':sha(a['description'].encode()),'evidence':evidence};emitted+=1
 assert emitted>0;counts[chosen+'_articles']+=emitted
assert counts['descriptor_families']==40 and counts['sleeve_families']==26 and counts['held']==6
candidate=sha((P/'candidate_v4.py').read_bytes());payload={'schemaVersion':1,'sourceSnapshotSha256':chain,'candidateVersion':candidate,'auditSha256':summary['judgment_sha256'],'entries':dict(sorted(entries.items()))}
blob=json.dumps(payload,separators=(',',':'),ensure_ascii=False).encode();contenthash=sha(blob);file='reviewed-titles-v4-'+contenthash[:12]+'.json'
compressed=gzip.compress(blob,compresslevel=9,mtime=0);(IDX/(file+'.gz')).write_bytes(compressed)
module=OV/'app/shop/title-overlay-data.ts'
module.write_text('// Generated from frozen independently reviewed exact articles.\nexport const TITLE_OVERLAY_FILE='+json.dumps(file)+' as const;\nexport const TITLE_SNAPSHOT='+json.dumps(chain)+' as const;\nexport const TITLE_CANDIDATE='+json.dumps(candidate)+' as const;\nexport const TITLE_AUDIT='+json.dumps(summary['judgment_sha256'])+' as const;\n')
receipt={'counts':counts,'exact_entries':len(entries),'asset':file+'.gz','raw_bytes':len(blob),'gzip_bytes':len(compressed),'payload_sha256':contenthash,'gzip_sha256':sha(compressed),'source_sha256':pin['source_sha256'],'snapshot_sha256':chain,'audit_sha256':summary['judgment_sha256'],'candidate':candidate,'trace':trace}
(P/'reviewed-overlay-receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k!='trace'},indent=2))
