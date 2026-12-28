"""Freeze a V6 mechanical source-stratified stress cohort before V6 ranking.
No previous recommendation outcomes or judgments used for item selection.
"""
import sys,json,hashlib,re
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parent/"similarity-pilot"))
from pilot import load,fkey
def main():
 p=load(Path(sys.argv[1]));used=set()
 for file in [HERE.parent/"similarity-pilot/seeds.json",*[HERE.parent/f"similarity-pilot-v{n}/holdout.json" for n in range(2,6)]]:
    used.update(x["family"] for x in json.loads(file.read_text()))
 excluded=set(used);out=[]
 ordinary={"fresh_tops","fresh_bottoms","fresh_dresses_one_pieces","fresh_jackets_coats","fresh_shoes"}
 thermal=re.compile(r"\b(?:warm[ -]lined|warm lining|fleece lining|fleece[ -]lined|padded lining|pile lining|pile[ -]lined|wool lining|wool[ -]lined|fur lining|fur[ -]lined|thermal|insulated|down[ -]filled|down[ -]padded|waterproof|water[ -]repellent|windproof)\b",re.I)
 sizes=re.compile(r"(?:^\s*\+\s*|\b(?:div|hm|h&m|plus)\s*\+|\bplus[ -]?size\b|\bmama\b|\bmaternity\b|\bbig[ -]and[ -]tall\b|\bpetite collection\b|\bsize(?:s| range)?\s*[: ]*\d{1,3}\s*[-–/]\s*\d{1,3}\b)",re.I)
 def h(s):return hashlib.sha256(("hm-v6-holdout-frozen:"+s).encode()).hexdigest()
 for scope in ["active","archive"]:
    strata=defaultdict(lambda:defaultdict(list))
    for aid,x in p.items():
      if bool(x.get("recentPurchaseCount",0)>0)!=(scope=="active") or fkey(x) in used:continue
      root=x["path"][0] if x["path"] else "__uncategorized"
      if root not in ordinary: cohort="specialist-negative"
      elif sizes.search(x.get("name","")+" "+x.get("description","")):cohort="size-function-stress"
      elif thermal.search(x.get("description","")):cohort="thermal-weather-stress"
      else:cohort="ordinary-apparel"
      strata[cohort][root].append(aid)
    for g in strata.values():
      for ids in g.values():ids.sort(key=h)
    for cohort,n in [("ordinary-apparel",25),("thermal-weather-stress",10),("size-function-stress",5),("specialist-negative",10)]:
     roots=sorted(strata[cohort]);done=0
     while done<n:
      prev=done
      for root in roots:
       if done>=n:break
       li=strata[cohort][root]
       while li and fkey(p[li[0]]) in used:li.pop(0)
       if not li:continue
       aid=li.pop(0);x=p[aid];used.add(fkey(x));done+=1
       out.append({"seed":aid,"family":fkey(x),"scope":scope,"root":root,"department":x["department"],"cohort":cohort})
      if done==prev:raise RuntimeError(f"short {scope} {cohort} {done}")
 assert len(out)==100 and len({x["family"] for x in out})==100 and not ({x["family"] for x in out}&excluded)
 dest=HERE/"holdout.json"
 if dest.exists():assert json.loads(dest.read_text())==out
 else:dest.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
 print(hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=="__main__":main()
