"""Export frozen study decisions for customer browsing; never predict or alter tags."""
import csv, json, pathlib, sys
site = pathlib.Path(__file__).resolve().parents[1]
research = pathlib.Path(sys.argv[1])
catalog = pathlib.Path(sys.argv[2])
def read(path): return json.loads((research / path).read_text())
def rows(path): return [json.loads(line) for line in (research / path).read_text().splitlines()]
train = rows('fresh/train.jsonl')
holdout = rows('holdout/products.jsonl')
paths = read('fresh/final/train-paths.json')
held_paths = read('holdout/C-report.json')['assignments']
facets = read('facets/round2-report.json')['assignments']
held_facets = read('holdout/D-report.json')['assignments']
nodes = read('fresh/final/vocabulary.json')
dimensions = read('facets/v2.json')
byid = {n['id']:n for n in nodes}
dim_values = {d['id']:{v['id'] for v in d['values']} for d in dimensions}
assert len(train)==5000 and len(holdout)==500 and len(facets)==1000 and len(held_facets)==500
ids={r['id'] for r in train+holdout}
assert len(ids)==5500 and set(paths)=={r['id'] for r in train}
assert set(held_paths)=={r['id'] for r in holdout}
with catalog.open() as f:
    source={r['article_id'].zfill(10):r for r in csv.DictReader(f) if r['article_id'].zfill(10) in ids}
assert set(source)==ids
department_map={'Ladieswear':'Women','Ladies Accessories':'Women','Lingeries/Tights':'Women','Menswear':'Men','Divided':'Divided','Baby Sizes 50-98':'Baby','Children Sizes 92-140':'Kids','Children Sizes 134-170':'Kids','Children Accessories, Swimwear':'Kids','Sport':'Sport'}
photos={p.stem for p in (site/'public/products').glob('*.jpg')}
products=[]
for cohort, items in [('discovery',train),('heldout',holdout)]:
    for r in items:
        aid=r['id']; s=source[aid]
        path=paths[aid] if cohort=='discovery' else held_paths[aid]['path']
        for i,n in enumerate(path):
            assert byid[n]['parent']==(path[i-1] if i else None)
        facet=(facets if cohort=='discovery' else held_facets).get(aid)
        assignments=facet['facets'] if facet else []
        for a in assignments:
            assert a['value'] in dim_values[a['dimension']]
        products.append({'id':aid,'name':r['name'],'description':r['description'] or '', 'type':r['type'],'colour':r['colour'],'colourFamily':s['perceived_colour_master_name'],'department':department_map.get(s['index_name'],s['index_name']), 'appearance':r['appearance'], 'path':path,'facetReviewed':facet is not None,'facets':assignments,
                         **({'image':f'/products/{aid}.jpg'} if aid in photos else {})})
data={'schemaVersion':1,'scope':{'products':len(products),'catalogSize':105542,'reviewedFacets':sum(p['facetReviewed'] for p in products),'categoryAssigned':sum(bool(p['path']) for p in products),'photos':sum('image' in p for p in products)},'nodes':nodes,'dimensions':dimensions,'products':products}
out=site/'public/data/shop-catalog.json'
out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
print(out.name,data['scope'],out.stat().st_size)
