import pathlib,json,csv,gzip,re,hashlib
p=pathlib.Path(__file__).parent
f=p/'holdout.json'; assert hashlib.file_digest(f.open('rb'),'sha256').hexdigest()=='dc847a9638200cbda053f3b2a5c67d93faad0f137674af0d0842d5503f3d3b27'
src=p.parent/'source/articles.csv'
assert hashlib.file_digest(src.open('rb'),'sha256').hexdigest()=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
source={r['article_id'].zfill(10):r for r in csv.DictReader(src.open())}
active=set()
for x in (p.parent/'v12-baseline/public/data/shop-bits').glob('products-*.json.gz'):
 for r in json.load(gzip.open(x,'rt')):
  assert r['productCode']==source[r['id']]['product_code'].zfill(7)
  if r.get('recentPurchaseCount'):active.add(r['id'])
assert len(active)==28889
out={}
for t in json.load(f.open())['relevance_tasks']:
 c=t['source_criteria']; ids=[]; families=set()
 for i in active:
  r=source[i]
  if r['product_type_name'] not in c['types']:continue
  if c.get('colour_master') and r['perceived_colour_master_name'] not in c['colour_master']:continue
  if c.get('source_index_group') and r['index_group_name'] not in c['source_index_group']:continue
  if c.get('text_regex') and not re.search(c['text_regex'],r['prod_name']+' '+r['detail_desc'],re.I|re.S):continue
  if t['id']=='H041' and not any('baby' in r[x].lower() for x in ['index_name','section_name','department_name']):continue
  ids.append(i);families.add(r['product_code'])
 out[t['id']]={'supported_articles':sorted(ids),'support_families':len(families)}
(p/'holdout-labels.json').write_text(json.dumps({'tasks_sha256':'dc847a9638200cbda053f3b2a5c67d93faad0f137674af0d0842d5503f3d3b27','labels':out},separators=(',',':')))
