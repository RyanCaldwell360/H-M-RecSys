"""Selective hard incompatibility gates plus evidence-sensitive soft penalties.
All rules specified before the disjoint V3 holdout is evaluated.
"""
import sys,time,json,hashlib
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"similarity-pilot-v2"))
from v2 import V2,PAT,PATH_GATED,VAGUE
from pilot import Ranker,load,source_rows,proxy,fkey,known,quantile,write

class V3(V2):
    def gate(self,aid,bid,why,score):
        a,b=self.p[aid],self.p[bid];ar,af,ad,aa,at=self.functional[aid];br,bf,bd,ba,bt=self.functional[bid]
        cos=why["descriptionCosine"];depth=why["sharedPathDepth"];same=why["sameType"];facets=len(why["sharedFacets"]);penalty=0
        # Known function disagreement, not absent function label, is an incompatibility.
        if af and bf and af!=bf:return None,"function-conflict"
        is_tech=ar=="fresh_tech_accessories" or br=="fresh_tech_accessories" or (af and af[0]=="fresh_tech_accessories") or (bf and bf[0]=="fresh_tech_accessories")
        if is_tech:
            if not af or not bf or af!=bf:return None,"tech-function-unconfirmed"
            if af[1] in {"charge_cable","phone_case","tablet_case","screen_protector"} and (aa or ba or not ad or not bd or not ad<=bd):
                return None,"device-compatibility-unconfirmed"
        # Specific garment configuration conflicts are explicit learned categories.
        if ar in PATH_GATED or br in PATH_GATED:
            if ar!=br or (len(a["path"])>=2 and len(b["path"])>=2 and depth<2):return None,"category-function-conflict"
            if depth<2:penalty+=.08
        if ar=="fresh_sleepwear":
            if ("upper-light" in at and "upper-long" in bt) or ("upper-long" in at and "upper-light" in bt): return None,"sleepwear-coverage-conflict"
            if ("lower-short" in at and ({"lower-long","lower-footed"}&bt)) or ("lower-short" in bt and ({"lower-long","lower-footed"}&at)):return None,"sleepwear-coverage-conflict"
        if ar=="fresh_jackets_coats" or a["type"]=="Outdoor overall":
            if ({"insulated-down","weather-protective"}&at)-bt:penalty+=.16
        affirmative_function=bool(af and af==bf)
        broad=bool(ar in PAT or br in PAT or af or bf or a["type"] in VAGUE or b["type"] in VAGUE)
        if broad and not affirmative_function:
            # Explicit object regex vocabulary is incomplete: let strong independent text evidence
            # support a candidate, but not vague type alone or mere shared color/department.
            if cos<.22 and facets<2:return None,"weak-broad-evidence"
            penalty+=.05 if af or bf else .03
        if ar and br and ar!=br and not affirmative_function and cos<.45:return None,"root-conflict"
        if not same and not affirmative_function and (depth<2 or cos<.36):return None,"type-conflict-or-weak-evidence"
        if same and not broad and cos<.08 and depth<2 and not facets:return None,"weak-same-type-evidence"
        # Strong actual shared object function earns modest boost, beyond textual coincidence.
        revised=score-penalty+(.06 if affirmative_function else 0)
        if revised<(.29 if same else .34):return None,"low-score"
        return revised,"accepted"
    def rank(self,aid,scope,method="v3",k=12):
        if method=="v2":return super().rank(aid,scope,method,k)
        if method!="v3":return Ranker.rank(self,aid,scope,method,k)
        choices={}
        for bid in self.candidates(aid,scope):
            b=self.p[bid];score,why=self.score(aid,bid);revised,decision=self.gate(aid,bid,why,score)
            if revised is None:continue
            rank=(-revised,-int(bool(b.get("image"))),-b.get("recentPurchaseCount",0),bid);fam=fkey(b)
            why["sharedFunction"]=self.functional[aid][1] if self.functional[aid][1]==self.functional[bid][1] else None
            if fam not in choices or choices[fam][0]>rank:choices[fam]=(rank,{"articleId":bid,"family":fam,"score":round(revised,5),"reasons":why})
        return [row for _,row in sorted(choices.values(),key=lambda x:x[0])[:k]]

def main():
    here=Path(__file__).parent;products=load(Path(sys.argv[1]));src=source_rows(Path(sys.argv[2]));assert len(products)==105542 and set(products)==set(src)
    seeds=json.loads((here/"holdout.json").read_text())
    assert hashlib.sha256((here/"holdout.json").read_bytes()).hexdigest()=="f1b79ea50f34ed92125ad70ae00f74b317c7b880f32ad82fe3b0bd1f6e860cf7"
    index=V3(products);rows=[];violations=[]
    previous=json.loads((here.parent/"similarity-pilot-v2/recommendations.json").read_text())
    previous_groups={}
    for row in previous:previous_groups.setdefault(row["seed"],{})[row["method"]]=row
    # Mechanical gate attribution uses V2 development cohort, not V3 holdout.
    removing=[]
    for aid,g in previous_groups.items():
        if not g["hybrid"]["returned"] or g["v2"]["returned"]:continue
        recs=g["hybrid"]["recommendations"]; before=[]
        for r in recs:
            bid=r["articleId"];s,w=index.score(aid,bid)
            v2=index.compatible(aid,bid,w,s) and s>=.35
            r3,reason=index.gate(aid,bid,w,s)
            before.append({"id":bid,"v2Allowed":v2,"v3Allowed":r3 is not None,"v3Gate":reason})
        removing.append({"seed":aid,"scope":g["hybrid"]["scope"],"root":g["hybrid"]["root"],"v1Top12":before})
    write(here/"v2-abstention-mechanical-audit.json",removing)
    for method in ["category_popularity","hybrid","v2","v3"]:
        for task in seeds:
            a=task["seed"]; scope=task["scope"];begin=time.perf_counter();recs=index.rank(a,scope,method);elapsed=(time.perf_counter()-begin)*1000
            ids=[r["articleId"] for r in recs];families=[r["family"] for r in recs]
            if task["family"] in families or len(families)!=len(set(families)) or any(products[i]["department"]!=products[a]["department"] for i in ids) or (scope=="active" and any(products[i].get("recentPurchaseCount",0)<=0 for i in ids)):violations.append({"task":task,"method":method})
            if method=="v3" and any(index.gate(a,r["articleId"],index.score(a,r["articleId"])[1],index.score(a,r["articleId"])[0])[0] is None for r in recs):violations.append({"task":task,"method":method,"fault":"gate"})
            judged=[proxy(src[a],src[i]) for i in ids];totals={key:sum(x[key] for x in judged) for key in ["type","section","garment","heldoutBoth","heldoutEither","strong"]}
            rows.append({**task,"method":method,"returned":len(ids),"elapsedMs":elapsed,"proxyCounts":totals,"recommendations":recs})
    def aggregate(rs):
        n=len(rs);returned=sum(r["returned"] for r in rs)
        return {"seeds":n,"returned":returned,"slotFill":returned/(12*n),"seedCoverage":sum(r["returned"]>0 for r in rs)/n,"medianReturned":quantile([r["returned"] for r in rs],.5),"proxyPrecisionReturned":{k:sum(r["proxyCounts"][k] for r in rs)/max(1,returned) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"proxyPerRequestedSlot":{k:sum(r["proxyCounts"][k] for r in rs)/(12*n) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"msP50":quantile([r["elapsedMs"] for r in rs],.5),"msP95":quantile([r["elapsedMs"] for r in rs],.95)}
    metrics={}
    for method in ["category_popularity","hybrid","v2","v3"]:
        rs=[r for r in rows if r["method"]==method]
        metrics[method]={"overall":aggregate(rs),**{s:aggregate([r for r in rs if r["scope"]==s]) for s in ["active","archive"]},**{s:aggregate([r for r in rs if r["cohort"]==s]) for s in ["function-challenge","root-balanced"]}}
    write(here/"results.json",{"violations":violations,"metrics":metrics});write(here/"recommendations.json",rows)
    print(json.dumps({m:{"overall":v["overall"],"active":v["active"],"challenge":v["function-challenge"]} for m,v in metrics.items()},indent=2))
if __name__=="__main__":main()
