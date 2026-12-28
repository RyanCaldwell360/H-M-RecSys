"""Offline bounded candidate retrieval + exact-article shelf shard format.
Ranker adapter can use V3 or V4; no deployment. Full source index is private;
client receives only recommendation ordinals and existing product-detail shards.
"""
import sys,json,gzip,hashlib,time,heapq,math,statistics,random,struct
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'similarity-pilot-v4'))
from v4 import V4,specialist_guard
from v3 import V3
from pilot import load,fkey,source_rows,proxy,tokens
SRC=HERE.parent/'v12-baseline/public/data/shop-bits'
MAX_CAND=384; POSTING_CAP=512; MAX_TEXT_KEYS=8; MAX_FACET_KEYS=6
def sha(x):return hashlib.sha256(x.encode()).digest()
def readgz(p):return json.load(gzip.open(p,'rt'))
def writegz(p,data):p.write_bytes(gzip.compress(json.dumps(data,separators=(',',':'),ensure_ascii=False).encode(),compresslevel=6,mtime=0))
def quant(a,p):return sorted(a)[int((len(a)-1)*p)]
def pk(x):return x.get('productCode') or x['id']
class PostingIndex:
    def __init__(self,p,ranker,ids):
        self.p=p;self.r=ranker;self.ids=ids;self.ord={a:i for i,a in enumerate(ids)}
        # Materialize all exact article variants into dept-scoped postings in both scopes.
        self.postings=defaultdict(list);self.active=defaultdict(list)
        for ordinal,aid in enumerate(ids):
            x=p[aid]; dept=x['department'];path=x['path']
            keys={('type',x['type']),('colour',x.get('colourFamily',''))}
            keys.update(('path',t) for t in path)
            keys.update(('facet',d+':'+v) for d,v in ranker.features[aid][1])
            keys.update(('token',t) for t in ranker.features[aid][0] if 3<=ranker.df[t]<=20000)
            for k,v in keys:
                key=(dept,k,v);self.postings[key].append(ordinal)
                if x.get('recentPurchaseCount',0)>0:self.active[key].append(ordinal)
    def selected_keys(self,aid):
        x=self.p[aid];dept=x['department'];path=x['path'];out=[]
        if path:
            # Preserve deep category specificity, fallback parent/root; no forced recommendations.
            for t,w in zip(reversed(path[-3:]), [6,3,1]):out.append(((dept,'path',t),w))
        out.append(((dept,'type',x['type']),5))
        out.append(((dept,'colour',x.get('colourFamily','')),0.35))
        facets=sorted(self.r.features[aid][1],key=lambda q:len(self.postings.get((dept,'facet',q[0]+':'+q[1]),[])))[:MAX_FACET_KEYS]
        out.extend(((dept,'facet',d+':'+v),2) for d,v in facets)
        terms=sorted((t for t in self.r.features[aid][0] if 3<=self.r.df[t]<=20000),key=lambda t:(len(self.postings.get((dept,'token',t),[])),t))[:MAX_TEXT_KEYS]
        out.extend(((dept,'token',t),3) for t in terms)
        return out
    def retrieve(self,aid,scope):
        x=self.p[aid];path=x['path'];dept=x['department'];post=self.active if scope=='active' else self.postings
        weights=defaultdict(float);reads=0
        for key,w in self.selected_keys(aid):
            li=post.get(key,[]);n=len(li)
            if not n:continue
            # Stable diversified window in sorted ordinal posting, bounded at 512. Rare keys often fully covered.
            if n>POSTING_CAP:
                start=int.from_bytes(sha(aid+'|'+'|'.join(key))[:8],'big')%n
                li=li[start:start+POSTING_CAP] if start+POSTING_CAP<=n else li[start:]+li[:(start+POSTING_CAP)%n]
            reads+=len(li)
            for i in li:
                y=self.p[self.ids[i]]
                if pk(y)==pk(x):continue
                if not ((path and y['path'] and path[0]==y['path'][0]) or x['type']==y['type']):continue
                weights[i]+=w
        # Avoid wasting candidate budget on many colors from same family; score exact variants individually.
        # Keep two variants, with a preference for retrieved matching exact color family as only tie-break.
        best=heapq.nsmallest(MAX_CAND*3,weights,key=lambda i:(-weights[i],-int(self.p[self.ids[i]].get('colourFamily')==x.get('colourFamily')),i))
        output=[];families=Counter()
        for i in best:
            fam=pk(self.p[self.ids[i]])
            if families[fam]>=2:continue
            output.append(self.ids[i]);families[fam]+=1
            if len(output)==MAX_CAND:break
        return output,reads
    def rank(self,aid,scope,version):
        candidates,reads=self.retrieve(aid,scope);choices={}
        for bid in candidates:
            a,b=self.p[aid],self.p[bid];s,w=self.r.score(aid,bid);z,_=V3.gate(self.r,aid,bid,w,s)
            if z is None:continue
            if version=='v4' and specialist_guard(self.r.special[aid],self.r.special[bid]):continue
            key=(-z,-int(bool(b.get('image'))),-b.get('recentPurchaseCount',0),bid);fam=pk(b)
            if fam not in choices or choices[fam][0]>key:choices[fam]=(key,bid)
        return [b for _,b in sorted(choices.values())[:12]],len(candidates),reads
def freeze(p):
    rng=random.Random(520261228); groups=defaultdict(list)
    for a,x in p.items():
        scope='active' if x.get('recentPurchaseCount',0)>0 else 'archive';root=x['path'][0] if x['path'] else '__uncategorized'
        groups[scope,root].append(a)
    for a in groups.values():rng.shuffle(a)
    out=[];seen=set()
    for scope in ('active','archive'):
        keys=sorted(k for k in groups if k[0]==scope);n=0
        while n<480:
            progress=False
            for key in keys:
                q=groups[key]
                while q and pk(p[q[-1]]) in seen:q.pop()
                if q and n<480:
                    a=q.pop();seen.add(pk(p[a]));out.append({'seed':a,'scope':scope,'cohort':'root-balanced'});n+=1;progress=True
            if not progress:raise RuntimeError('insufficient families')
    # Exact variant pair challenge: distinct exact articles of same family, distinct color or appearance, both active.
    families=defaultdict(list)
    for a,x in p.items():
        if x.get('recentPurchaseCount',0)>0 and pk(x) not in seen:families[pk(x)].append(a)
    eligible=[(f,sorted(ids)) for f,ids in families.items() if len({(p[a]['colour'],p[a]['appearance']) for a in ids})>=2]
    rng.shuffle(eligible)
    for f,ids in eligible[:20]:
        a=ids[0];b=next(y for y in ids if (p[y]['colour'],p[y]['appearance'])!=(p[a]['colour'],p[a]['appearance']))
        out.extend({'seed':x,'scope':'active' if j==0 else 'archive','cohort':'exact-variant-pair','pair':f} for j,x in enumerate([a,b]))
    assert len(out)==1000 and len({a['seed'] for a in out})==1000
    dest=HERE/'seeds.json'
    if dest.exists():assert json.loads(dest.read_text())==out
    else:dest.write_text(json.dumps(out,indent=2)+'\n')
    return out
def main():
    p=load(SRC);ids=readgz(SRC/'ids.json.gz');assert len(ids)==105542 and set(ids)==set(p)
    seeds=freeze(p);print('frozen',hashlib.sha256((HERE/'seeds.json').read_bytes()).hexdigest(),flush=True)
    begin=time.perf_counter();ranker=V4(p);feature_sec=time.perf_counter()-begin
    begin=time.perf_counter();index=PostingIndex(p,ranker,ids);postings_sec=time.perf_counter()-begin
    print('index',len(index.postings),'archive keys',len(index.active),'active keys',flush=True)
    # Save complete offline posting records as gzipped JSON shards; this is not browser-delivered.
    build=HERE/'offline-postings';build.mkdir(exist_ok=True)
    counts={}
    for name,mapping in [('archive',index.postings),('active',index.active)]:
        shards=defaultdict(dict)
        for k,v in sorted(mapping.items()):
            key='|'.join(k);h=sha(key)[0];shards[h][key]=v
        for h,shard in sorted(shards.items()):writegz(build/f'{name}-{h:02x}.json.gz',shard)
        counts[name]={'keys':len(mapping),'memberships':sum(map(len,mapping.values())),'bytes':sum(f.stat().st_size for f in build.glob(name+'-*.gz'))}
    # Benchmark one ranker choice only (adapter remains replaceable); exact selected seed article, not canonical family.
    version=sys.argv[1] if len(sys.argv)>1 else 'v4';assert version in ['v3','v4']
    rows=[];errors=[];buildtime=time.perf_counter()
    for j,t in enumerate(seeds):
        a=t['seed'];s=t['scope'];begin=time.perf_counter();rec,n,reads=index.rank(a,s,version);lat=(time.perf_counter()-begin)*1000
        if len(rec)>12 or len(set(pk(p[x]) for x in rec))!=len(rec) or any(pk(p[x])==pk(p[a]) or p[x]['department']!=p[a]['department'] or (s=='active' and p[x].get('recentPurchaseCount',0)<=0) or (p[x].get('image') and not (p[x]['image'].endswith('/'+x+'.webp') or p[x]['image']=='/products/'+x+'.jpg')) or (version=='v4' and specialist_guard(ranker.special[a],ranker.special[x])) for x in rec):errors.append({'seed':a,'scope':s})
        rows.append({**t,'results':rec,'candidates':n,'postingReads':reads,'ms':lat})
        if (j+1)%200==0:print('ranked',j+1,flush=True)
    elapsed=time.perf_counter()-buildtime
    # Compare exact exhaustive vs bounded on fixed mechanical subset (100 seeds, stratified both scopes).
    # This tests algorithmic retention, not quality of subjective recommendation.
    samp=[t for s in ('active','archive') for t in [r for r in rows if r['scope']==s and r['cohort']=='root-balanced'][::10][:48]]
    compare=[]
    for t in samp:
        a=t['seed'];s=t['scope'];ref=[r['articleId'] for r in ranker.rank(a,s,version)]
        actual=t['results'];f1={pk(p[x]) for x in ref};f2={pk(p[x]) for x in actual};compare.append({'seed':a,'scope':s,'boundedCount':len(actual),'exhaustiveCount':len(ref),'familyOverlap':len(f1&f2),'sameTopFamily':bool(ref and actual and pk(p[ref[0]])==pk(p[actual[0]])),'exactArticleOverlap':len(set(ref)&set(actual))})
    # Runtime manifest + product-page ordinal shards. Production generation would emit all seed articles and supported scopes.
    # Each row keyed by exact ordinal (no family-level alias). Missing row is uncomputed, explicit [] is computed abstention.
    output=HERE/'shelf-shards';output.mkdir(exist_ok=True)
    shard_rows=defaultdict(dict)
    for t in rows:
        i=index.ord[t['seed']];key=f'{t["scope"]}:{i}'
        shard_rows[i//64][key]=[index.ord[x] for x in t['results']]
    for i,data in sorted(shard_rows.items()):writegz(output/f'shelf-{i}.json.gz',data)
    # Validate decoding exact IDs/representatives for every row, including paired variants.
    for t in rows:
        i=index.ord[t['seed']];s=t['scope'];back=readgz(output/f'shelf-{i//64}.json.gz')[f'{s}:{i}'];assert [ids[k] for k in back]==t['results']
    manifest={'schemaVersion':1,'ranker':version,'catalogArticles':len(p),'families':len({pk(x) for x in p.values()}),'activeArticles':sum(x.get('recentPurchaseCount',0)>0 for x in p.values()),'activeFamilies':len({pk(x) for x in p.values() if x.get('recentPurchaseCount',0)>0}),'idOrderSHA256':hashlib.sha256((SRC/'ids.json.gz').read_bytes()).hexdigest(),'shelfSize':64,'scope':'active + archive only','prototypeComputedRows':len(rows),'missingRow':'uncomputed; hide section','emptyRow':'computed abstention; hide section','lookup':'existing exact article ordinal; lookup scope:ordinal within shelf-(ordinal//64).json.gz'}
    writegz(output/'manifest.json.gz',manifest)
    def agg(rs):return {'rows':len(rs),'returned':sum(len(t['results']) for t in rs),'seedCoverage':sum(bool(t['results']) for t in rs)/len(rs),'candidateP50':quant([t['candidates'] for t in rs],.5),'candidateP95':quant([t['candidates'] for t in rs],.95),'maxCandidates':max(t['candidates'] for t in rs),'postingReadsMax':max(t['postingReads'] for t in rs),'msP50':quant([t['ms'] for t in rs],.5),'msP95':quant([t['ms'] for t in rs],.95)}
    stats={'manifest':manifest,'postingStats':counts,'featureSeconds':feature_sec,'postingsSeconds':postings_sec,'generationSeconds':elapsed,'errors':errors,'metrics':{s:agg(rr) for s,rr in [('overall',rows),('active',[t for t in rows if t['scope']=='active']),('archive',[t for t in rows if t['scope']=='archive'])]},'comparison':{'seeds':len(compare),'exhaustiveReturned':sum(t['exhaustiveCount'] for t in compare),'boundedReturned':sum(t['boundedCount'] for t in compare),'familyRecall':sum(t['familyOverlap'] for t in compare)/max(1,sum(t['exhaustiveCount'] for t in compare)),'exactArticleRecall':sum(t['exactArticleOverlap'] for t in compare)/max(1,sum(t['exhaustiveCount'] for t in compare)),'sameTopFamily':sum(t['sameTopFamily'] for t in compare)},'shardBytes':sum(f.stat().st_size for f in output.glob('shelf-*.gz')),'shardCount':len(shard_rows),'maxShardBytes':max(f.stat().st_size for f in output.glob('shelf-*.gz'))}
    (HERE/'results.json').write_text(json.dumps(stats,indent=2));(HERE/'rows.json').write_text(json.dumps(rows,indent=2));(HERE/'exhaustive-compare.json').write_text(json.dumps(compare,indent=2))
    print(json.dumps(stats,indent=2),flush=True)
if __name__=='__main__':main()
