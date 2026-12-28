"""Offline, deterministic similar-style research pilot; no behavioral or co-purchase labels."""
import argparse, csv, gzip, hashlib, json, math, re, time, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

STOP=set("a an the and or with in of for to at on from made has have is are as without not up down this that by it its into over under".split())
def normalize(s): return " ".join(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",s or "").encode("ascii","ignore").decode().lower()))
def tokens(s): return set(normalize(s).split())-STOP
def fkey(p): return p.get("productCode") or p["id"]
def load(index):
    out={}
    for path in sorted(index.glob("products-*.json.gz")):
        with gzip.open(path,"rt") as f:
            for p in json.load(f):
                assert p["id"] not in out
                out[p["id"]]=p
    return out
def valid_facets(p):
    raw=normalize(p.get("description","")+" "+p.get("name",""))
    return {(f["dimension"],f["value"]) for f in p.get("facets",[]) if normalize(f.get("evidence")) and re.search(r"(?<![a-z0-9])"+re.escape(normalize(f["evidence"]))+r"(?![a-z0-9])",raw)}
def known(s): return bool(s) and s.casefold() not in {"unknown","undefined","other","no type","no type name"}
def hashkey(s): return hashlib.sha256(("hm-sim-v1:"+s).encode()).hexdigest()
class Ranker:
    def __init__(self, products):
        self.p=products; self.byroot=defaultdict(list); self.bytype=defaultdict(list); self.features={}; self.df=Counter()
        for aid,p in sorted(products.items()):
            dept=p["department"]; path=p.get("path",[])
            if known(dept):
                if path: self.byroot[dept,path[0]].append(aid)
                if known(p["type"]): self.bytype[dept,p["type"]].append(aid)
            text=tokens(p.get("description","")); facets=valid_facets(p)
            self.features[aid]=(text,facets)
            self.df.update(text)
        self.idf={t:math.log((len(products)+1)/(n+1))+1 for t,n in self.df.items() if n>=3}
        self.norm={aid:math.sqrt(sum(self.idf.get(t,0)**2 for t in ft[0])) for aid,ft in self.features.items()}
    @staticmethod
    def depth(a,b):
        n=0
        for x,y in zip(a["path"],b["path"]):
            if x!=y: break
            n+=1
        return n
    def candidates(self,aid,scope):
        p=self.p[aid]; dept=p["department"]; path=p["path"]
        ids=set(self.byroot.get((dept,path[0]),())) if path else set()
        ids.update(self.bytype.get((dept,p["type"]),()))
        return [i for i in sorted(ids) if fkey(self.p[i])!=fkey(p) and (scope=="archive" or self.p[i].get("recentPurchaseCount",0)>0)]
    def score(self,aid,bid):
        a,b=self.p[aid],self.p[bid]; ta,fa=self.features[aid]; tb,fb=self.features[bid]; depth=self.depth(a,b); same_type=known(a["type"]) and a["type"]==b["type"]
        category=depth/max(1,len(a["path"]),len(b["path"]))
        overlap=fa&fb; ratio=len(overlap)/len(fa|fb) if fa|fb else 0
        cosine=sum(self.idf.get(t,0)**2 for t in sorted(ta&tb))/(self.norm[aid]*self.norm[bid]) if self.norm[aid] and self.norm[bid] else 0
        appearance=known(a["appearance"]) and a["appearance"]==b["appearance"]
        colour=known(a["colourFamily"]) and a["colourFamily"]==b["colourFamily"]
        # Conservative: no similarity purely by color, pattern or historical popularity.
        score=.30*same_type+.24*category+.25*cosine+.15*ratio+.04*appearance+.02*colour
        why={"sameType":same_type,"sharedPathDepth":depth,"sharedFacets":[list(x) for x in sorted(overlap)],"descriptionCosine":round(cosine,5),"sameAppearance":appearance,"sameColour":colour}
        return score,why
    def rank(self,aid,scope,method,k=12):
        p=self.p[aid]; choices={}
        for bid in self.candidates(aid,scope):
            b=self.p[bid]; fam=fkey(b)
            if method=="hybrid":
                score,why=self.score(aid,bid)
                if not why["sameType"] and (why["sharedPathDepth"]<2 or score<.32): continue
                rank=(-score,-int(bool(b.get("image"))),-b.get("recentPurchaseCount",0),bid)
            else:
                depth=self.depth(p,b)
                if not depth and not (known(p["type"]) and p["type"]==b["type"]): continue
                score=depth
                why={"sharedPathDepth":depth}
                rank=(-depth,-b.get("recentPurchaseCount",0),-int(bool(b.get("image"))),bid)
            if fam not in choices or choices[fam][0]>rank:
                choices[fam]=(rank,{"articleId":bid,"family":fam,"score":round(score,5),"reasons":why})
        return [row for _,row in sorted(choices.values(),key=lambda x:x[0])[:k]]

def seeds(products):
    # Frozen stratification: both scopes, each root round-robin; sparse/unassigned included.
    used=set(); result=[]
    for scope in ["active","archive"]:
        strata=defaultdict(list)
        for aid,p in products.items():
            recent=p.get("recentPurchaseCount",0)>0
            if recent!=(scope=="active"): continue
            root=p["path"][0] if p["path"] else "__uncategorized"
            strata[root].append(aid)
        for ids in strata.values(): ids.sort(key=lambda i:hashkey(scope+":"+i))
        roots=sorted(strata)
        n=0
        while n<50:
            for root in roots:
                if n>=50: break
                while strata[root] and fkey(products[strata[root][0]]) in used: strata[root].pop(0)
                if not strata[root]: continue
                i=strata[root].pop(0); p=products[i]; used.add(fkey(p)); n+=1
                result.append({"seed":i,"family":fkey(p),"scope":scope,"root":root,"department":p["department"]})
    assert len(result)==100
    return result

def source_rows(path):
    with path.open(encoding="utf-8") as f:
        return {r["article_id"]:{k:r[k] for k in ["product_type_name","section_name","garment_group_name","index_group_name","graphical_appearance_name"]} for r in csv.DictReader(f)}
def proxy(a,b):
    # Section and garment group held out from ranker; type is NOT independent of hybrid score.
    source_type=a["product_type_name"]==b["product_type_name"]
    section=a["section_name"]==b["section_name"]; garment=a["garment_group_name"]==b["garment_group_name"]
    return {"type":source_type,"section":section,"garment":garment,"heldoutBoth":section and garment,"heldoutEither":section or garment,"strong":source_type and section and garment}
def quantile(xs,p): return sorted(xs)[int((len(xs)-1)*p)]
def write(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--index",type=Path,required=True);parser.add_argument("--source",type=Path,required=True);parser.add_argument("--out",type=Path,default=Path(__file__).parent);args=parser.parse_args()
    products=load(args.index); assert len(products)==105542
    t=time.perf_counter(); rank=Ranker(products); setup=time.perf_counter()-t
    seed_path=args.out/"seeds.json"
    if seed_path.exists(): tasks=json.loads(seed_path.read_text())
    else:
        tasks=seeds(products); write(seed_path,tasks)
    assert len(tasks)==100 and len({x["family"] for x in tasks})==100
    src=source_rows(args.source); assert set(products)==set(src)
    metrics={}; details=[]; violations=[]
    for method in ["category_popularity","hybrid"]:
        rows=[]
        for task in tasks:
            aid=task["seed"]; scope=task["scope"]; start=time.perf_counter(); recs=rank.rank(aid,scope,method); elapsed=(time.perf_counter()-start)*1000
            ids=[r["articleId"] for r in recs]; families=[r["family"] for r in recs]
            if len(set(families))!=len(families) or task["family"] in families or any(products[i]["department"]!=products[aid]["department"] for i in ids) or (scope=="active" and any(products[i].get("recentPurchaseCount",0)<=0 for i in ids)):
                violations.append({"task":task,"method":method})
            judged=[proxy(src[aid],src[i]) for i in ids]; totals={key:sum(x[key] for x in judged) for key in ["type","section","garment","heldoutBoth","heldoutEither","strong"]}
            row={**task,"method":method,"candidateArticles":len(rank.candidates(aid,scope)),"returned":len(ids),"elapsedMs":round(elapsed,3),"proxyCounts":totals,"recommendations":recs}
            rows.append(row);details.append(row)
        def aggregate(rs):
            total=sum(x["returned"] for x in rs)
            return {"seeds":len(rs),"returned":total,"slotFill":total/(12*len(rs)),"empty":sum(x["returned"]==0 for x in rs),"proxyPrecisionReturned":{k:sum(x["proxyCounts"][k] for x in rs)/max(1,total) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"proxyPerRequestedSlot":{k:sum(x["proxyCounts"][k] for x in rs)/(12*len(rs)) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"msP50":quantile([x["elapsedMs"] for x in rs],.5),"msP95":quantile([x["elapsedMs"] for x in rs],.95),"maxCandidates":max(x["candidateArticles"] for x in rs)}
        metrics[method]={"overall":aggregate(rows),"active":aggregate([r for r in rows if r["scope"]=="active"]),"archive":aggregate([r for r in rows if r["scope"]=="archive"]),"byRoot":{root:aggregate([r for r in rows if r["root"]==root]) for root in sorted(set(x["root"] for x in rows))}}
    report={"products":len(products),"distinctFamilies":len({fkey(p) for p in products.values()}),"indexSeconds":setup,"sourceSHA256":hashlib.sha256(args.source.read_bytes()).hexdigest(),"seedSHA256":hashlib.sha256(seed_path.read_bytes()).hexdigest(),"violations":violations,"metrics":metrics}
    write(args.out/"results.json",report);write(args.out/"recommendations.json",details)
    print(json.dumps({k:v for k,v in report.items() if k!="metrics"},indent=2));print(json.dumps({m:v["overall"] for m,v in metrics.items()},indent=2))
if __name__=="__main__": main()
