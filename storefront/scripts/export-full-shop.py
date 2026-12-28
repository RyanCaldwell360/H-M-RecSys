"""Export only canonical reviewed source metadata for owner-private storefront. No user records."""
import csv,json,pathlib,sys,hashlib,argparse
from recency_assortment import apply_recent
from normalize_display_names import clean_display_name
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("scale",type=pathlib.Path);parser.add_argument("checkpoint",type=pathlib.Path);parser.add_argument("output",type=pathlib.Path)
parser.add_argument("--recency-json",type=pathlib.Path,help="Validated article-only aggregate from the private official Kaggle source")
args=parser.parse_args();scale=args.scale;checkpoint=args.checkpoint;site=pathlib.Path(__file__).resolve().parents[1]
source=scale.parent/'hm-agentic-pilot/source/data/articles.csv'
summary=json.loads((checkpoint/'summary.json').read_text())
assign=checkpoint/'assignments.jsonl'
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(source)=='25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b'
research=scale.parent/'hm-taxonomy-priority1'
vocab=research/'fresh/final/vocabulary.json'; facets=research/'facets/v2.json'
assert digest(vocab)=='f3c9d51b956d1ffd08adc1dff78698974fff687452f2716655e7b2cc1aba14c2'
assert digest(facets)=='cb18ea1b9140043d8cc38551c4af152ad2657cf2f787391ff045f60fda0c5573'
a={r['id']:r for r in map(json.loads,assign.open())}
rows={r['article_id'].zfill(10):r for r in csv.DictReader(source.open())}
assert len(rows)==105542 and set(a)<=set(rows)
photos={p.stem for p in (site/'public/products').glob('*.jpg')}
assert len(photos)==20 and photos<=set(a)
activity=json.loads((scale/'activity-sample.json').read_text())
assert not activity['window']['eligibleAsAssortmentProxy']
base=json.loads((site/'public/data/shop-catalog.json').read_text())
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
department={'Ladieswear':'Women','Ladies Accessories':'Women','Lingeries/Tights':'Women','Menswear':'Men','Divided':'Divided','Baby Sizes 50-98':'Baby','Children Sizes 92-140':'Kids','Children Sizes 134-170':'Kids','Children Accessories, Swimwear':'Kids','Sport':'Sport'}
nodes=json.loads(vocab.read_text()); dims=json.loads(facets.read_text())
products=[]
for id,r in a.items():
    if r.get('category') is None:continue
    s=rows[id]
    p=dict(id=id,productCode=s['product_code'],name=clean_display_name(s['prod_name'],s['product_type_name']),description=s['detail_desc'] or '',type=s['product_type_name'],colour=s['colour_group_name'],colourFamily=s['perceived_colour_master_name'],department=department.get(s['index_name'],s['index_name']),appearance=s['graphical_appearance_name'],path=r['category']['path'],facetReviewed=r.get('facets') is not None,facets=r['facets']['facets'] if r.get('facets') is not None else [])
    if p['name']!=s['prod_name']:p['sourceName']=s['prod_name']
    if id in photos:p['image']='/products/'+id+'.jpg'
    if id in activity['articles']:
        x=activity['articles'][id];p.update(observedPurchaseCount=x['transactionRows'],lastObservedPurchase=x['lastPurchaseDate'])
    products.append(p)
scope=dict(products=len(products),catalogSize=len(rows),reviewedFacets=sum(p['facetReviewed'] for p in products),categoryAssigned=sum(bool(p['path']) for p in products),photos=sum('image' in p for p in products))
assert len(products)==len({p['id'] for p in products})
assert scope['photos']==20
out=args.output;out.parent.mkdir(parents=True,exist_ok=True)
catalog=dict(schemaVersion=1,scope=scope,nodes=nodes,dimensions=dims,assortment=base['assortment'],products=products)
if args.recency_json:catalog=apply_recent(catalog,args.recency_json)
save(out,catalog)
print(scope, out.stat().st_size)
