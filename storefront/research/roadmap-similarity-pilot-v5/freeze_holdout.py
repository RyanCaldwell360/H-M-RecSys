"""Freeze disjoint, stratified v5 evaluation before fitting/scoring.
No rank scores or judgments are accessed.
"""
import sys, json, hashlib
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"similarity-pilot"))
from pilot import load,fkey
HERE=Path(__file__).parent
def main():
    p=load(Path(sys.argv[1]))
    excluded={x["family"] for x in json.loads((HERE.parent/"similarity-pilot/seeds.json").read_text())}
    excluded.update(x["family"] for x in json.loads((HERE.parent/"similarity-pilot-v2/holdout.json").read_text()))
    excluded.update(x["family"] for x in json.loads((HERE.parent/"similarity-pilot-v3/holdout.json").read_text()))
    excluded.update(x["family"] for x in json.loads((HERE.parent/"similarity-pilot-v4/holdout.json").read_text()))
    used=set(excluded); out=[]
    # Each scope: 35 ordinary root-stratified plus 15 specialist negatives. No scores used.
    normalroots={"fresh_tops","fresh_bottoms","fresh_dresses_one_pieces","fresh_jackets_coats","fresh_shoes"}
    hardroots={"fresh_tech_accessories","fresh_toys","fresh_clothing_care","fresh_pet_wear","fresh_costumes","fresh_outfit_sets","fresh_personal_care","fresh_sleepwear","fresh_swimwear","fresh_bags_cases","__uncategorized"}
    def h(s):return hashlib.sha256(("hm-v5-holdout-frozen:"+s).encode()).hexdigest()
    for scope in ["active","archive"]:
        strata=defaultdict(list)
        for aid,x in p.items():
            if bool(x.get("recentPurchaseCount",0)>0)!=(scope=="active") or fkey(x) in used:continue
            root=x["path"][0] if x["path"] else "__uncategorized"
            strata[root].append(aid)
        for root in strata: strata[root].sort(key=h)
        for n,roots,cohort in [(35,sorted(normalroots&set(strata)),"ordinary-apparel"),(15,sorted(hardroots&set(strata)),"specialist-negative")]:
            done=0
            while done<n:
                for root in roots:
                    if done>=n:break
                    while strata[root] and fkey(p[strata[root][0]]) in used:strata[root].pop(0)
                    if not strata[root]:continue
                    aid=strata[root].pop(0);x=p[aid];used.add(fkey(x));done+=1
                    out.append({"seed":aid,"family":fkey(x),"scope":scope,"root":root,"department":x["department"],"cohort":cohort})
    assert len(out)==100 and len({x["family"] for x in out})==100 and not ({x["family"] for x in out}&excluded)
    dest=HERE/"holdout.json"
    if dest.exists():assert json.loads(dest.read_text())==out
    else:dest.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print(hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=="__main__":main()
