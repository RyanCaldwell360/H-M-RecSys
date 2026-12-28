"""Exact photo annotation and sample transaction join, not inventory inference."""
import csv,json,pathlib,sys,collections,datetime
site=pathlib.Path(__file__).resolve().parents[1];out=site/'public/data/shop-catalog.json';data=json.loads(out.read_text());products={p['id']:p for p in data['products']}
nodes={n['id']:n for n in data['nodes']};dims={d['id']:d for d in data['dimensions']}
photos={p.stem for p in (site/'public/products').glob('*.jpg')};annot=json.loads(pathlib.Path(sys.argv[3]).read_text())
assert len(photos)==20 and {a['id'] for a in annot}==photos
src={r['article_id'].zfill(10):r for r in csv.DictReader(open(sys.argv[1])) if r['article_id'].zfill(10) in photos}
assert set(src)==photos
deps={'Ladieswear':'Women','Ladies Accessories':'Women','Lingeries/Tights':'Women','Menswear':'Men','Divided':'Divided','Baby Sizes 50-98':'Baby','Children Sizes 92-140':'Kids','Children Sizes 134-170':'Kids','Children Accessories, Swimwear':'Kids','Sport':'Sport'}
counts=collections.Counter();last={};dates=set()
for r in csv.DictReader(open(sys.argv[2])):
 aid=r['article_id'].zfill(10);day=datetime.date.fromisoformat(r['t_dat']);counts[aid]+=1;last[aid]=max(day,last.get(aid,day));dates.add(day)
assert set(counts)==photos
for a in annot:
 aid=a['id'];r=src[aid];path=a['path'];desc=r['detail_desc'];name=r['prod_name'];typ=r['product_type_name'];texts=(name,desc) if desc else (name,typ)
 assert len(path)==len(a['evidence'])
 for i,n in enumerate(path):
  assert nodes[n]['parent']==(path[i-1] if i else None) and any(a['evidence'][i] in t for t in texts)
 if aid in products:assert products[aid]['path']==path
 else:products[aid]={'id':aid,'name':name,'description':desc,'type':typ,'colour':r['colour_group_name'],'colourFamily':r['perceived_colour_master_name'],'department':deps.get(r['index_name'],r['index_name']),'appearance':r['graphical_appearance_name'],'path':path}
 seen=set();perdim=collections.Counter()
 for f in a['facets']:
  d=dims[f['dimension']];assert f['value'] in {v['id'] for v in d['values']} and f['evidence'] and any(f['evidence'] in t for t in texts)
  pair=(f['dimension'],f['value']);assert pair not in seen;seen.add(pair);perdim[f['dimension']]+=1;assert d['multiValued'] or perdim[f['dimension']]==1
 products[aid].update(facetReviewed=True,facets=a['facets'],image=f'/products/{aid}.jpg',observedPurchaseCount=counts[aid],lastObservedPurchase=last[aid].isoformat())
data['products']=list(products.values());data['scope'].update(products=len(products),reviewedFacets=sum(p.get('facetReviewed',False) for p in products.values()),categoryAssigned=sum(bool(p['path']) for p in products.values()),photos=sum(bool(p.get('image')) for p in products.values()))
data['assortment']={'status':'sample','start':min(dates).isoformat(),'end':max(dates).isoformat(),'daysObserved':len(dates),'observedArticleCount':len(counts),'transactionRows':sum(counts.values()),'windowDays':30,'note':'Only 7 sampled days and 20 articles; no full 30-day assortment claim. Missing observations are unknown, not unavailable.'}
out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
print(data['scope'],data['assortment'])
