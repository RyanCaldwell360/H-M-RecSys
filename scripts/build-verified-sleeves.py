import json,gzip,glob,hashlib,struct,sys,collections,pathlib
root=pathlib.Path(sys.argv[1]);data=root/'public/data/shop-bits'
ids=json.load(gzip.open(data/'ids.json.gz'));assert len(ids)==len(set(ids))==105542
ords={id:i for i,id in enumerate(ids)}
values=['long','short','sleeveless','three_quarter'];n=len(ids);w=(n+31)//32
bits=[[0]*w for _ in values];seen=set();counts=collections.Counter()
for f in data.glob('products-*.json.gz'):
 for p in json.load(gzip.open(f)):
  i=ords[p['id']];assert p['id'] not in seen;seen.add(p['id'])
  if not p.get('recentPurchaseCount'):continue
  counts['active']+=1
  if p.get('facetReviewed') is not True:continue
  verified={x['value'] for x in p.get('facets',[]) if x['dimension']=='sleeve_length' and x['value'] in values and x.get('evidence') and x['evidence'].lower() in p.get('description','').lower()}
  if len(verified)!=1:continue
  v=next(iter(verified));bits[values.index(v)][i//32]|=1<<(i%32);counts[v]+=1
assert len(seen)==n and counts['active']==28889
canonical=json.dumps(ids,separators=(',',':')).encode()
idhash=hashlib.sha256(canonical).digest()
raw=b'HMSLEEVE'+struct.pack('<II',n,w)+idhash+b''.join(struct.pack('<'+str(w)+'I',*b) for b in bits)
sha=hashlib.sha256(raw).hexdigest()
out=data/'verified-sleeves.bin.gz';out.write_bytes(gzip.compress(raw,mtime=0))
print(json.dumps(dict(counts=counts,raw_bytes=len(raw),gzip_bytes=out.stat().st_size,sha256=sha,idsha256=idhash.hex())))
