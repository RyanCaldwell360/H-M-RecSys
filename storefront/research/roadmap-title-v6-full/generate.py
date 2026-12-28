"""One-process, evidence-validated V6 candidate generation after independent gate.
Never writes live source or deploys. Checkpoints are stable family-hash buckets.
"""
import csv,gzip,json,hashlib,re,os,sys
from pathlib import Path
from collections import defaultdict,Counter
P=Path(__file__).parent;ROOT=P.parent;V=ROOT/'title-pilot-v6';SOURCE=ROOT/'source/articles.csv';IDX=ROOT/'.sites-checkout/public/data/shop-bits'
sys.path.insert(0,str(V));from candidate_v6 import family
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
def atomic(path,b):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_bytes(b);os.replace(tmp,path)
def read(path):return json.loads(path.read_text())
def gz(b):return gzip.compress(b,compresslevel=9,mtime=0)
def plain(s,maxlen):
 return isinstance(s,str) and 0<len(s)<=maxlen and s==s.strip() and not re.search(r'[<>\x00-\x1f\x7f]',s)
def repetitive(title):
 # General readability veto only: adjacent repetitions including a simple plural.
 words=re.findall(r'[\w]+',title.lower())
 def root(w):
  if w.endswith('ies') and len(w)>4:return w[:-3]+'y'
  if w.endswith('s') and not w.endswith('ss') and len(w)>3:return w[:-1]
  return w
 return any(root(a)==root(b) for a,b in zip(words,words[1:]))
def test_veto():
 assert repetitive('Short shorts') and repetitive('Denim denim jacket') and not repetitive('Short-sleeve dress')
test_veto()
pin=read(V/'pin.json');audit_file=V/'independent-variant-ux-summary.json';audit=read(audit_file);audit_sha=sha(audit_file.read_bytes())
assert audit['joint_pass']==55 and audit['proposals']==56 and audit['joint_rate']>=.95 and audit['unsupported_factual_claims']==0
assert sha((V/'independent-review-ready.csv').read_bytes())==audit['source_file_sha256']
assert sha((V/'independent-variant-ux-judgments.json').read_bytes())=='f5e03283e1347b2fa16c5a98a8c0add6577f4c16bc53664c03636ab9faeead3e'
assert audit_sha=='a405d2c2686441592d10f95833c8bbc766119dff7b442d1f2999f8a571622511'
source_hash=sha(SOURCE.read_bytes());assert source_hash==pin['source_sha256']
rule_hashes={n:sha((ROOT/n).read_bytes()) for n in ['title-pilot-v6/candidate_v6.py','title-pilot-v4/candidate_v4.py','title-pilot-v3/candidate_v3.py']}
assert list(rule_hashes.values())==['c1320422eba79781acc03872ddc400387d397178e2c7d37285c97a15f63e7f9d','11e7881bef4c638ebf8d6324c871ab3dce5bc91aff44bbcbfd9382642e611c31','feae0ff1a1fc8774a5cf356bab0a763f199f116dd12bbbad1df5b43083143a03']
source={r['article_id']:r for r in csv.DictReader(SOURCE.open())};assert len(source)==105542
ids=json.loads(gzip.decompress((IDX/'ids.json.gz').read_bytes()));assert len(ids)==len(set(ids))==len(source)
ordinal={a:i for i,a in enumerate(ids)}
groups=defaultdict(list);hashes=[]
for f in sorted(IDX.glob('products-*.json.gz'),key=lambda f:int(f.name.split('-')[1].split('.')[0])):
 b=f.read_bytes();hashes.append((f.name,sha(b)))
 for j,p in enumerate(json.loads(gzip.decompress(b))):
  aid=p['id'];r=source[aid]
  assert aid==ids[int(f.name.split('-')[1].split('.')[0])*32+j]
  assert p['productCode']==r['product_code']==aid[:7] and p['type']==r['product_type_name'] and p['description']==r['detail_desc']
  assert p.get('sourceName',p['name'])==r['prod_name'];p['original_name']=r['prod_name'];groups[p['productCode']].append(p)
chain=sha(json.dumps(hashes,separators=(',',':')).encode());assert chain==pin['shards_sha256_chain'];assert len(groups)==47224
policy={'method':'V6 unchanged candidate + generic adjacent repeated-term readability veto + v17 display parser guard','quantity':'deny all','original_style':'preserve exact raw and unchanged source name/postings','descriptor':'only V6 explicit primary noun+feature','sleeve_only':'exact source-supported sleeve; clear style noun; separate detail','repetition':'adjacent word/plural stem repetition rejected','shard_ordinal_size':512,'version':1}
policy_sha=sha(canon(policy))
config={'schemaVersion':1,'source_sha256':source_hash,'sourceSnapshotSha256':chain,'ids_gzip_sha256':sha((IDX/'ids.json.gz').read_bytes()),'rule_hashes':rule_hashes,'candidateVersion':sha(canon({'rules':rule_hashes,'policy':policy})),'policy':policy,'policy_sha256':policy_sha,'auditSha256':audit_sha,'audit_packet_sha256':audit['source_file_sha256'],'audit_joint_pass':audit['joint_pass'],'audit_joint_n':56,'generator_sha256':sha(Path(__file__).read_bytes()),'expected_families':len(groups),'expected_articles':len(ids),'bucket_count':256}
runid=sha(canon(config))[:16]
cp=P/'checkpoints';config_file=P/'run-config.json'
if config_file.exists():assert read(config_file)==config
else:atomic(config_file,canon(config)+b'\n')
buckets=defaultdict(list)
for code,items in groups.items():buckets[sha(code.encode())[:2]].append(code)
def check_span(a,e):
 assert type(e['start'])==int and type(e['end'])==int and 0<=e['start']<e['end']<=len(a['description'])
 assert a['description'][e['start']:e['end']]==e['text']
def candidates(code,items):
 # Entire family grouped before proposal; exact variant evidence always revalidated.
 items=sorted(items,key=lambda a:a['id'])
 rep=min(items,key=lambda a:(not bool(a.get('recentPurchaseCount')),not bool(a.get('image')),-int(a.get('recentPurchaseCount',0)),a['id']))
 c=family(items,rep['id']);d=c['primary_descriptor']
 reason=c['reason'];vmap={v['article_id']:v for v in c['variants']};assert set(vmap)=={a['id'] for a in items}
 if c['status']=='proposed' and d and repetitive(d['text']):reason='repetitive_primary_presentation'
 if c['status']=='proposed' and d:assert d['kind']=='specific_type_feature'
 out=[]
 if c['status']=='proposed' and any(not plain(a['original_name'],200) or not plain(a['type'],100) for a in items):reason='runtime_raw_identity_guard'
 if c['status']=='proposed' and d and not plain(d['text'],100):reason='runtime_descriptor_guard'
 for a in items:
  aid=a['id'];v=vmap[aid];assert v['raw_style']==a['original_name']
  style=a['original_name'];fields={};evidence=[];rowreason=reason
  if c['status']=='proposed' and reason is None:
   if d:
    assert not v['expansions'] and v['expanded_style']==style
    for e in d['evidence']:check_span(a,e);evidence.append(e)
    fields={'descriptor':d['text']}
   elif v['expansions']:
    new=style;lengths=set()
    for x in sorted(v['expansions'],key=lambda x:-x['start']):
     assert style[x['start']:x['end']]==x['raw']
     e=x['evidence'];assert e['dimension']=='sleeve_length' and e['value'] in ('short','long')
     check_span(a,e);evidence.append(e);lengths.add(e['value'])
     new=new[:x['start']]+x['replacement']+new[x['end']:]
    assert new==v['expanded_style'] and len(lengths)==1
    if plain(new,200) and new!=style:fields={'readableStyle':new,'sleeve':next(iter(lengths))}
    else:rowreason='runtime_sleeve_display_guard';evidence=[]
   else:rowreason='variant_no_verified_expansion'
  assert not fields or len({a['type'] for a in items})==1 and len({a['description'] for a in items})==1
  n={'article_id':aid,'productCode':code,'ordinal':ordinal[aid],'sourceStyle':style,'sourceName':a['name'],'sourceType':a['type'],'sourceDescSha256':sha(a['description'].encode()),'scope':'recent' if a.get('recentPurchaseCount') else 'archive-only','status':'proposed' if fields else 'abstain','reason':None if fields else rowreason or 'no_reviewable_field','fields':fields,'evidence':evidence}
  out.append(n)
 return out
for i,key in enumerate(f'{x:02x}' for x in range(256)):
 codes=sorted(buckets[key]);bucket_ids=sorted(a['id'] for code in codes for a in groups[code])
 input_hash=sha(canon([(aid,source[aid]['prod_name'],source[aid]['detail_desc'],source[aid]['product_type_name']) for aid in bucket_ids]))
 f=cp/(key+'.jsonl.gz');receipt=cp/(key+'.receipt.json')
 if f.exists() and receipt.exists():
  r=read(receipt);assert r['runid']==runid and r['input_sha256']==input_hash and r['gzip_sha256']==sha(f.read_bytes()) and r['article_count']==len(bucket_ids)
 else:
  rows=[r for code in codes for r in candidates(code,groups[code])]
  assert sorted(r['article_id'] for r in rows)==bucket_ids
  lines=b''.join(canon(r)+b'\n' for r in rows);data=gz(lines)
  r={'runid':runid,'bucket':key,'input_sha256':input_hash,'family_count':len(codes),'article_count':len(rows),'proposed_articles':sum(r['status']=='proposed' for r in rows),'raw_sha256':sha(lines),'gzip_sha256':sha(data),'status':'complete'}
  atomic(f,data);atomic(receipt,canon(r)+b'\n')
 if i%32==31:print('checkpoint',i+1,'/256',flush=True)
# Re-read all validated checkpoint bytes; exact unique article coverage; build only sparse presentation candidates in isolated data folder.
seen=set();receipts=[];proposed={};stat=Counter();familyfields=defaultdict(set);familyscope={code:'recent-family' if any(a.get('recentPurchaseCount') for a in g) else 'archive-only-family' for code,g in groups.items()}
for key in (f'{x:02x}' for x in range(256)):
 f=cp/(key+'.jsonl.gz');r=read(cp/(key+'.receipt.json'));b=f.read_bytes();assert sha(b)==r['gzip_sha256']
 lines=gzip.decompress(b);assert sha(lines)==r['raw_sha256'];receipts.append(r)
 for row in map(json.loads,lines.splitlines()):
  aid=row['article_id'];assert aid not in seen;seen.add(aid);assert ordinal[aid]==row['ordinal']
  orig=source[aid];assert orig['prod_name']==row['sourceStyle'] and orig['product_type_name']==row['sourceType'] and sha(orig['detail_desc'].encode())==row['sourceDescSha256']
  if row['status']=='abstain':stat['article_abstain:'+str(row['reason'])]+=1;continue
  e=row['fields'];assert ('descriptor'in e)^('sleeve'in e)
  for span in row['evidence']:
   assert orig['detail_desc'][span['start']:span['end']]==span['text'];stat['literal_spans']+=1
  stat['descriptor_articles' if 'descriptor'in e else 'sleeve_articles']+=1
  stat['scope_article:'+row['scope']]+=1
  familyfields[row['productCode']].add('descriptor' if 'descriptor'in e else 'sleeve')
  proposed[aid]={'productCode':row['productCode'],'sourceStyle':row['sourceStyle'],'sourceType':row['sourceType'],**e}
assert seen==set(ids) and len(proposed)==stat['descriptor_articles']+stat['sleeve_articles']
withdraw=read(ROOT/'v17-title-withdrawal/receipt.json')['removed'];assert not set(withdraw)&set(proposed), 'known multipack/compound ambiguity must abstain'
shard_size=policy['shard_ordinal_size'];shards=defaultdict(dict);presence=bytearray((len(ids)+7)//8)
for aid,e in proposed.items():
 i=ordinal[aid];presence[i>>3]|=1<<(i&7);shards[i//shard_size][aid]=e
assets=P/'presentation-assets';assets.mkdir(exist_ok=True);asset_receipts=[]
prefix='reviewed-titles-v6-'+runid
for b,entries in sorted(shards.items()):
 payload={'schemaVersion':1,'sourceSnapshotSha256':chain,'candidateVersion':config['candidateVersion'],'auditSha256':audit_sha,'entries':dict(sorted(entries.items()))}
 raw=canon(payload);data=gz(raw);name=f'{prefix}-{b}.json.gz';atomic(assets/name,data);asset_receipts.append({'shard':b,'file':name,'entries':len(entries),'raw_bytes':len(raw),'gzip_bytes':len(data),'gzip_sha256':sha(data)})
presence_file=prefix+'-presence.bin.gz';pd=gz(bytes(presence));atomic(assets/presence_file,pd)
asset_receipts.append({'file':presence_file,'raw_bytes':len(presence),'gzip_bytes':len(pd),'gzip_sha256':sha(pd)})
receipt={'runid':runid,'config':config,'checkpoint_chain_sha256':sha(canon(receipts)),'checkpoint_receipts':receipts,'total_articles':len(seen),'total_families':len(groups),'proposed_articles':len(proposed),'proposed_families':len(familyfields),'descriptor_families':sum('descriptor'in v for v in familyfields.values()),'sleeve_families':sum('sleeve'in v for v in familyfields.values()),'abstained_families':len(groups)-len(familyfields),'family_scope':dict(Counter(familyscope[c] for c in familyfields)), 'stats':dict(stat),'withdrawn_v4_entries_confirmed_absent':len(withdraw),'asset_prefix':prefix,'presence_file':presence_file,'shard_size':shard_size,'asset_receipts':asset_receipts,'total_gzip_bytes':sum(e['gzip_bytes'] for e in asset_receipts),'total_raw_asset_bytes':sum(e['raw_bytes'] for e in asset_receipts),'asset_chain_sha256':sha(canon(asset_receipts))}
atomic(P/'full-receipt.json',canon(receipt)+b'\n')
print(json.dumps({k:v for k,v in receipt.items() if k not in ['config','checkpoint_receipts','asset_receipts']},indent=2),flush=True)
