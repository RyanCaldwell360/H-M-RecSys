"""V5 explicitly scoped ordinary-apparel retrieval, offline only.

Specialist roots and unsupported source identity abstain in this release candidate.
Same-department/category/type, explicit size/use conflict guards, no forced shelf.
"""
import sys,re,time,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"similarity-pilot-v4"))
from v4 import V4,specialist_guard,traits,load,source_rows,proxy,fkey,quantile,write
from v3 import V3
from pilot import normalize
ROOT_TYPES={
 "fresh_tops":{"Sweater","T-shirt","Blouse","Top","Shirt","Vest top","Hoodie","Cardigan","Polo shirt"},
 "fresh_bottoms":{"Trousers","Shorts","Skirt","Leggings/Tights"},
 "fresh_dresses_one_pieces":{"Dress","Jumpsuit/Playsuit","Bodysuit","Dungarees"},
 "fresh_jackets_coats":{"Jacket","Blazer","Coat","Outdoor Waistcoat","Tailored Waistcoat"},
 "fresh_shoes":{"Sneakers","Boots","Sandals","Ballerinas","Heeled sandals","Pumps","Flat shoe","Wedge","Bootie","Heels","Flat shoes","Moccasins"},
}
NOUNS={
 "Sweater":r"\b(?:sweater|jumper|pullover|knitted top|knit top|sweatshirt)s?\b",
 "T-shirt":r"\b(?:t shirt|tee shirt|tee)s?\b",
 "Blouse":r"\bblouses?\b","Top":r"\b(?:top|shirt|blouse)s?\b","Shirt":r"\bshirts?\b",
 "Vest top":r"\b(?:vest top|tank top|camisole|cami|top)s?\b",
 "Hoodie":r"\b(?:hoodie|hooded top|hooded sweatshirt|hooded jacket)s?\b",
 "Cardigan":r"\bcardigans?\b","Polo shirt":r"\b(?:polo shirt|polo top|polo t shirt)s?\b",
 "Trousers":r"\b(?:trousers|pants|jeans|chinos|joggers|slacks|leggings|culottes)\b",
 "Shorts":r"\bshorts\b","Skirt":r"\bskirts?\b","Leggings/Tights":r"\b(?:leggings|tights)\b",
 "Dress":r"\bdresses?\b|\bdress\b","Jumpsuit/Playsuit":r"\b(?:jumpsuit|playsuit|romper)s?\b",
 "Bodysuit":r"\b(?:bodysuit|body)s?\b","Dungarees":r"\bdungarees\b",
 "Jacket":r"\bjackets?\b","Blazer":r"\bblazers?\b|\bjacket\b","Coat":r"\bcoats?\b",
 "Outdoor Waistcoat":r"\b(?:waistcoat|gilet|vest)s?\b","Tailored Waistcoat":r"\b(?:waistcoat|vest)s?\b",
 "Sneakers":r"\b(?:trainers|sneakers|hi tops|high tops)\b","Boots":r"\bboots?\b","Bootie":r"\bboots?\b|\bbooties\b",
 "Sandals":r"\bsandals?\b","Heeled sandals":r"\bsandals?\b","Wedge":r"\b(?:wedge|wedge heel|wedge sandal)s?\b",
 "Ballerinas":r"\b(?:ballerinas|ballet flats|ballet pumps)\b","Pumps":r"\b(?:pumps|court shoes)\b",
 "Heels":r"\b(?:heels|court shoes|pumps)\b","Flat shoe":r"\b(?:flat shoes|flats|loafers|mules|lace up shoes)\b",
 "Flat shoes":r"\b(?:flat shoes|flats|loafers|mules|lace up shoes)\b","Moccasins":r"\b(?:moccasins|loafers)\b",
}
NOUNS={k:re.compile(v) for k,v in NOUNS.items()}
EXCLUDED_BRANCHES={"fresh_tops_sports_tops","fresh_jackets_coats_technical_jackets","fresh_shoes_dance_shoes","fresh_shoes_water_shoes","fresh_shoes_soft_sole_shoes","fresh_shoes_slippers"}
SPECIAL_USE=re.compile(r"\b(?:fancy dress|costume|costumes|dress up|dancewear|dance dress|ballet leotard|swimwear|swimsuit|bikini|swim shorts|ski jacket|ski trousers|ski pants|snow suit|snowsuit|cycling shorts|cycling jersey|riding boots|safety shoes|safety boots|steel toe|football boots|cleats|sport top|sports top|sports bra|sports tights|shaping tights|compression tights|compression socks|nursing bra|nursing top|maternity|nursing dress|pregnancy|pregnant|for (?:a )?(?:dog|pet)|dog jumper|dog coat|dog costume|orthopaedic|orthopedic|water shoes|pool shoes|thermal underwear|pyjamas|pajamas|nightshirt|sleep bag)\b")
SPECIAL_SIZE=re.compile(r"(?:^\s*\+\s*|\b(?:div|hm|h&m|plus)\s*\+|\bplus[ -]?size\b|\bmama\b|\bmaternity\b|\bbig[ -]and[ -]tall\b|\bpetite collection\b)",re.I)
SIZE_PATTERN=re.compile(r"\bsize(?:s| range)?\s*[: ]*([0-9]{1,3}(?:\s*[-–/],?\s*[0-9]{1,3})?|(?:xxs|xs|s|m|l|xl|xxl|xxxl)(?:\s*[-–/]\s*(?:xxs|xs|s|m|l|xl|xxl|xxxl))?)\b",re.I)
HEEL_PATTERN=re.compile(r"\bheel(?: height)?\s*(?:approx\.?\s*)?([0-9]+(?:[.,][0-9]+)?)\s*cm\b",re.I)

def eligibility(p):
    path=p.get("path",[])
    if len(path)<2 or path[0] not in ROOT_TYPES:return "outside-ordinary-fashion-scope"
    if any(x in EXCLUDED_BRANCHES for x in path):return "specialist-branch"
    typ=p.get("type")
    if typ not in ROOT_TYPES[path[0]]:return "source-type-not-affirmatively-eligible"
    desc=p.get("description","");name=p.get("name","")
    if SPECIAL_SIZE.search(name+" "+desc):return "explicit-special-sizing"
    if SPECIAL_USE.search(normalize(name+" "+desc)):return "specialist-use"
    t=traits(p)
    if t["costume"] or t["dance"] or t["toy"] or t["bag"]:return "specialist-function"
    # Require source product noun in first sentence rather than incidental mention elsewhere.
    first=normalize(re.split(r"[.!?]",desc,1)[0])
    if not first or not NOUNS[typ].search(first):return "missing-primary-identity-evidence"
    return None

def physical(p):
    desc=p.get("description","")
    sizes={normalize(x) for x in SIZE_PATTERN.findall(desc)}
    heel=HEEL_PATTERN.search(desc)
    return {"size":sizes,"heel":float(heel.group(1).replace(",",".")) if heel else None}

class V5(V4):
    def __init__(self,p):
        super().__init__(p)
        self.ineligible={i:eligibility(x) for i,x in p.items()}
        self.physical={i:physical(x) for i,x in p.items() if self.ineligible[i] is None}
        self.efacets={}
        for i,(_,facets) in self.features.items():
            if self.ineligible[i] is not None:continue
            d=defaultdict(set)
            for dim,val in facets:d[dim].add(val)
            self.efacets[i]=d
    def eligible(self,aid):return aid in self.ineligible and self.ineligible[aid] is None
    def pair_gate(self,aid,bid,why=None):
        if not self.eligible(aid) or not self.eligible(bid):return "outside-eligible-scope"
        a,b=self.p[aid],self.p[bid]
        if a["department"]!=b["department"] or a["path"][:2]!=b["path"][:2] or a["type"]!=b["type"]:return "exact-category-type-conflict"
        if fkey(a)==fkey(b):return "same-family"
        if specialist_guard(self.special[aid],self.special[bid]):return "specialist-conflict"
        pa,pb=self.physical[aid],self.physical[bid]
        # Explicit ranges/sizes may matter; never claim fit. Unknown vs stated range abstains.
        if (pa["size"] or pb["size"]) and pa["size"]!=pb["size"]:return "size-range-not-corroborated"
        if a["path"][0]=="fresh_shoes" and (pa["heel"] is not None or pb["heel"] is not None):
            if pa["heel"] is None or pb["heel"] is None:return "heel-height-not-corroborated"
            if abs(pa["heel"]-pb["heel"])>2.5:return "heel-height-conflict"
        fa,fb=self.efacets[aid],self.efacets[bid]
        # Known mutually distinct garment construction/coverage, not unknown attribute treated as match.
        for dim in ["sleeve_length","rise","leg_shape","hem_length"]:
            if fa[dim] and fb[dim] and not fa[dim]&fb[dim]:return "explicit-"+dim+"-conflict"
        if a["path"][0]=="fresh_jackets_coats":
            aa=self.functional[aid][4]&{"insulated-down","weather-protective"};bb=self.functional[bid][4]&{"insulated-down","weather-protective"}
            if aa!=bb:return "weather-thermal-evidence-conflict"
            technical={"waterproof","water_repellent","windproof","thermal"}
            if fa["performance"]&technical!=fb["performance"]&technical:return "weather-performance-evidence-conflict"
        return None
    def rank(self,aid,scope,method="v5",k=12):
        if method=="v4":return super().rank(aid,scope,"v4",k)
        if not self.eligible(aid):return []
        choices={}
        # Adapter may bound this candidate hook, every candidate still passes the same hard gates.
        for bid in self.candidates(aid,scope):
            if self.p[bid].get("recentPurchaseCount",0)<=0 and scope=="active":continue
            if self.pair_gate(aid,bid):continue
            score,why=self.score(aid,bid);revised,_=V3.gate(self,aid,bid,why,score)
            if revised is None:continue
            # Enough affirmative shared description or literal facets; category alone is not a claim of fit.
            if why["descriptionCosine"]<.12 and not why["sharedFacets"]:continue
            if revised<.32:continue
            b=self.p[bid];fam=fkey(b);rank=(-revised,-int(bool(b.get("image"))),-b.get("recentPurchaseCount",0),bid)
            if fam not in choices or choices[fam][0]>rank:
                choices[fam]=(rank,{"articleId":bid,"family":fam,"score":round(revised,5),"reasons":why})
        return [row for _,row in sorted(choices.values(),key=lambda x:x[0])[:k]]

def main():
    p=load(Path(sys.argv[1]));src=source_rows(Path(sys.argv[2]));assert len(p)==105542 and set(p)==set(src)
    seeds=json.loads((HERE/"holdout.json").read_text())
    assert hashlib.sha256((HERE/"holdout.json").read_bytes()).hexdigest()=="ec4893cf07425a94792f22fbefe7d9b1e7f4e75148944c986af35781b783138e"
    idx=V5(p);rows=[];faults=[]
    print("eligible articles",sum(idx.eligible(i) for i in p),"of",len(p),flush=True)
    eligible_counts={"articles":sum(idx.eligible(i) for i in p),"families":len({fkey(x) for i,x in p.items() if idx.eligible(i)}),"recentArticles":sum(idx.eligible(i) and x.get("recentPurchaseCount",0)>0 for i,x in p.items()),"recentFamilies":len({fkey(x) for i,x in p.items() if idx.eligible(i) and x.get("recentPurchaseCount",0)>0}),"ineligibilityReasons":dict(Counter(x for x in idx.ineligible.values() if x))}
    for method in ["v4","v5"]:
      for task in seeds:
        a=task["seed"];scope=task["scope"];begin=time.perf_counter();recs=idx.rank(a,scope,method);elapsed=(time.perf_counter()-begin)*1000
        ids=[r["articleId"] for r in recs];families=[r["family"] for r in recs]
        if task["family"] in families or len(families)!=len(set(families)) or any(p[i]["department"]!=p[a]["department"] for i in ids) or (scope=="active" and any(p[i].get("recentPurchaseCount",0)<=0 for i in ids)):faults.append({"task":task,"method":method})
        if any(p[i].get("image") and not p[i]["image"].endswith("/"+i+".webp") for i in ids):faults.append({"task":task,"method":method,"fault":"photo path"})
        flags=Counter(idx.pair_gate(a,i) for i in ids);flags.pop(None,None)
        if method=="v5" and flags:faults.append({"task":task,"method":method,"flags":dict(flags)})
        if method=="v5" and task["cohort"]=="specialist-negative" and ids:faults.append({"task":task,"method":method,"fault":"specialist shelf present"})
        judged=[proxy(src[a],src[i]) for i in ids];totals={k:sum(x[k] for x in judged) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]}
        rows.append({**task,"method":method,"seedEligible":idx.eligible(a),"seedExclusion":idx.ineligible[a],"returned":len(ids),"elapsedMs":elapsed,"proxyCounts":totals,"v5GateFlags":dict(flags),"recommendations":recs})
      print(method,"complete",flush=True)
    def aggregate(rs):
        n=len(rs);returned=sum(r["returned"] for r in rs);viol=Counter()
        for r in rs:viol.update(r["v5GateFlags"])
        return {"seeds":n,"returned":returned,"slotFill":returned/(12*n),"seedCoverage":sum(r["returned"]>0 for r in rs)/n,"medianReturned":quantile([r["returned"] for r in rs],.5),"v5GateFlags":dict(viol),"proxyPrecisionReturned":{k:sum(r["proxyCounts"][k] for r in rs)/max(1,returned) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"proxyPerRequestedSlot":{k:sum(r["proxyCounts"][k] for r in rs)/(12*n) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"msP50":quantile([r["elapsedMs"] for r in rs],.5),"msP95":quantile([r["elapsedMs"] for r in rs],.95)}
    metrics={}
    for method in ["v4","v5"]:
        rs=[r for r in rows if r["method"]==method]
        metrics[method]={"overall":aggregate(rs),**{s:aggregate([r for r in rs if r["scope"]==s]) for s in ["active","archive"]},**{s:aggregate([r for r in rs if r["cohort"]==s]) for s in ["ordinary-apparel","specialist-negative"]},
          "ordinary-active":aggregate([r for r in rs if r["cohort"]=="ordinary-apparel" and r["scope"]=="active"]),
          "ordinary-archive":aggregate([r for r in rs if r["cohort"]=="ordinary-apparel" and r["scope"]=="archive"]),
          "eligible-seeds":aggregate([r for r in rs if r["seedEligible"]])}
    write(HERE/"results.json",{"eligibility":eligible_counts,"violations":faults,"metrics":metrics});write(HERE/"recommendations.json",rows)
    print(json.dumps({"eligibility":eligible_counts,"violations":faults,"metrics":metrics},indent=2))
if __name__=="__main__":main()
