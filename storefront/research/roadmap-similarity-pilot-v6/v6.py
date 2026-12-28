"""V6 ordinary fashion: explicit thermal/weather function across garment+footwear,
and narrowly expand conventional, identity-confirming noun synonyms. No live edits.
"""
import sys,re,time,json,hashlib,gc
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"similarity-pilot-v5"))
from v5 import V5,eligibility,physical,ROOT_TYPES,NOUNS
from v4 import traits
from pilot import normalize,load,source_rows,proxy,fkey,quantile,write
# General shop terms, not product IDs. A primary explicit conventional synonym
# can rescue missing-identity abstention; incompatible raw source classes still abstain.
EXTRA_NOUNS={
 "Trousers":re.compile(r"\b(?:treggings|jeggings)\b"),
 "Leggings/Tights":re.compile(r"\b(?:treggings|jeggings)\b"),
 "Jacket":re.compile(r"\b(?:parka|anorak|shacket|bomber|windbreaker|puffer)s?\b"),
 "Coat":re.compile(r"\b(?:trenchcoat|trench coat|overcoat|duffle coat|duffel coat|pea coat)s?\b"),
 "Sneakers":re.compile(r"\b(?:hi tops|high tops|low tops)\b"),
 "Jumpsuit/Playsuit":re.compile(r"\b(?:one piece jumpsuit|one piece playsuit|romper suit)s?\b"),
}
WARM=re.compile(r"\b(?:warm[ -]lined|warm lining|warm linings|warmly lined|winter lining|winter linings|thermal lining|thermal linings|thermal insulation|insulated lining|insulated linings|warm padding|down[ -]filled|down[ -]padded|down padding|down insulation|insulated(?: jacket| coat| boots| shoes| garment))\b|\b(?:faux fur|fake fur|fleece|pile|wool|shearling|fur|quilted|thermal|padded)[ -](?:lined|lining|linings)\b|\b(?:lined with|lining in|linings in) (?:soft )?(?:faux fur|fake fur|fleece|pile|wool|shearling|fur)\b",re.I)
EXTRA_SIZE=re.compile(r"\b(?:for best fit over (?:the )?tummy|for best fit over (?:a )?growing belly|designed for pregnancy|designed for pregnant|maternity wear|nursing access|nursing pads)\b",re.I)
WEATHER_PATTERNS={
 "waterproof":re.compile(r"\bwater[ -]?proof\b",re.I),
 "water_repellent":re.compile(r"\bwater[ -]repellent\b|\bwater[ -]resistant\b",re.I),
 "windproof":re.compile(r"\bwind[ -]?proof\b",re.I)
}
def eligibility_v6(p):
    reason=eligibility(p)
    if EXTRA_SIZE.search(p.get("description","")):return "explicit-special-sizing"
    if reason!="missing-primary-identity-evidence":return reason
    rx=EXTRA_NOUNS.get(p["type"]);first=normalize(re.split(r"[.!?]",p.get("description",""),1)[0])
    if rx and rx.search(first):return None
    return reason
def thermal_weather(p):
    txt=p.get("description","")
    # Require explicit evidence of warm lining/insulating function; general lining or
    # padded collar is not evidence of thermal equivalence.
    warm=bool(WARM.search(txt))
    weather=set()
    for label,rx in WEATHER_PATTERNS.items():
        for match in rx.finditer(txt):
            if re.search(r"\b(?:not|non|without)\b",txt[max(0,match.start()-15):match.start()],re.I):continue
            weather.add(label);break
    return warm,frozenset(weather)

class V6(V5):
    def __init__(self,p):
        super().__init__(p)
        self.ineligible={i:eligibility_v6(x) for i,x in p.items()}
        self.physical={}
        self.efacets={}
        self.thermal={}
        for i,(_,facets) in self.features.items():
            if not self.eligible(i):continue
            self.physical[i]=physical(p[i]);self.thermal[i]=thermal_weather(p[i])
            d=defaultdict(set)
            for dim,val in facets:d[dim].add(val)
            self.efacets[i]=d
    def pair_gate(self,a,b,why=None):
        reason=super().pair_gate(a,b,why)
        if reason:return reason
        ta,tb=self.thermal[a],self.thermal[b]
        if ta[0]!=tb[0]:return "explicit-warm-lining-function-conflict"
        if ta[1]!=tb[1]:return "explicit-weather-function-conflict"
        return None

def target_tests(p):
    def shoe(desc):return {"description":desc}
    examples=[
       ("warm-lined suede vs canvas lining","Warm-lined hi-tops in suede. Faux fur linings.","Hi-top trainers in canvas with canvas linings.",False),
       ("warm-lined vs faux fur lining","Warm-lined hi-tops in suede.","Hi-top trainers in suede. Faux fur linings and insoles.",True),
       ("ordinary lining vs warm lining","Fabric lining and rubber sole.","Fleece-lined boot with rubber sole.",False),
       ("padded collar not thermal","Padded collar and cotton lining.","Fabric linings and insoles.",True),
       ("coat down vs ordinary lining","Down-filled coat.","Coat with polyester lining.",False),
       ("waterproof vs water repellent","Waterproof boots.","Water-repellent boots.",False),
       ("waterproof same","Waterproof boots.","Water-proof hiking boots.",True),
    ]
    rows=[]
    for label,a,b,want in examples:
        got=thermal_weather(shoe(a))==thermal_weather(shoe(b));rows.append({"test":label,"expectedCompatible":want,"actualCompatible":got,"pass":got==want})
    # Known development-only case, selected from locked V5 audit.
    packet=json.loads((HERE.parent/"similarity-pilot-v5/blind-review-packet.json").read_text())
    known_case=next(x for x in packet if x["case"]=="v5case-19")
    a=p[known_case["seed"]["id"]]
    for b in known_case["A"]:
        b=p[b["id"]];same=thermal_weather(a)==thermal_weather(b)
        # Literal thermal support only, no image or suitability claim.
        rows.append({"test":"locked prior footwear function development example","seed":a["id"],"candidate":b["id"],"thermalSignatureMatch":same})
    return rows

def main():
    p=load(Path(sys.argv[1]));src=source_rows(Path(sys.argv[2]));assert len(p)==105542 and set(p)==set(src)
    seeds=json.loads((HERE/"holdout.json").read_text())
    assert hashlib.sha256((HERE/"holdout.json").read_bytes()).hexdigest()=="b8ed01a684b78a7cbb181f50336ce573c256af3b1761397ecf2ac51afc4fa875"
    tests=target_tests(p);assert all(x.get("pass",True) for x in tests);write(HERE/"targeted-regression.json",tests)
    rows=[];faults=[];eligible={}
    for method,cls in [("v5",V5),("v6",V6)]:
      idx=cls(p)
      eligible[method]={"articles":sum(idx.eligible(i) for i in p),"families":len({fkey(x) for i,x in p.items() if idx.eligible(i)}),"recentArticles":sum(idx.eligible(i) and x.get("recentPurchaseCount",0)>0 for i,x in p.items()),"recentFamilies":len({fkey(x) for i,x in p.items() if idx.eligible(i) and x.get("recentPurchaseCount",0)>0}),"ineligibilityReasons":dict(Counter(x for x in idx.ineligible.values() if x))}
      for task in seeds:
        a=task["seed"];scope=task["scope"];begin=time.perf_counter();recs=idx.rank(a,scope,method);elapsed=(time.perf_counter()-begin)*1000
        ids=[r["articleId"] for r in recs];families=[r["family"] for r in recs]
        if task["family"] in families or len(families)!=len(set(families)) or any(p[i]["department"]!=p[a]["department"] for i in ids) or (scope=="active" and any(p[i].get("recentPurchaseCount",0)<=0 for i in ids)):faults.append({"task":task,"method":method})
        if any(p[i].get("image") and not(p[i]["image"].endswith("/"+i+".webp") or p[i]["image"]=="/products/"+i+".jpg") for i in ids):faults.append({"task":task,"method":method,"fault":"photo path"})
        if any(idx.pair_gate(a,i) for i in ids):faults.append({"task":task,"method":method,"fault":"pair gate"})
        mismatch=Counter()
        for i in ids:
            ta,tb=thermal_weather(p[a]),thermal_weather(p[i])
            if ta[0]!=tb[0]:mismatch["explicit-warm-lining-function-conflict"]+=1
            if ta[1]!=tb[1]:mismatch["explicit-weather-function-conflict"]+=1
        if method=="v6" and mismatch:faults.append({"task":task,"method":method,"fault":"thermal/weather"})
        judged=[proxy(src[a],src[i]) for i in ids];totals={k:sum(x[k] for x in judged) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]}
        rows.append({**task,"method":method,"seedEligible":idx.eligible(a),"seedExclusion":idx.ineligible[a],"returned":len(ids),"elapsedMs":elapsed,"proxyCounts":totals,"thermalWeatherFlags":dict(mismatch),"recommendations":recs})
      print(method,"complete",flush=True);del idx;gc.collect()
    def aggregate(rs):
        n=len(rs);returned=sum(r["returned"] for r in rs);viol=Counter()
        for r in rs:viol.update(r["thermalWeatherFlags"])
        return {"seeds":n,"eligible":sum(r["seedEligible"] for r in rs),"returned":returned,"slotFill":returned/(12*n),"seedCoverage":sum(r["returned"]>0 for r in rs)/n,"medianReturned":quantile([r["returned"] for r in rs],.5),"thermalWeatherFlags":dict(viol),"proxyPrecisionReturned":{k:sum(r["proxyCounts"][k] for r in rs)/max(1,returned) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"proxyPerRequestedSlot":{k:sum(r["proxyCounts"][k] for r in rs)/(12*n) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"msP50":quantile([r["elapsedMs"] for r in rs],.5),"msP95":quantile([r["elapsedMs"] for r in rs],.95)}
    metrics={}
    for method in ["v5","v6"]:
        rs=[r for r in rows if r["method"]==method]
        metrics[method]={"overall":aggregate(rs),**{s:aggregate([r for r in rs if r["scope"]==s]) for s in ["active","archive"]},**{s:aggregate([r for r in rs if r["cohort"]==s]) for s in ["ordinary-apparel","thermal-weather-stress","size-function-stress","specialist-negative"]},"ordinary-active":aggregate([r for r in rs if r["cohort"]=="ordinary-apparel" and r["scope"]=="active"]),"ordinary-archive":aggregate([r for r in rs if r["cohort"]=="ordinary-apparel" and r["scope"]=="archive"]),"eligible-seeds":aggregate([r for r in rs if r["seedEligible"]])}
    write(HERE/"results.json",{"eligibility":eligible,"violations":faults,"metrics":metrics});write(HERE/"recommendations.json",rows)
    print(json.dumps({"eligibility":eligible,"violations":faults,"metrics":metrics},indent=2),flush=True)
if __name__=="__main__":main()
