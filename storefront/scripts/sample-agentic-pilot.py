"""Reproduce the random article sample from the original H&M articles.csv."""
import argparse,csv,hashlib,json,random,pathlib
p=argparse.ArgumentParser()
p.add_argument('catalog',type=pathlib.Path)
p.add_argument('output',type=pathlib.Path)
p.add_argument('--seed',type=int,default=20261226)
p.add_argument('--size',type=int,default=1000)
args=p.parse_args()
with args.catalog.open(newline='',encoding='utf-8-sig') as f:
    records=list(csv.DictReader(f))
assert len({r['article_id'] for r in records})==len(records)
records.sort(key=lambda r:r['article_id'])
sample=random.Random(args.seed).sample(records,args.size)
mapping={'id':'article_id','name':'prod_name','type':'product_type_name','group':'product_group_name','department':'department_name','index':'index_name','garment':'garment_group_name','appearance':'graphical_appearance_name','color':'colour_group_name','description':'detail_desc'}
args.output.write_text(''.join(json.dumps({out:r[name] for out,name in mapping.items()},ensure_ascii=False,separators=(',',':'))+'\n' for r in sample))
print(json.dumps({'rows':len(records),'sample':len(sample),'seed':args.seed,'source_sha256':hashlib.sha256(args.catalog.read_bytes()).hexdigest()}))
