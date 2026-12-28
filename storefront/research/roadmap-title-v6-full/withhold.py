"""Publication-only removal of three independently reviewed utility holds.
No changes to generator/other proposals/source/catalog; versioned output separate.
"""
from pathlib import Path
import json,gzip,hashlib,re
from collections import Counter
P=Path(__file__).parent;R=P.parent;FULL=R/'title-v6-full';BASE=R/'v17-title-v6-overlay';SRC=FULL/'presentation-assets';DEST=P/'public/data/shop-bits'
sha=lambda b:hashlib.sha256(b).hexdigest()
canon=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()
read=lambda p:json.loads(p.read_text())
gz=lambda b:gzip.compress(b,9,mtime=0)
r=read(FULL/'full-receipt.json');reviewdir=FULL/'independent-validation/ux-audit';summary=read(reviewdir/'summary.json')
assert summary['joint_pass']==97 and summary['families']==100 and summary['unsupported_factual_claims']==0
hold_codes=set(summary['hold']);assert hold_codes=={'0909071','0678968','0810832'}
for line in (reviewdir/'frozen-judgments.sha256').read_text().splitlines():
 digest,name=line.split(maxsplit=1);name=name.strip().lstrip('*');assert sha((reviewdir.parent/name).read_bytes())==digest
base_receipt_sha=sha((FULL/'full-receipt.json').read_bytes());review_sha=sha((reviewdir/'summary.json').read_bytes());judgments_sha=sha((reviewdir/'judgments.json').read_bytes())
oldprefix=r['asset_prefix'];pub_version=sha(canon({'base':base_receipt_sha,'review':review_sha,'judgments':judgments_sha,'withdrawn_families':sorted(hold_codes)}))[:12];prefix=oldprefix+'-pub-'+pub_version
DEST.mkdir(parents=True,exist_ok=True);(P/'app/shop').mkdir(parents=True,exist_ok=True);(P/'tests').mkdir(exist_ok=True)
ids=json.loads(gzip.decompress((BASE/'public/data/shop-bits/ids.json.gz').read_bytes()));assert len(ids)==r['total_articles']==105542
ordmap={aid:i for i,aid in enumerate(ids)}
size=r['shard_size'];count=(len(ids)+size-1)//size
presence=bytearray(gzip.decompress((SRC/r['presence_file']).read_bytes()));original_presence=bytes(presence)
manifest=bytearray(count*32);old_manifest=bytearray(count*32)
removed={};articles=Counter();families=set();changes=[];assets=[]
for item in r['asset_receipts']:
 old=SRC/item['file'];b=old.read_bytes();assert sha(b)==item['gzip_sha256']
 if 'shard'not in item:continue
 shard=item['shard'];payload=json.loads(gzip.decompress(b));assert payload['schemaVersion']==1
 oldraw=gzip.decompress(b);old_manifest[shard*32:(shard+1)*32]=hashlib.sha256(oldraw).digest()
 original=dict(payload['entries'])
 for aid,e in original.items():
  if e['productCode'] in hold_codes:
   assert aid not in removed and 'descriptor'in e
   i=ordmap[aid];assert i//size==shard and bool(presence[i>>3]&(1<<(i&7)))
   presence[i>>3]&=~(1<<(i&7));removed[aid]={**e,'ordinal':i,'shard':shard}
   del payload['entries'][aid]
 if len(payload['entries'])!=len(original):changes.append(shard);raw=canon(payload);data=gz(raw)
 else:raw=oldraw;data=b # unchanged shard bytes must remain identical
 if not payload['entries']:continue
 manifest[shard*32:(shard+1)*32]=hashlib.sha256(raw).digest()
 name=f'{prefix}-{shard}.json.gz';(DEST/name).write_bytes(data)
 for aid,e in payload['entries'].items():
  assert aid in ordmap and ordmap[aid]//size==shard and e['productCode']==aid[:7] and e['productCode'] not in hold_codes
  articles['descriptor' if 'descriptor'in e else 'sleeve']+=1;families.add(e['productCode'])
 assets.append({'shard':shard,'file':name,'entries':len(payload['entries']),'gzip_bytes':len(data),'gzip_sha256':sha(data),'raw_sha256':sha(raw),'unchanged_bytes':data==b})
assert set(removed)=={'0909071001','0678968001','0678968006','0810832001'} and sorted(changes)==[149,165,189]
assert articles=={'descriptor':22070,'sleeve':312} and len(families)==9963
assert sum(x.bit_count() for x in presence)==22382 and sum((a^b).bit_count() for a,b in zip(presence,original_presence))==4
assert sum(a!=b for a,b in zip(manifest,old_manifest))<=3*32
presence_name=prefix+'-presence.bin';manifest_name=prefix+'-shard-hashes.bin'
for name,raw in [(presence_name,bytes(presence)),(manifest_name,bytes(manifest))]:
 data=gz(raw);(DEST/(name+'.gz')).write_bytes(data);assets.append({'file':name+'.gz','gzip_bytes':len(data),'gzip_sha256':sha(data),'raw_sha256':sha(raw)})
config=(BASE/'app/shop/title-overlay-data.ts').read_text().replace(oldprefix,prefix)
config=re.sub(r'(?<=export const TITLE_PRESENCE_SHA=)"[0-9a-f]+"',json.dumps(sha(bytes(presence))),config)
config=re.sub(r'(?<=export const TITLE_MANIFEST_SHA=)"[0-9a-f]+"',json.dumps(sha(bytes(manifest))),config)
config=config.replace('TITLE_ARTICLE_COUNT=22386','TITLE_ARTICLE_COUNT=22382')
(P/'app/shop/title-overlay-data.ts').write_text('// Publication filtered: 3 reviewed utility holds removed.\n'+config)
tests=(BASE/'tests/title-overlay.test.mjs').read_text().replace('22074','22070')
tests=tests.replace("'0584282']);","'0584282','0909071','0678968','0810832']);")
(P/'tests/title-overlay.test.mjs').write_text(tests)
out={'base_receipt_sha256':base_receipt_sha,'full_ux_review_sha256':review_sha,'full_ux_judgments_sha256':judgments_sha,'publication_version':pub_version,'new_prefix':prefix,'old_prefix':oldprefix,'old_entries':r['proposed_articles'],'remaining_articles':sum(articles.values()),'remaining_families':len(families),'descriptor_articles':articles['descriptor'],'sleeve_articles':articles['sleeve'],'held_families':sorted(hold_codes),'removed':removed,'changed_shards':sorted(changes),'same_content_shards':sum(e.get('unchanged_bytes',False) for e in assets),'asset_count':len(assets),'asset_gzip_bytes':sum(e['gzip_bytes'] for e in assets),'assets':assets,'asset_chain_sha256':sha(canon(assets)),'config_sha256':sha((P/'app/shop/title-overlay-data.ts').read_bytes()),'test_sha256':sha((P/'tests/title-overlay.test.mjs').read_bytes())}
(P/'publication-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='assets'},indent=2))
