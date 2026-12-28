"""Conservative functional compatibility challenger. Rules frozen before evaluation.
No paid API or user transaction data; v1 model reused verbatim for comparison.
"""
import re, sys, math, time, json, hashlib
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"similarity-pilot"))
from pilot import Ranker,load,source_rows,proxy,fkey,known,normalize,quantile,write

# Explicit object functions, not inferred visual style. Overlapping indicators -> unknown/abstain.
FUNCTIONS={
 "fresh_clothing_care":{
  "repair_patch":r"\b(?:iron on|repair) (?:fabric )?patch(?:es)?\b|\bpatch and repair\b",
  "laundry_bag":r"\b(?:laundry|washing) bag(?:s)?\b",
  "garment_tape":r"\b(?:garment|fashion|clothing|body) tape\b|\bdouble sided tape\b",
  "lint_removal":r"\blint roller\b|\blint remover\b",
  "garment_cover":r"\b(?:garment|clothes) (?:cover|bag)\b",
  "shoe_care":r"\bshoe (?:polish|brush|cleaner|horn)\b",
  "sewing_kit":r"\bsewing (?:kit|set)\b",
  "hangers":r"\b(?:coat|clothes|garment) hangers?\b"},
 "fresh_personal_care":{
  "nail_care":r"\bnail (?:file|clipper|brush|scissors|buffer|care)\b",
  "makeup_brush":r"\b(?:make up|makeup|foundation|powder|blush|eyeshadow) brush\b",
  "makeup_sponge":r"\b(?:make up|makeup|foundation) sponge\b",
  "hairbrush":r"\bhairbrush\b|\bhair brush\b|\bcomb\b",
  "nipple_cover":r"\bnipple covers?\b",
  "eyelash_curler":r"\beyelash curler\b",
  "tweezers":r"\btweezers\b",
  "mirror":r"\b(?:pocket|compact|make up|makeup) mirror\b"},
 "fresh_tech_accessories":{
  "charge_cable":r"\b(?:charging|usb|charger|sync) cables?\b",
  "phone_case":r"\b(?:phone|iphone|mobile phone|smartphone) (?:case|cover)s?\b",
  "tablet_case":r"\b(?:tablet|ipad) (?:case|cover)s?\b",
  "earphones":r"\b(?:earbuds|headphones|earphones|headset)\b",
  "screen_protector":r"\bscreen protectors?\b",
  "power_bank":r"\bpower bank\b|\bportable charger\b"},
 "fresh_toys":{
  "ball_game":r"\b(?:football|soccer ball|basketball|volleyball|tennis ball|bouncy ball)s?\b",
  "yoyo":r"\byo ?yo\b",
  "soft_toy":r"\b(?:soft toy|stuffed toy|cuddly toy|plush toy|teddy bear)s?\b",
  "doll":r"\bdolls?\b",
  "puzzle":r"\b(?:jigsaw|puzzle)s?\b",
  "toy_vehicle":r"\b(?:toy car|toy truck|toy train)s?\b",
  "bubbles":r"\bsoap bubbles\b|\bbubble (?:maker|wand)\b"},
 "fresh_pet_wear":{
  "knit_top":r"\b(?:dog|pet) (?:jumper|sweater|pullover)\b|\b(?:jumper|sweater|pullover) for (?:a )?(?:dog|pet)\b",
  "outerwear":r"\b(?:dog|pet) (?:coat|jacket|raincoat)\b|\b(?:coat|jacket|raincoat) for (?:a )?(?:dog|pet)\b",
  "costume":r"\b(?:dog|pet) costume\b|\bcostume for (?:a )?(?:dog|pet)\b",
  "collar":r"\b(?:dog|pet) collars?\b|\bcollar for (?:a )?(?:dog|pet)\b",
  "harness":r"\bharness\b",
  "leash":r"\b(?:dog|pet) (?:lead|leash)\b"},
 "fresh_costumes":{
  "cape":r"\b(?:fancy dress|costume) cape\b|\bcape (?:in|with)\b",
  "onesie":r"\b(?:onesie|all in one|jumpsuit|bodysuit)\b",
  "dress":r"\b(?:fancy dress|dance|ballet|costume) dress\b|\bdress in\b",
  "mask":r"\b(?:fancy dress|costume|face|eye) mask\b",
  "headwear":r"\b(?:fancy dress|costume) (?:hat|headband|crown|tiara)\b"},
}
# Product classes whose learned second-level path is a useful functional distinction, not just color.
PATH_GATED={"fresh_outfit_sets","fresh_swimwear","fresh_sleepwear"}
PAT={root:{k:re.compile(exp) for k,exp in rules.items()} for root,rules in FUNCTIONS.items()}
VAGUE={"Other accessories","Bag","Accessories","Other","Unknown","No type"}
def details(p):
    # Description preferred. Name only corroborates; cannot establish device support.
    s=normalize(p.get("description","")); name=normalize(p.get("name",""))
    root=p["path"][0] if p["path"] else ""
    groups=set()
    for r,rules in PAT.items():
        if r==root or p["type"] in VAGUE or not root:
            for key,rx in rules.items():
                if rx.search(s): groups.add((r,key))
    func=next(iter(groups)) if len(groups)==1 else None
    # Explicit device models (series, variant suffix), no inference from brand alone.
    dev=set()
    for match in re.finditer(r"\b(?:iphone|ipad|galaxy)\s+(\d{1,2})(?:\s*(pro max|pro|plus|max|mini|s|ultra))?\b",s):
        model=match.group(0);dev.add(model)
    # slash-separated version numbers remain ambiguous after normalization.
    raw=p.get("description","").lower()
    ambiguous_device=bool(re.search(r"(?:iphone|ipad|galaxy)\s*\d+(?:\s*/\s*\d+|\+)",raw))
    # Coverage/material/use constraints only when explicit.
    traits=set()
    if re.search(r"\b(?:short sleeves?|sleeveless)\b",s):traits.add("upper-light")
    if re.search(r"\blong sleeves?\b",s):traits.add("upper-long")
    if re.search(r"\b(?:short legs?|shorts)\b",s):traits.add("lower-short")
    if re.search(r"\b(?:long legs?|full length)\b",s):traits.add("lower-long")
    if re.search(r"\b(?:footed|feet|covered feet)\b",s):traits.add("lower-footed")
    if re.search(r"\b(?:down filled|down padded|down all in one|down jacket|down coat|feather and down|down and feathers)\b",s):traits.add("insulated-down")
    if re.search(r"\b(?:raincoat|waterproof|water repellent)\b",s):traits.add("weather-protective")
    return root,func,dev,ambiguous_device,traits
class V2(Ranker):
    def __init__(self,p):
        super().__init__(p); self.functional={i:details(x) for i,x in p.items()}
    def compatible(self,aid,bid,why,score):
        a,b=self.p[aid],self.p[bid]; ar,af,ad,aa,at=self.functional[aid]; br,bf,bd,ba,bt=self.functional[bid]
        # Specialized objects must share affirmative functional evidence; ambiguous/missing is not a match.
        if af or bf or ar in PAT or br in PAT:
            if not af or not bf or af!=bf:return False
            if af[0]=="fresh_tech_accessories" and af[1] in {"charge_cable","phone_case","tablet_case","screen_protector"}:
                if aa or ba or not ad or not bd or not ad<=bd:return False
        if ar in PATH_GATED or br in PATH_GATED:
            if ar!=br or why["sharedPathDepth"]<2:return False
        if ar=="fresh_sleepwear":
            if ("upper-light" in at and "upper-long" in bt) or ("upper-long" in at and "upper-light" in bt):return False
            if ("lower-short" in at and ({"lower-long","lower-footed"}&bt)) or ("lower-short" in bt and ({"lower-long","lower-footed"}&at)):return False
        # Technical weather/thermal requirement must be documented when seed asserts it.
        if ar=="fresh_jackets_coats" or a["type"]=="Outdoor overall":
            if {"insulated-down","weather-protective"}&at - bt:return False
        if why["sameType"] and a["type"] not in VAGUE:
            return why["descriptionCosine"]>=.14 or (why["sharedPathDepth"]>=2 and bool(why["sharedFacets"])) or bool(af and af==bf)
        # If source types disagree or are vague, need independent stronger text+path evidence or explicit object function.
        return bool((af and af==bf and why["descriptionCosine"]>=.12) or (why["sharedPathDepth"]>=2 and why["descriptionCosine"]>=.52 and score>=.30))
    def rank(self,aid,scope,method="v2",k=12):
        if method!="v2":return super().rank(aid,scope,method,k)
        choices={}
        for bid in self.candidates(aid,scope):
            b=self.p[bid]; score,why=self.score(aid,bid)
            if not self.compatible(aid,bid,why,score):continue
            # No visual/color claim beyond observed catalog fields. Min score reduces weak forced shelves.
            if score<.35:continue
            rank=(-score,-int(bool(b.get("image"))),-b.get("recentPurchaseCount",0),bid);fam=fkey(b)
            why["sharedFunction"]=self.functional[aid][1] if self.functional[aid][1]==self.functional[bid][1] else None
            if fam not in choices or choices[fam][0]>rank:choices[fam]=(rank,{"articleId":bid,"family":fam,"score":round(score,5),"reasons":why})
        return [row for _,row in sorted(choices.values(),key=lambda x:x[0])[:k]]

def main():
    here=Path(__file__).parent; products=load(Path(sys.argv[1])); src=source_rows(Path(sys.argv[2]))
    assert len(products)==105542 and set(products)==set(src)
    seeds=json.loads((here/"holdout.json").read_text())
    assert hashlib.sha256((here/"holdout.json").read_bytes()).hexdigest()=="29ad7d9a46af3b6f8ae235db4b294dedc24abcc564189322f57d070ab5eba7a8"
    index=V2(products); rows=[]; violations=[]
    for method in ["category_popularity","hybrid","v2"]:
        for task in seeds:
            a=task["seed"];scope=task["scope"];begin=time.perf_counter();recs=index.rank(a,scope,method);elapsed=(time.perf_counter()-begin)*1000
            ids=[r["articleId"] for r in recs];families=[r["family"] for r in recs]
            if task["family"] in families or len(families)!=len(set(families)) or any(products[i]["department"]!=products[a]["department"] for i in ids) or (scope=="active" and any(products[i].get("recentPurchaseCount",0)<=0 for i in ids)):
                violations.append({"task":task,"method":method})
            if method=="v2" and any(not index.compatible(a,r["articleId"],index.score(a,r["articleId"])[1],index.score(a,r["articleId"])[0]) for r in recs):
                violations.append({"task":task,"method":method,"fault":"compatibility"})
            judged=[proxy(src[a],src[i]) for i in ids];totals={key:sum(x[key] for x in judged) for key in ["type","section","garment","heldoutBoth","heldoutEither","strong"]}
            rows.append({**task,"method":method,"returned":len(ids),"elapsedMs":elapsed,"proxyCounts":totals,"recommendations":recs})
    def aggregate(rs):
        n=len(rs);returned=sum(r["returned"] for r in rs)
        return {"seeds":n,"returned":returned,"slotFill":returned/(12*n),"seedCoverage":sum(r["returned"]>0 for r in rs)/n,"medianReturned":quantile([r["returned"] for r in rs],.5),"proxyPrecisionReturned":{k:sum(r["proxyCounts"][k] for r in rs)/max(1,returned) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"proxyPerRequestedSlot":{k:sum(r["proxyCounts"][k] for r in rs)/(12*n) for k in ["type","section","garment","heldoutBoth","heldoutEither","strong"]},"msP50":quantile([r["elapsedMs"] for r in rs],.5),"msP95":quantile([r["elapsedMs"] for r in rs],.95)}
    metrics={}
    for method in ["category_popularity","hybrid","v2"]:
        rs=[r for r in rows if r["method"]==method]
        metrics[method]={"overall":aggregate(rs),**{s:aggregate([r for r in rs if r["scope"]==s]) for s in ["active","archive"]},**{s:aggregate([r for r in rs if r["cohort"]==s]) for s in ["function-challenge","root-balanced"]}}
    write(here/"results.json",{"violations":violations,"metrics":metrics});write(here/"recommendations.json",rows)
    print(json.dumps({m:{"overall":v["overall"],"active":v["active"],"challenge":v["function-challenge"]} for m,v in metrics.items()},indent=2))
if __name__=="__main__":main()
