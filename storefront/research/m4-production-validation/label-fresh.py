"""Immutable literal source-support labels for the fresh production smoke fixture."""
import pathlib,json,csv,gzip,re,hashlib,argparse
p=pathlib.Path(__file__).parent
ap=argparse.ArgumentParser();ap.add_argument('--source',type=pathlib.Path,default=p.parents[2]/'source/articles.csv');ap.add_argument('--index',type=pathlib.Path,default=p.parents[1]/'public/data/shop-bits');args=ap.parse_args()
f=p/'fresh-tasks.json'; sha=lambda x:hashlib.file_digest(x.open('rb'),'sha256').hexdigest()
assert sha(f)=='6081de0f56cfdbae0457a5794dbd67f6c7f58746dbe36c296bbb22fec339238f'
assert sha(args.source)=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
source={x['article_id'].zfill(10):x for x in csv.DictReader(args.source.open())};active=set()
for x in args.index.glob('products-*.json.gz'):
 for row in json.load(gzip.open(x,'rt')):
  assert row['productCode']==source[row['id']]['product_code'].zfill(7)
  if row.get('recentPurchaseCount'):active.add(row['id'])
assert len(active)==28889
out={}
for t in json.load(f.open())['relevance_tasks']:
 c=t['source_criteria']; ids=[]
 for i in active:
  r=source[i];text=r['prod_name']+' '+r['detail_desc']
  if r['product_type_name'] not in c['types']:continue
  if c.get('colour_master') and r['perceived_colour_master_name'] not in c['colour_master']:continue
  if c.get('source_index_group') and r['index_group_name'] not in c['source_index_group']:continue
  if c.get('source_index_name') and r['index_name'] not in c['source_index_name']:continue
  if c.get('exact_source_colour') and r['colour_group_name'] not in c['exact_source_colour']:continue
  if c.get('text_regex') and not re.search(c['text_regex'],text,re.I|re.S):continue
  if c.get('additional_text_regex') and not re.search(c['additional_text_regex'],text,re.I|re.S):continue
  ids.append(i)
 out[t['id']]={'supported_articles':sorted(ids),'support_families':len({source[i]['product_code'] for i in ids})}
(p/'fresh-labels.json').write_text(json.dumps({'tasks_sha256':sha(f),'source_sha256':sha(args.source),'labels':out},separators=(',',':'))+'\n')
print('Fresh source-positive tasks',sum(bool(x['support_families']) for x in out.values()),'/',len(out))
